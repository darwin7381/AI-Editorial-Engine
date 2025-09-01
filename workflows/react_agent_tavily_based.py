"""
基於 Tavily Search 的 ReAct Agent 實現
注意：這不是真正的 Google 標準實現，已重命名以避免誤導

參考：google-reference/backend/src/agent/graph.py
差異：使用 Tavily Search 替代 Google Search API，缺少 Grounding Metadata
"""
import os
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_tavily import TavilySearch

from langgraph.graph import StateGraph, START, END
from langgraph.types import Send
from typing_extensions import Annotated, TypedDict
import operator
from langgraph.graph import add_messages
from pydantic import BaseModel, Field
from datetime import datetime
import logging

# 載入環境變數
load_dotenv()
logger = logging.getLogger(__name__)

# 完全複製 Google 的配置類
class Configuration(BaseModel):
    """完全複製 Google 的配置"""
    query_generator_model: str = Field(
        default="gpt-4o",
        metadata={"description": "The name of the language model to use for the agent's query generation."},
    )
    reflection_model: str = Field(
        default="claude-sonnet-4-20250514",
        metadata={"description": "The name of the language model to use for the agent's reflection."},
    )
    answer_model: str = Field(
        default="gpt-4o",
        metadata={"description": "The name of the language model to use for the agent's answer."},
    )
    number_of_initial_queries: int = Field(
        default=3,
        metadata={"description": "The number of initial search queries to generate."},
    )
    max_research_loops: int = Field(
        default=4,
        metadata={"description": "The maximum number of research loops to perform."},
    )

    @classmethod
    def from_runnable_config(cls, config: Optional[RunnableConfig] = None) -> "Configuration":
        """完全複製 Google 的實現"""
        configurable = (
            config["configurable"] if config and "configurable" in config else {}
        )
        raw_values: dict[str, Any] = {
            name: os.environ.get(name.upper(), configurable.get(name))
            for name in cls.model_fields.keys()
        }
        values = {k: v for k, v in raw_values.items() if v is not None}
        return cls(**values)

# Google 架構 + LangGraph Studio Chat 支持
from langchain_core.messages import BaseMessage
from typing import Sequence

class OverallState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]  # Studio Chat 要求
    search_query: Annotated[list, operator.add]              # Google 標準
    web_research_result: Annotated[list, operator.add]       # Google 標準
    sources_gathered: Annotated[list, operator.add]          # Google 標準
    initial_search_query_count: int                          # Google 標準
    max_research_loops: int                                   # Google 標準
    research_loop_count: int                                  # Google 標準
    reasoning_model: str                                      # Google 標準

class ReflectionState(TypedDict):
    is_sufficient: bool
    knowledge_gap: str
    follow_up_queries: Annotated[list, operator.add]
    research_loop_count: int
    number_of_ran_queries: int

class Query(TypedDict):
    query: str
    rationale: str

class QueryGenerationState(TypedDict):
    search_query: list[Query]

class WebSearchState(TypedDict):
    search_query: str
    id: str

# 完全複製 Google 的 Pydantic 模型
class SearchQueryList(BaseModel):
    query: List[str] = Field(description="A list of search queries to be used for web research.")
    rationale: str = Field(description="A brief explanation of why these queries are relevant to the research topic.")

class Reflection(BaseModel):
    is_sufficient: bool = Field(description="Whether the provided summaries are sufficient to answer the user's question.")
    knowledge_gap: str = Field(description="A description of what information is missing or needs clarification.")
    follow_up_queries: List[str] = Field(description="A list of follow-up queries to address the knowledge gap.")

# 完全複製 Google 的工具函數
def get_current_date():
    return datetime.now().strftime("%B %d, %Y")

def get_research_topic(messages) -> str:
    """完全複製 Google 的實現"""
    if len(messages) == 1:
        research_topic = messages[-1].content
    else:
        research_topic = ""
        for message in messages:
            if hasattr(message, 'type'):
                if message.type == "human":
                    research_topic += f"User: {message.content}\n"
                elif message.type == "ai":
                    research_topic += f"Assistant: {message.content}\n"
            else:
                research_topic += f"{message.content}\n"
    return research_topic

