"""
ReAct Agent Final Correct - 基於成功的 v2_simple + Google 標準
關鍵策略：
1. 使用成功的 v2_simple 狀態定義（確保 Chat 可用）
2. 添加 Google 的 config_schema 和 Send 機制
3. 保持完整功能但確保 Chat 介面正常工作
"""
import os
import logging
from typing import List, Dict, Any, Optional, Sequence
from dotenv import load_dotenv

from langchain_core.messages import AIMessage, HumanMessage, BaseMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_community.tools.tavily_search import TavilySearchResults

from langgraph.graph import StateGraph, START, END
from langgraph.types import Send
from typing_extensions import Annotated, TypedDict
import operator
from langgraph.graph import add_messages
from pydantic import BaseModel, Field

# 載入環境變數
load_dotenv()
logger = logging.getLogger(__name__)

# Google 標準配置類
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

# 使用成功的 v2_simple 狀態定義
class OverallState(TypedDict):
    """主要狀態 - 使用成功的 v2_simple 定義確保 Chat 可用"""
    messages: Annotated[Sequence[BaseMessage], add_messages]  # 關鍵：支持 Chat
    search_query: Annotated[List[str], operator.add]          # 累積搜尋查詢
    web_research_result: Annotated[List[str], operator.add]   # 累積研究結果
    sources_gathered: Annotated[List[Dict], operator.add]     # 累積來源
    research_loop_count: int                                  # 循環計數
    is_sufficient: bool                                       # 是否足夠

class ReflectionState(TypedDict):
    is_sufficient: bool
    knowledge_gap: str
    follow_up_queries: List[str]
    research_loop_count: int
    number_of_ran_queries: int

class QueryGenerationState(TypedDict):
    search_query: List[str]

class WebSearchState(TypedDict):
    search_query: str
    id: int

# Pydantic 模型
class SearchQueryList(BaseModel):
    query: List[str] = Field(description="搜尋查詢列表")
    rationale: str = Field(description="查詢合理性解釋")

class Reflection(BaseModel):
    is_sufficient: bool = Field(description="研究結果是否足夠")
    knowledge_gap: str = Field(description="知識缺口描述")
    follow_up_queries: List[str] = Field(description="後續查詢列表")

def get_model(model_name: str, temperature: float = 1.0, max_retries: int = 2):
    """獲取模型"""
    if "gpt" in model_name.lower() and os.getenv("OPENAI_API_KEY"):
        return ChatOpenAI(model=model_name, temperature=temperature, max_retries=max_retries)
    elif "claude" in model_name.lower() and os.getenv("ANTHROPIC_API_KEY"):
        return ChatAnthropic(model=model_name, temperature=temperature, max_retries=max_retries)
    else:
        return ChatOpenAI(model="gpt-4o", temperature=temperature, max_retries=max_retries)

def get_research_topic(messages) -> str:
    """獲取研究主題"""
    if not messages:
        return "未指定主題"
    for msg in reversed(messages):
        if hasattr(msg, 'content') and msg.content:
            return str(msg.content)
    return "未指定主題"

# 節點實現 - 基於 Google 標準但確保穩定性
def generate_query(state: OverallState, config: RunnableConfig) -> QueryGenerationState:
    """生成搜尋查詢"""
    configurable = Configuration.from_runnable_config(config)

    # 動態初始化狀態（v2_simple 的成功做法）
    if "research_loop_count" not in state:
        state["research_loop_count"] = 0
    if "is_sufficient" not in state:
        state["is_sufficient"] = False

    # 初始化 LLM
    llm = get_model(configurable.query_generator_model, temperature=1.0, max_retries=2)
    structured_llm = llm.with_structured_output(SearchQueryList)

    # 格式化 prompt
    research_topic = get_research_topic(state.get("messages", []))
    
    formatted_prompt = f"""
基於用戶問題生成3個不同的搜尋查詢，以收集全面的信息。

用戶問題: {research_topic}
當前日期: 2025年8月19日

請生成多樣化的搜尋查詢，確保能找到足夠的相關結果。

以 JSON 格式返回查詢列表和合理性解釋。
"""

    # 生成搜尋查詢
    try:
        result = structured_llm.invoke(formatted_prompt)
        return {"search_query": result.query}
    except Exception as e:
        logger.error(f"查詢生成失敗: {e}")
        return {"search_query": [research_topic]}

def continue_to_web_research(state: QueryGenerationState):
    """Google 的 Send 機制"""
    return [
        Send("web_research", {"search_query": search_query, "id": int(idx)})
        for idx, search_query in enumerate(state["search_query"])
    ]

