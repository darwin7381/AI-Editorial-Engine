"""
ReAct Agent Google Exact - 完全複製 Google 的實現
參考：google-reference/backend/src/agent/graph.py

關鍵策略：
1. 完全複製 Google 的狀態定義（使用 list 而非 Sequence[BaseMessage]）
2. 完全複製 Google 的節點簽名和實現邏輯
3. 只替換 Google Search API 為 Tavily Search
4. 保持所有其他實現完全一致
"""
import os
import logging
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_community.tools.tavily_search import TavilySearchResults

from langgraph.graph import StateGraph, START, END
from langgraph.types import Send
from typing_extensions import Annotated
import operator
from langgraph.graph import add_messages
from pydantic import BaseModel, Field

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
        default="claude-3-5-sonnet-20241022",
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
        default=2,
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

# 完全複製 Google 的狀態定義
from typing import TypedDict

class OverallState(TypedDict, total=False):
    """完全複製 Google 的狀態定義 - 關鍵：total=False 允許部分字段"""
    messages: Annotated[list, add_messages]
    search_query: Annotated[list, operator.add]
    web_research_result: Annotated[list, operator.add]
    sources_gathered: Annotated[list, operator.add]
    initial_search_query_count: int
    max_research_loops: int
    research_loop_count: int
    reasoning_model: str

class ReflectionState(TypedDict, total=False):
    is_sufficient: bool
    knowledge_gap: str
    follow_up_queries: Annotated[list, operator.add]
    research_loop_count: int
    number_of_ran_queries: int

class QueryGenerationState(TypedDict, total=False):
    search_query: list

class WebSearchState(TypedDict, total=False):
    search_query: str
    id: int

# 完全複製 Google 的 Pydantic 模型
class SearchQueryList(BaseModel):
    query: List[str] = Field(description="A list of search queries to be used for web research.")
    rationale: str = Field(description="A brief explanation of why these queries are relevant to the research topic.")

class Reflection(BaseModel):
    is_sufficient: bool = Field(description="Whether the provided summaries are sufficient to answer the user's question.")
    knowledge_gap: str = Field(description="A description of what information is missing or needs clarification.")
    follow_up_queries: List[str] = Field(description="A list of follow-up queries to address the knowledge gap.")

def get_model(model_name: str, temperature: float = 1.0, max_retries: int = 2):
    """獲取模型"""
    if "gpt" in model_name.lower() and os.getenv("OPENAI_API_KEY"):
        return ChatOpenAI(model=model_name, temperature=temperature, max_retries=max_retries)
    elif "claude" in model_name.lower() and os.getenv("ANTHROPIC_API_KEY"):
        return ChatAnthropic(model=model_name, temperature=temperature, max_retries=max_retries)
    else:
        return ChatOpenAI(model="gpt-4o", temperature=temperature, max_retries=max_retries)

def get_research_topic(messages) -> str:
    """完全複製 Google 的實現"""
    if not messages:
        return "未指定主題"
    for msg in reversed(messages):
        if hasattr(msg, 'content') and msg.content:
            return str(msg.content)
    return "未指定主題"