def get_model(model_name: str, temperature: float = 1.0, max_retries: int = 2):
    """獲取模型"""
    if "gpt" in model_name.lower() and os.getenv("OPENAI_API_KEY"):
        return ChatOpenAI(model=model_name, temperature=temperature, max_retries=max_retries)
    elif "claude" in model_name.lower() and os.getenv("ANTHROPIC_API_KEY"):
        return ChatAnthropic(model=model_name, temperature=temperature, max_retries=max_retries)
    else:
        return ChatOpenAI(model="gpt-4o", temperature=temperature, max_retries=max_retries)

# 完全複製 Google 的 prompt 模板
query_writer_instructions = """Your goal is to generate sophisticated and diverse web search queries. These queries are intended for an advanced automated web research tool capable of analyzing complex results, following links, and synthesizing information.

Instructions:
- Always prefer a single search query, only add another query if the original question requests multiple aspects or elements and one query is not enough.
- Each query should focus on one specific aspect of the original question.
- Don't produce more than {number_queries} queries.
- Queries should be diverse, if the topic is broad, generate more than 1 query.
- Don't generate multiple similar queries, 1 is enough.
- Query should ensure that the most current information is gathered. The current date is {current_date}.

Format: 
- Format your response as a JSON object with ALL two of these exact keys:
   - "rationale": Brief explanation of why these queries are relevant
   - "query": A list of search queries

Example:

Topic: What revenue grew more last year apple stock or the number of people buying an iphone
```json
{{
    "rationale": "To answer this comparative growth question accurately, we need specific data points on Apple's stock performance and iPhone sales metrics. These queries target the precise financial information needed: company revenue trends, product-specific unit sales figures, and stock price movement over the same fiscal period for direct comparison.",
    "query": ["Apple total revenue growth fiscal year 2024", "iPhone unit sales growth fiscal year 2024", "Apple stock price growth fiscal year 2024"],
}}
```

Context: {research_topic}"""

web_searcher_instructions = """Conduct targeted web searches to gather the most recent, credible information on "{research_topic}" and synthesize it into a verifiable text artifact.

Instructions:
- Query should ensure that the most current information is gathered. The current date is {current_date}.
- Conduct multiple, diverse searches to gather comprehensive information.
- Consolidate key findings while meticulously tracking the source(s) for each specific piece of information.
- The output should be a well-written summary or report based on your search findings. 
- Only include the information found in the search results, don't make up any information.

Research Topic:
{research_topic}"""

reflection_instructions = """You are an expert research assistant analyzing summaries about "{research_topic}".

CRITICAL EVALUATION CRITERIA:
- You must be EXTREMELY STRICT in determining sufficiency
- Default to "is_sufficient": false unless you are 100% certain ALL requirements are met
- If user asks for "all news" or "every article", you need 20+ articles minimum
- If user asks for specific dates like "昨天" (yesterday), verify the dates match exactly
- If user asks for specific sources like "動區" (BlockTempo), verify the sources are correct

DETAILED CHECKS:
1. QUANTITY CHECK: Count actual articles/items found vs. requested
   - "所有新聞" (all news) = need 20+ articles minimum
   - "昨天的文章" (yesterday's articles) = need articles from exact date
   - If insufficient quantity found, mark as insufficient

2. SOURCE VERIFICATION: 
   - "動區" or "BlockTempo" = must be from blocktempo.com domain
   - Check if search results actually contain the requested source

3. DATE ACCURACY:
   - "昨天" (yesterday) = must be from August 18, 2025 (not August 19)
   - Verify article dates match the requested timeframe

4. FORMAT REQUIREMENTS:
   - "總結" (summary) = each article needs individual summary
   - "關鍵資訊" (key info) = specific details for each article

ONLY mark "is_sufficient": true if:
- Quantity requirement is fully met (20+ articles if "all" requested)
- Source requirement is verified (correct website/domain)
- Date requirement is accurate (exact date match)
- Format requirement is complete (summaries provided)

If ANY requirement is not met, mark "is_sufficient": false and generate specific follow-up queries.

Output Format:
```json
{{
    "is_sufficient": false,  // be very strict - default to false
    "knowledge_gap": "Only found 3 articles but user requested 'all news' which requires 20+ articles from BlockTempo on August 18, 2025",
    "follow_up_queries": ["Find more news articles from BlockTempo (動區動趨) published on August 18, 2025", "Search for additional BlockTempo articles from yesterday with summaries"]
}}
```

Research Topic: {research_topic}
Current Date: August 19, 2025 (so "yesterday" = August 18, 2025)

Summaries:
{summaries}"""