def web_research(state: WebSearchState, config: RunnableConfig) -> OverallState:
    """網路研究"""
    query = state["search_query"]
    search_id = state["id"]
    
    try:
        # 使用 Tavily 搜尋
        search_tool = TavilySearchResults(max_results=5)
        results = search_tool.invoke(query)
        
        # 格式化結果
        if results:
            modified_text = f"搜尋查詢: {query}\n\n"
            for i, result in enumerate(results, 1):
                modified_text += f"{i}. {result.get('title', '無標題')}\n"
                modified_text += f"   內容: {result.get('content', '無內容')[:200]}...\n"
                modified_text += f"   來源: {result.get('url', '無網址')}\n\n"
        else:
            modified_text = f"搜尋查詢: {query}\n沒有找到結果"
        
        # 格式化來源
        sources_gathered = [
            {"query": query, "id": search_id, "url": result.get('url', '')} 
            for result in results[:3]
        ]
        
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

def reflection(state: OverallState) -> Dict[str, Any]:
    """反思分析 - 複製成功版本的簡單邏輯"""
    logger.info("🤔 開始反思分析")
    
    # 分析搜尋結果
    results = state.get("web_research_result", [])
    research_topic = get_research_topic(state.get("messages", []))
    
    llm = get_model("gpt-4o", temperature=0.1)
    structured_llm = llm.with_structured_output(Reflection)
    
    prompt = f"""
分析以下搜尋結果，判斷是否足夠回答用戶問題。

用戶問題: {research_topic}

搜尋結果:
{chr(10).join(results)}

請評估信息是否足夠，識別知識缺口，並建議後續查詢。
"""
    
    try:
        result = structured_llm.invoke(prompt)
        logger.info(f"📊 反思結果: {'足夠' if result.is_sufficient else '不足夠'}")
        
        current_loop = state.get("research_loop_count", 0) + 1
        
        return {
            "is_sufficient": result.is_sufficient,
            "research_loop_count": current_loop,
        }
        
    except Exception as e:
        logger.error(f"❌ 反思失敗: {e}")
        return {
            "is_sufficient": True,  # 出錯時停止
            "research_loop_count": state.get("research_loop_count", 0) + 1,
        }

def should_continue_research(state: OverallState) -> str:
    """決定是否繼續研究 - 複製成功版本的簡單邏輯"""
    max_loops = 2  # 固定最大循環
    current_loop = state.get("research_loop_count", 0)
    is_sufficient = state.get("is_sufficient", False)
    
    logger.info(f"🎯 評估: 循環 {current_loop}/{max_loops}, 足夠: {is_sufficient}")
    
    if is_sufficient or current_loop >= max_loops:
        return "finalize_answer"
    else:
        return "generate_query"

def finalize_answer(state: OverallState, config: RunnableConfig):
    """最終答案生成"""
    configurable = Configuration.from_runnable_config(config)
    reasoning_model = state.get("reasoning_model", configurable.answer_model)

    # 格式化 prompt
    research_topic = get_research_topic(state.get("messages", []))
    result_count = len(state.get("web_research_result", []))
    
    formatted_prompt = f"""
研究主題：{research_topic}
研究結果數量：{result_count}

請基於收集的研究結果，生成完整的答案。用繁體中文回答。
"""

    # 初始化推理模型
    llm = get_model(reasoning_model, temperature=0, max_retries=2)
    
    try:
        result = llm.invoke(formatted_prompt)
        return {
            "messages": [AIMessage(content=result.content)],
            "sources_gathered": state.get("sources_gathered", []),
        }
    except Exception as e:
        logger.error(f"答案生成失敗: {e}")
        return {
            "messages": [AIMessage(content=f"很抱歉，答案生成失敗：{str(e)}")],
            "sources_gathered": state.get("sources_gathered", []),
        }

# 創建圖 - 使用 Google 的 config_schema
builder = StateGraph(OverallState, config_schema=Configuration)

# 添加節點
builder.add_node("generate_query", generate_query)
builder.add_node("web_research", web_research)
builder.add_node("reflection", reflection)
builder.add_node("finalize_answer", finalize_answer)

# 設置邊 - 使用成功版本的簡單循環邏輯
builder.add_edge(START, "generate_query")
builder.add_conditional_edges("generate_query", continue_to_web_research, ["web_research"])
builder.add_edge("web_research", "reflection")
builder.add_conditional_edges("reflection", should_continue_research, ["generate_query", "finalize_answer"])
builder.add_edge("finalize_answer", END)

# 編譯圖
graph = builder.compile(name="final-correct-agent")

logger.info("✅ Final Correct Agent 構建完成")

__all__ = ["graph"]