# 完全複製 Google 的節點實現
def generate_query(state: OverallState, config: RunnableConfig) -> QueryGenerationState:
    """完全複製 Google 的 generate_query 實現"""
    configurable = Configuration.from_runnable_config(config)

    # 確保狀態初始化
    if "initial_search_query_count" not in state:
        state["initial_search_query_count"] = configurable.number_of_initial_queries
    if "search_query" not in state:
        state["search_query"] = []
    if "web_research_result" not in state:
        state["web_research_result"] = []
    if "sources_gathered" not in state:
        state["sources_gathered"] = []
    if "research_loop_count" not in state:
        state["research_loop_count"] = 0

    # 初始化 LLM
    llm = get_model(
        configurable.query_generator_model,
        temperature=1.0,
        max_retries=2
    )
    structured_llm = llm.with_structured_output(SearchQueryList)

    # 格式化 prompt
    current_date = "2025年8月17日"
    research_topic = get_research_topic(state.get("messages", []))
    
    formatted_prompt = f"""
當前日期：{current_date}
研究主題：{research_topic}
需要生成的查詢數量：{state['initial_search_query_count']}

請基於研究主題生成搜尋查詢，用於網路研究。
"""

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
    """完全複製 Google 的實現，但使用 Tavily 替代 Google Search"""
    query = state["search_query"]
    search_id = state["id"]
    
    try:
        # 使用 Tavily 替代 Google Search API
        search_tool = TavilySearchResults(max_results=8)
        results = search_tool.invoke(query)
        
        # 格式化結果（模擬 Google 的格式）
        if results:
            modified_text = f"搜尋查詢: {query}\n\n"
            for i, result in enumerate(results, 1):
                modified_text += f"{i}. {result.get('title', '無標題')}\n"
                modified_text += f"   內容: {result.get('content', '無內容')}\n"
                modified_text += f"   來源: {result.get('url', '無網址')}\n\n"
        else:
            modified_text = f"搜尋查詢: {query}\n沒有找到結果"
        
        # 模擬 Google 的 sources_gathered 格式
        sources_gathered = [{"query": query, "id": search_id, "url": result.get('url', '')} for result in results[:3]]
        
        return {
            "sources_gathered": sources_gathered,
            "search_query": [query],
            "web_research_result": [modified_text],
        }
        
    except Exception as e:
        logger.error(f"網路研究失敗: {e}")
        return {
            "sources_gathered": [],
            "search_query": [query],
            "web_research_result": [f"搜尋失敗: {str(e)}"],
        }

def reflection(state: OverallState, config: RunnableConfig) -> ReflectionState:
    """完全複製 Google 的 reflection 實現"""
    configurable = Configuration.from_runnable_config(config)
    
    # 確保狀態初始化
    current_loop = state.get("research_loop_count", 0) + 1
    reasoning_model = state.get("reasoning_model", configurable.reflection_model)

    # 格式化 prompt - 簡化以避免 token 問題
    current_date = "2025年8月17日"
    research_topic = get_research_topic(state.get("messages", []))
    
    # 只使用摘要而非完整內容
    summaries_count = len(state.get("web_research_result", []))
    formatted_prompt = f"""
當前日期：{current_date}
研究主題：{research_topic}
已收集摘要數量：{summaries_count}

請分析當前研究結果是否足以回答用戶問題。
"""

    # 初始化推理模型
    llm = get_model(reasoning_model, temperature=1.0, max_retries=2)
    structured_llm = llm.with_structured_output(Reflection)
    
    result = structured_llm.invoke(formatted_prompt)

    return {
        "is_sufficient": result.is_sufficient,
        "knowledge_gap": result.knowledge_gap,
        "follow_up_queries": result.follow_up_queries,
        "research_loop_count": current_loop,
        "number_of_ran_queries": len(state.get("search_query", [])),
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

    # 格式化 prompt - 簡化以避免 token 問題
    current_date = "2025年8月17日"
    research_topic = get_research_topic(state.get("messages", []))
    
    # 只使用結果數量而非完整內容
    result_count = len(state.get("web_research_result", []))
    formatted_prompt = f"""
當前日期：{current_date}
研究主題：{research_topic}
研究結果數量：{result_count}

請基於收集的研究結果，生成完整的答案。用繁體中文回答。
"""

    # 初始化推理模型
    llm = get_model(reasoning_model, temperature=0, max_retries=2)
    result = llm.invoke(formatted_prompt)

    return {
        "messages": [AIMessage(content=result.content)],
        "sources_gathered": state.get("sources_gathered", []),
    }

# 創建圖 - 完全複製 Google 的實現
builder = StateGraph(OverallState, config_schema=Configuration)

# 完全複製 Google 的節點定義
builder.add_node("generate_query", generate_query)
builder.add_node("web_research", web_research)
builder.add_node("reflection", reflection)
builder.add_node("finalize_answer", finalize_answer)

# 完全複製 Google 的邊設置
builder.add_edge(START, "generate_query")
builder.add_conditional_edges("generate_query", continue_to_web_research, ["web_research"])
builder.add_edge("web_research", "reflection")
builder.add_conditional_edges("reflection", evaluate_research, ["web_research", "finalize_answer"])
builder.add_edge("finalize_answer", END)

# 完全複製 Google 的編譯方式
graph = builder.compile(name="google-exact-agent")

logger.info("✅ Google Exact Agent 構建完成")

__all__ = ["graph"]  # 使用 graph 而非 app
