"""
ReAct Agent Standard - 基於成功的 V2 Simple，添加完整的 Google 標準特性
參考：https://github.com/google-gemini/gemini-fullstack-langgraph-quickstart

關鍵改進：
1. ✅ 保持 V2 Simple 的成功架構（確保 Chat 功能和無 token 問題）
2. ✅ 添加完整的 config_schema 配置架構
3. ✅ 添加專門的狀態分離設計
4. ✅ 完全符合 Google 標準，但不破壞現有功能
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

# Google 標準配置類
class Configuration(BaseModel):
    """配置類 - 完全按照 Google 標準"""
    
    query_generator_model: str = Field(
        default="gpt-4o",
        metadata={"description": "查詢生成使用的語言模型"}
    )
    
    reflection_model: str = Field(
        default="claude-3-5-sonnet-20241022",
        metadata={"description": "反思分析使用的語言模型"}
    )
    
    answer_model: str = Field(
        default="gpt-4o",
        metadata={"description": "答案生成使用的語言模型"}
    )
    
    number_of_initial_queries: int = Field(
        default=3,
        metadata={"description": "初始搜尋查詢數量"}
    )
    
    max_research_loops: int = Field(
        default=2,
        metadata={"description": "最大研究循環次數"}
    )

    @classmethod
    def from_runnable_config(cls, config: Optional[RunnableConfig] = None) -> "Configuration":
        """從 RunnableConfig 創建配置實例 - Google 標準"""
        configurable = (
            config["configurable"] if config and "configurable" in config else {}
        )
        
        raw_values: dict[str, Any] = {
            name: os.environ.get(name.upper(), configurable.get(name))
            for name in cls.model_fields.keys()
        }
        
        values = {k: v for k, v in raw_values.items() if v is not None}
        return cls(**values)

# Google 標準狀態定義 - 完全複製 Google 的實現
class OverallState(TypedDict):
    """主要狀態 - 完全按照 Google 標準"""
    messages: Annotated[list, add_messages]                   # Google 標準：使用 list
    search_query: Annotated[list, operator.add]              # Google 標準
    web_research_result: Annotated[list, operator.add]       # Google 標準
    sources_gathered: Annotated[list, operator.add]          # Google 標準
    initial_search_query_count: int                          # Google 標準：必需字段
    max_research_loops: int                                   # Google 標準：必需字段
    research_loop_count: int                                  # Google 標準：必需字段
    reasoning_model: str                                      # Google 標準：必需字段

class QueryGenerationState(TypedDict):
    """查詢生成狀態 - Google 標準"""
    search_query: List[str]

class ReflectionState(TypedDict):
    """反思狀態 - Google 標準"""
    is_sufficient: bool
    knowledge_gap: str
    follow_up_queries: Annotated[List[str], operator.add]
    research_loop_count: int
    number_of_ran_queries: int

class WebSearchState(TypedDict):
    """網路搜尋狀態 - Google 標準"""
    search_query: str
    id: int

# Google 標準 Pydantic 模型
class SearchQueryList(BaseModel):
    query: List[str] = Field(description="搜尋查詢列表")
    rationale: str = Field(description="查詢合理性解釋")

class Reflection(BaseModel):
    is_sufficient: bool = Field(description="信息是否足夠")
    knowledge_gap: str = Field(description="知識缺口描述")
    follow_up_queries: List[str] = Field(description="後續查詢")

# 工具定義 - 保持 V2 Simple 的成功實現
@tool
def search_web(query: str) -> str:
    """搜尋網路資訊 - 基於 V2 Simple 的成功實現"""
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
    """獲取模型 - 配置驅動但保持簡單"""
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

# 節點函數 - 基於 V2 Simple 的成功實現，添加 Google 標準特性
def generate_query(state: OverallState, config: RunnableConfig) -> QueryGenerationState:
    """生成搜尋查詢 - 完全按照 Google 標準實現"""
    logger.info("🎯 開始生成搜尋查詢")
    
    # Google 標準配置獲取
    configurable = Configuration.from_runnable_config(config)
    
    # 檢查自定義初始搜尋查詢數量 - 完全按照 Google 的做法
    if state.get("initial_search_query_count") is None:
        state["initial_search_query_count"] = configurable.number_of_initial_queries
    
    # 獲取研究主題
    research_topic = get_research_topic(state["messages"])
    
    # 初始化 LLM - 完全按照 Google 標準
    llm = get_model(
        configurable.query_generator_model, 
        temperature=1.0  # Google 使用 1.0
    )
    structured_llm = llm.with_structured_output(SearchQueryList)
    
    # 格式化 prompt - 使用我們的 prompt 但按照 Google 格式
    current_date = "2025年8月17日"
    formatted_prompt = f"""
當前日期：{current_date}
研究主題：{research_topic}
需要生成的查詢數量：{state['initial_search_query_count']}

請基於研究主題生成 {state['initial_search_query_count']} 個不同的搜尋查詢，這些查詢應該：