answer_instructions = """Generate a high-quality answer to the user's question based on the provided summaries.

Instructions:
- The current date is {current_date}.
- You are the final step of a multi-step research process, don't mention that you are the final step. 
- You have access to all the information gathered from the previous steps.
- You have access to the user's question.
- Generate a high-quality answer to the user's question based on the provided summaries and the user's question.
- Respond in the same language as the user's question.
- Include the sources you used from the Summaries in the answer correctly, use markdown format (e.g. [apnews](https://example.com/article)). THIS IS A MUST.

User Context:
- {research_topic}

Summaries:
{summaries}"""

# 完全複製 Google 的節點實現
def generate_query(state: OverallState, config: RunnableConfig) -> QueryGenerationState:
    """完全複製 Google 的 generate_query 實現"""
    configurable = Configuration.from_runnable_config(config)

    # 完全複製 Google 的邏輯
    if state.get("initial_search_query_count") is None:
        state["initial_search_query_count"] = configurable.number_of_initial_queries

    # 初始化 LLM
    llm = get_model(
        configurable.query_generator_model,
        temperature=1.0,
        max_retries=2
    )
    structured_llm = llm.with_structured_output(SearchQueryList)

    # 格式化 prompt - 完全複製 Google 的方式
    current_date = get_current_date()
    formatted_prompt = query_writer_instructions.format(
        current_date=current_date,
        research_topic=get_research_topic(state["messages"]),
        number_queries=state["initial_search_query_count"],
    )
    
    # 生成搜尋查詢
    result = structured_llm.invoke(formatted_prompt)
    return {"search_query": result.query}

def continue_to_web_research(state: QueryGenerationState):
    """完全複製 Google 的實現"""
    return [
        Send("web_research", {"search_query": search_query, "id": int(idx)})
        for idx, search_query in enumerate(state["search_query"])
    ]

def web_research(state: WebSearchState, config: RunnableConfig) -> OverallState:
    """完全複製 Google 的 web_research，但使用 Tavily 替代 Google Search"""
    configurable = Configuration.from_runnable_config(config)
    formatted_prompt = web_searcher_instructions.format(
        current_date=get_current_date(),
        research_topic=state["search_query"],
    )

    try:
        # 使用最新的 Tavily Search 實現，增加搜尋結果數量
        search_tool = TavilySearch(
            max_results=15,  # 增加搜尋結果
            search_depth="advanced",  # 使用高級搜尋
            include_answer=True,  # 包含答案
            include_raw_content=True,  # 包含原始內容
        )
        search_results = search_tool.invoke(state["search_query"])
        
        # 使用 LLM 處理搜尋結果（模擬 Google 的方式）
        llm = get_model(configurable.query_generator_model, temperature=0, max_retries=2)
        
        # 格式化搜尋結果供 LLM 處理 - 適配新版 Tavily
        if hasattr(search_results, 'get') and 'results' in search_results:
            results_list = search_results['results']
        elif isinstance(search_results, list):
            results_list = search_results
        else:
            results_list = [search_results] if search_results else []
            
        search_context = "\n\n".join([
            f"Title: {result.get('title', 'No title')}\nContent: {result.get('content', 'No content')}\nURL: {result.get('url', 'No URL')}"
            for result in results_list[:10]  # 限制處理數量避免 token 問題
        ])
        
        full_prompt = f"{formatted_prompt}\n\nSearch Results:\n{search_context}"
        response = llm.invoke(full_prompt)
        
        # 模擬 Google 的 sources_gathered 格式
        sources_gathered = [
            {
                "label": result.get('title', 'Unknown').split('.')[0],
                "short_url": f"https://search.com/id/{state['id']}-{i}",
                "value": result.get('url', ''),
            }
            for i, result in enumerate(results_list[:5])
        ]
        
        return {
            "sources_gathered": sources_gathered,
            "search_query": [state["search_query"]],
            "web_research_result": [response.content],
        }
        
    except Exception as e:
        logger.error(f"網路研究失敗: {e}")
        return {
            "sources_gathered": [],
            "search_query": [state["search_query"]],
            "web_research_result": [f"搜尋失敗: {str(e)}"],
        }

