"""
ReAct Agent Final - 基於 V2 Simple 的成功架構，只添加 Google 的 config_schema
確保 Chat 功能可用 + Google 標準配置

策略：
1. ✅ 完全複製 V2 Simple 的成功狀態定義（確保 Chat 可用）
2. ✅ 只添加 Google 的 config_schema（不改變其他任何東西）
3. ✅ 保持所有成功的節點實現
"""
from typing import Annotated, Sequence, TypedDict, List, Dict, Any, Literal, Optional
from langchain_core.messages import BaseMessage, SystemMessage, AIMessage
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_community.document_loaders import WebBaseLoader
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.types import Send
from pydantic import BaseModel, Field
import logging
import os
from dotenv import load_dotenv
from typing_extensions import Annotated
import operator

# 載入環境變數
load_dotenv()
logger = logging.getLogger(__name__)

# Google 標準配置類 - 唯一的添加
class Configuration(BaseModel):
    query_generator_model: str = Field(default="gpt-4o")
    reflection_model: str = Field(default="claude-3-5-sonnet-20241022")
    answer_model: str = Field(default="gpt-4o")
    number_of_initial_queries: int = Field(default=3)
    max_research_loops: int = Field(default=2)

    @classmethod
    def from_runnable_config(cls, config: Optional[RunnableConfig] = None) -> "Configuration":
        configurable = config["configurable"] if config and "configurable" in config else {}
        raw_values = {name: os.environ.get(name.upper(), configurable.get(name)) for name in cls.model_fields.keys()}
        values = {k: v for k, v in raw_values.items() if v is not None}
        return cls(**values)

# 完全複製 V2 Simple 的成功狀態定義
class OverallState(TypedDict):
    """主要狀態 - 完全複製 V2 Simple 的成功定義"""
    messages: Annotated[Sequence[BaseMessage], add_messages]  # 關鍵：支持 Chat
    search_query: Annotated[List[str], operator.add]          # 累積搜尋查詢
    web_research_result: Annotated[List[str], operator.add]   # 累積研究結果
    sources_gathered: Annotated[List[Dict], operator.add]     # 累積來源
    research_loop_count: int                                  # 循環計數
    is_sufficient: bool                                       # 是否足夠

# 完全複製 V2 Simple 的 Pydantic 模型
class SearchQueryList(BaseModel):
    query: List[str] = Field(description="搜尋查詢列表")
    rationale: str = Field(description="查詢合理性解釋")

class Reflection(BaseModel):
    is_sufficient: bool = Field(description="信息是否足夠")
    knowledge_gap: str = Field(description="知識缺口描述")
    follow_up_queries: List[str] = Field(description="後續查詢")

# 完全複製 V2 Simple 的工具定義
@tool
def search_web(query: str) -> str:
    """搜尋網路資訊"""
    try:
        logger.info(f"🔍 搜尋: {query}")
        search_tool = TavilySearchResults(max_results=10)
        results = search_tool.invoke(query)
        
        if not results:
            return f"沒有找到關於 '{query}' 的搜尋結果"
        
        formatted_results = f"搜尋結果 '{query}' (共 {len(results)} 個):\n\n"
        for i, result in enumerate(results, 1):
            formatted_results += f"{i}. {result.get('title', '無標題')}\n"
            formatted_results += f"   網址: {result.get('url', '無網址')}\n"
            formatted_results += f"   摘要: {result.get('content', '無內容')}\n\n"
        
        return formatted_results
        
    except Exception as e:
        logger.error(f"搜尋失敗: {e}")
        return f"搜尋失敗: {str(e)}"

def get_model(model_name: str = "gpt-4o", temperature: float = 0.1):
    """獲取模型 - 添加配置支持"""
    if "gpt" in model_name.lower() and os.getenv("OPENAI_API_KEY"):
        return ChatOpenAI(model=model_name, temperature=temperature)
    elif "claude" in model_name.lower() and os.getenv("ANTHROPIC_API_KEY"):
        return ChatAnthropic(model=model_name, temperature=temperature)
    else:
        return ChatOpenAI(model="gpt-4o", temperature=temperature)

def get_research_topic(messages: Sequence[BaseMessage]) -> str:
    """從消息中提取研究主題"""
    if not messages:
        return "未指定主題"
    
    for msg in reversed(messages):
        if hasattr(msg, 'content') and msg.content:
            return str(msg.content)
    
    return "未指定主題"

# 完全複製 V2 Simple 的節點函數，只添加配置支持
def generate_query(state: OverallState, config: RunnableConfig) -> Dict[str, Any]:
    """生成搜尋查詢 - 添加配置支持但保持 V2 Simple 的成功邏輯"""
    logger.info("🎯 開始生成搜尋查詢")
    
    # 添加配置支持
    configurable = Configuration.from_runnable_config(config)
    
    # 完全複製 V2 Simple 的狀態初始化
    updates = {}
    if "research_loop_count" not in state:
        updates["research_loop_count"] = 0
    if "is_sufficient" not in state:
        updates["is_sufficient"] = False
    
    # 獲取研究主題
    research_topic = get_research_topic(state["messages"])
    
    # 使用配置驅動的模型（唯一的改進）
    llm = get_model(configurable.query_generator_model, temperature=1.0)
    structured_llm = llm.with_structured_output(SearchQueryList)
    
    # 完全複製 V2 Simple 的 prompt
    prompt = f"""
基於用戶問題生成 {configurable.number_of_initial_queries} 個不同的搜尋查詢，以收集全面的信息。

用戶問題: {research_topic}
當前日期: 2025年8月17日

請生成多樣化的搜尋查詢，確保能找到足夠的相關結果。

以 JSON 格式返回查詢列表和合理性解釋。
"""
    
    try:
        result = structured_llm.invoke(prompt)
        logger.info(f"✅ 成功生成 {len(result.query)} 個搜尋查詢")
        updates["search_query"] = result.query
        return updates
    except Exception as e:
        logger.error(f"❌ 生成查詢失敗: {e}")
        updates["search_query"] = [f"{research_topic} 最新消息", f"{research_topic} 詳細信息"]
        return updates