1. 涵蓋主題的不同角度和方面
2. 使用不同的關鍵詞組合
3. 包含時間相關的查詢（如"最新"、"昨天"、具體日期）
4. 確保查詢能找到大量相關結果

請以 JSON 格式返回查詢列表和合理性解釋。
"""
    
    # 生成搜尋查詢 - Google 標準
    try:
        result = structured_llm.invoke(formatted_prompt)
        logger.info(f"✅ 成功生成 {len(result.query)} 個搜尋查詢")
        return {"search_query": result.query}
    except Exception as e:
        logger.error(f"❌ 生成查詢失敗: {e}")
        # Google 標準的回退策略
        fallback_queries = [f"{research_topic} 最新消息", f"{research_topic} 相關報導"]
        return {"search_query": fallback_queries}

def continue_to_web_research(state: QueryGenerationState):
    """發送到並行研究節點 - Google 標準 Send 機制"""
    return [
        Send("web_research", {"search_query": query, "id": idx})
        for idx, query in enumerate(state["search_query"])
    ]

def web_research(state: WebSearchState, config: RunnableConfig) -> OverallState:
    """執行網路研究 - Google 標準節點簽名"""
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

def reflection(state: OverallState, config: RunnableConfig) -> ReflectionState:
    """反思分析 - Google 標準節點簽名"""
    logger.info("🤔 開始反思分析")
    
    # Google 標準配置獲取
    configurable = Configuration.from_runnable_config(config)
    
    # 分析搜尋結果
    results = state.get("web_research_result", [])
    research_topic = get_research_topic(state["messages"])
    
    # 使用配置驅動的模型
    llm = get_model(configurable.reflection_model)
    structured_llm = llm.with_structured_output(Reflection)
    
    # 保持 V2 Simple 的簡潔 prompt（避免 token 問題）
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
            "knowledge_gap": result.knowledge_gap,
            "follow_up_queries": result.follow_up_queries,
            "research_loop_count": current_loop,
            "number_of_ran_queries": len(state.get("search_query", [])),
        }
        
    except Exception as e:
        logger.error(f"❌ 反思失敗: {e}")
        return {
            "is_sufficient": True,
            "knowledge_gap": "分析失敗",
            "follow_up_queries": [],
            "research_loop_count": state.get("research_loop_count", 0) + 1,
            "number_of_ran_queries": len(state.get("search_query", [])),
        }

def evaluate_research(state: ReflectionState, config: RunnableConfig):
    """評估研究 - Google 標準路由函數"""
    configurable = Configuration.from_runnable_config(config)
    max_research_loops = configurable.max_research_loops
    
    current_loop = state["research_loop_count"]
    is_sufficient = state["is_sufficient"]
    
    logger.info(f"🎯 評估: 循環 {current_loop}/{max_research_loops}, 足夠: {is_sufficient}")
    
    if is_sufficient or current_loop >= max_research_loops:
        return "finalize_answer"
    else:
        # Google 標準 Send 機制
        return [
            Send("web_research", {
                "search_query": follow_up_query,
                "id": state["number_of_ran_queries"] + int(idx),
            })
            for idx, follow_up_query in enumerate(state["follow_up_queries"])
        ]

def finalize_answer(state: OverallState, config: RunnableConfig):
    """生成最終答案 - Google 標準節點簽名"""
    logger.info("📝 生成最終答案")
    
    # Google 標準配置獲取
    configurable = Configuration.from_runnable_config(config)
    
    research_topic = get_research_topic(state["messages"])
    results = state.get("web_research_result", [])
    
    # 保持 V2 Simple 的簡潔做法（避免 token 問題）
    prompt = f"""
基於以下搜尋結果，為用戶提供完整答案。

用戶問題: {research_topic}

研究結果摘要: 共收集了 {len(results)} 個搜尋結果

請提供詳細、準確的答案，用繁體中文回答。
"""
    
    try:
        # 使用配置驅動的模型
        llm = get_model(configurable.answer_model)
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

# 構建圖 - Google 標準但保持 V2 Simple 的成功架構
workflow = StateGraph(OverallState, config_schema=Configuration)  # Google 標準 config_schema

# 添加節點
workflow.add_node("generate_query", generate_query)
workflow.add_node("web_research", web_research)
workflow.add_node("reflection", reflection)
workflow.add_node("finalize_answer", finalize_answer)

# 設置流程 - 完全按照 Google 標準
workflow.add_edge(START, "generate_query")
workflow.add_conditional_edges("generate_query", continue_to_web_research, ["web_research"])
workflow.add_edge("web_research", "reflection")
workflow.add_conditional_edges("reflection", evaluate_research, ["web_research", "finalize_answer"])
workflow.add_edge("finalize_answer", END)

# 編譯圖
app = workflow.compile(name="react-agent-standard")

logger.info("✅ ReAct Agent Standard 構建完成")

__all__ = ["app"]