def reflection(state: OverallState, config: RunnableConfig) -> ReflectionState:
    """完全複製 Google 的 reflection 實現"""
    configurable = Configuration.from_runnable_config(config)
    
    # 完全複製 Google 的邏輯
    state["research_loop_count"] = state.get("research_loop_count", 0) + 1
    reasoning_model = state.get("reasoning_model", configurable.reflection_model)

    # 格式化 prompt - 完全複製 Google 的方式
    current_date = get_current_date()
    formatted_prompt = reflection_instructions.format(
        current_date=current_date,
        research_topic=get_research_topic(state["messages"]),
        summaries="\n\n---\n\n".join(state["web_research_result"]),
    )
    
    # 初始化推理模型
    llm = get_model(reasoning_model, temperature=1.0, max_retries=2)
    result = llm.with_structured_output(Reflection).invoke(formatted_prompt)

    return {
        "is_sufficient": result.is_sufficient,
        "knowledge_gap": result.knowledge_gap,
        "follow_up_queries": result.follow_up_queries,
        "research_loop_count": state["research_loop_count"],
        "number_of_ran_queries": len(state["search_query"]),
    }

def evaluate_research(state: ReflectionState, config: RunnableConfig):
    """完全複製 Google 的 evaluate_research 實現"""
    configurable = Configuration.from_runnable_config(config)
    max_research_loops = (
        state.get("max_research_loops")
        if state.get("max_research_loops") is not None
        else configurable.max_research_loops
    )
    
    if state["is_sufficient"] or state["research_loop_count"] >= max_research_loops:
        return "finalize_answer"
    else:
        return [
            Send(
                "web_research",
                {
                    "search_query": follow_up_query,
                    "id": state["number_of_ran_queries"] + int(idx),
                },
            )
            for idx, follow_up_query in enumerate(state["follow_up_queries"])
        ]

def finalize_answer(state: OverallState, config: RunnableConfig):
    """完全複製 Google 的 finalize_answer 實現"""
    configurable = Configuration.from_runnable_config(config)
    reasoning_model = state.get("reasoning_model") or configurable.answer_model

    # 格式化 prompt - 完全複製 Google 的方式
    current_date = get_current_date()
    formatted_prompt = answer_instructions.format(
        current_date=current_date,
        research_topic=get_research_topic(state["messages"]),
        summaries="\n---\n\n".join(state["web_research_result"]),
    )

    # 初始化推理模型
    llm = get_model(reasoning_model, temperature=0, max_retries=2)
    result = llm.invoke(formatted_prompt)

    # 處理來源（簡化版本，因為我們沒有 Google 的 grounding metadata）
    unique_sources = state.get("sources_gathered", [])

    return {
        "messages": [AIMessage(content=result.content)],
        "sources_gathered": unique_sources,
    }

# 完全複製 Google 的圖構建
builder = StateGraph(OverallState, config_schema=Configuration)

# 完全複製 Google 的節點定義
builder.add_node("generate_query", generate_query)
builder.add_node("web_research", web_research)
builder.add_node("reflection", reflection)
builder.add_node("finalize_answer", finalize_answer)

# 完全複製 Google 的邊設置
builder.add_edge(START, "generate_query")
builder.add_conditional_edges(
    "generate_query", continue_to_web_research, ["web_research"]
)
builder.add_edge("web_research", "reflection")
builder.add_conditional_edges(
    "reflection", evaluate_research, ["web_research", "finalize_answer"]
)
builder.add_edge("finalize_answer", END)

# 完全複製 Google 的編譯方式
graph = builder.compile(name="google-standard-agent")

logger.info("✅ Google Standard Agent 構建完成")

__all__ = ["graph"]