def continue_to_web_research(state: OverallState):
    """完全複製 V2 Simple 的實現"""
    return [
        Send("web_research", {"search_query": query, "id": idx})
        for idx, query in enumerate(state.get("search_query", []))
    ]

def web_research(state: Dict[str, Any]) -> Dict[str, Any]:
    """完全複製 V2 Simple 的實現"""
    query = state["search_query"]
    search_id = state.get("id", 0)
    
    logger.info(f"🔍 執行網路研究: {query}")
    
    try:
        search_result = search_web.invoke(query)
        
        return {
            "search_query": [query],
            "web_research_result": [search_result],
            "sources_gathered": [{"query": query, "id": search_id}],
        }
        
    except Exception as e:
        logger.error(f"❌ 網路研究失敗: {e}")
        return {
            "search_query": [query],
            "web_research_result": [f"搜尋失敗: {str(e)}"],
            "sources_gathered": [],
        }

def reflection(state: OverallState, config: RunnableConfig) -> Dict[str, Any]:
    """反思分析 - 添加配置支持但保持 V2 Simple 邏輯"""
    logger.info("🤔 開始反思分析")
    
    # 添加配置支持
    configurable = Configuration.from_runnable_config(config)
    
    # 完全複製 V2 Simple 的邏輯
    results = state.get("web_research_result", [])
    research_topic = get_research_topic(state["messages"])
    
    # 使用配置驅動的模型
    llm = get_model(configurable.reflection_model, temperature=1.0)
    structured_llm = llm.with_structured_output(Reflection)
    
    # 完全複製 V2 Simple 的 prompt
    prompt = f"""
分析以下搜尋結果，判斷是否足夠回答用戶問題。

用戶問題: {research_topic}

搜尋結果摘要: 共 {len(results)} 個結果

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
            "is_sufficient": True,
            "research_loop_count": state.get("research_loop_count", 0) + 1,
        }

def should_continue_research(state: OverallState) -> Literal["web_research", "finalize_answer"]:
    """完全複製 V2 Simple 的決策邏輯"""
    max_loops = 2
    current_loop = state.get("research_loop_count", 0)
    is_sufficient = state.get("is_sufficient", False)
    
    logger.info(f"🎯 評估: 循環 {current_loop}/{max_loops}, 足夠: {is_sufficient}")
    
    if is_sufficient or current_loop >= max_loops:
        return "finalize_answer"
    else:
        return "web_research"

def finalize_answer(state: OverallState, config: RunnableConfig) -> Dict[str, Any]:
    """生成最終答案 - 添加配置支持但保持 V2 Simple 邏輯"""
    logger.info("📝 生成最終答案")
    
    # 添加配置支持
    configurable = Configuration.from_runnable_config(config)
    
    research_topic = get_research_topic(state["messages"])
    results = state.get("web_research_result", [])
    
    # 完全複製 V2 Simple 的 prompt
    prompt = f"""
基於以下搜尋結果，為用戶提供完整答案。

用戶問題: {research_topic}

研究結果摘要: 共收集了 {len(results)} 個搜尋結果

請提供詳細、準確的答案，用繁體中文回答。
"""
    
    try:
        # 使用配置驅動的模型
        llm = get_model(configurable.answer_model, temperature=0)
        response = llm.invoke([SystemMessage(content=prompt)])
        logger.info("✅ 成功生成最終答案")
        
        return {
            "messages": [AIMessage(content=response.content)]
        }
        
    except Exception as e:
        logger.error(f"❌ 生成答案失敗: {e}")
        return {
            "messages": [AIMessage(content=f"抱歉，發生錯誤: {str(e)}")]
        }

# 構建圖 - 只添加 config_schema，其他完全複製 V2 Simple
workflow = StateGraph(OverallState, config_schema=Configuration)  # 唯一的改進

# 完全複製 V2 Simple 的節點和邊
workflow.add_node("generate_query", generate_query)
workflow.add_node("web_research", web_research)
workflow.add_node("reflection", reflection)
workflow.add_node("finalize_answer", finalize_answer)

workflow.add_edge(START, "generate_query")
workflow.add_conditional_edges("generate_query", continue_to_web_research, ["web_research"])
workflow.add_edge("web_research", "reflection")
workflow.add_conditional_edges(
    "reflection",
    should_continue_research,
    {
        "web_research": "web_research",
        "finalize_answer": "finalize_answer"
    }
)
workflow.add_edge("finalize_answer", END)

# 編譯圖
app = workflow.compile(name="react-agent-final")

logger.info("✅ ReAct Agent Final 構建完成")

__all__ = ["app"]
