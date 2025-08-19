"""
ReAct Chatbot - 按照 Google Gemini LangGraph 標準實現
包含 Reflection & Knowledge Gap Analysis 和 Iterative Refinement
參考：https://github.com/google-gemini/gemini-fullstack-langgraph-quickstart
"""
from typing import Annotated, Sequence, TypedDict, List, Dict, Any, Literal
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

# 載入環境變數
load_dotenv()

logger = logging.getLogger(__name__)

# 狀態定義 - 按照 Google 的多層狀態設計
class AgentState(TypedDict):
    """主要 Agent 狀態"""
    messages: Annotated[Sequence[BaseMessage], add_messages]
    search_queries: List[str]
    search_results: List[str]
    knowledge_gaps: List[str]
    research_loop_count: int
    is_sufficient: bool
    max_research_loops: int

# Pydantic 模型用於結構化輸出
class SearchQueryList(BaseModel):
    """搜尋查詢列表"""
    queries: List[str] = Field(description="生成的搜尋查詢列表")

class ReflectionResult(BaseModel):
    """反思結果"""
    is_sufficient: bool = Field(description="當前信息是否足夠回答用戶問題")
    knowledge_gaps: List[str] = Field(description="識別出的知識缺口")
    follow_up_queries: List[str] = Field(description="後續搜尋查詢")

# 工具定義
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

# 模型配置
def get_model():
    if os.getenv("OPENAI_API_KEY"):
        return ChatOpenAI(
            model="gpt-4o",
            temperature=0.1
        )
    elif os.getenv("ANTHROPIC_API_KEY"):
        return ChatAnthropic(
            model="claude-3-5-sonnet-20241022",  # 使用穩定版本
            temperature=0.1
        )
    else:
        raise ValueError("需要設置 OPENAI_API_KEY 或 ANTHROPIC_API_KEY")

model = get_model()

# 節點函數 - 按照 Google 的實現方式
def generate_queries(state: AgentState, config: RunnableConfig) -> AgentState:
    """生成初始搜尋查詢 - 按照 Google 的方式"""
    try:
        # 獲取用戶問題
        user_message = None
        for msg in reversed(state["messages"]):
            if hasattr(msg, 'content') and msg.content:
                user_message = str(msg.content)
                break
        
        if not user_message:
            return {"search_queries": ["動區 昨天 文章"], "research_loop_count": 0, "is_sufficient": False, "max_research_loops": 3}
        
        # 使用結構化輸出生成多個搜尋查詢
        structured_llm = model.with_structured_output(SearchQueryList)
        
        prompt = f"""
基於用戶問題生成3-5個不同的搜尋查詢，以收集全面的信息。

用戶問題: {user_message}

當前日期: 2025年8月17日

生成策略:
1. 使用不同的關鍵詞組合
2. 包含時間相關的查詢（如"昨天"、"最新"、"2025年8月16日"）
3. 使用不同的搜尋角度
4. 確保查詢能找到大量相關結果

請生成搜尋查詢列表：
"""
        
        result = structured_llm.invoke(prompt)
        
        return {
            "search_queries": result.queries,
            "research_loop_count": 0,
            "is_sufficient": False,
            "max_research_loops": 3,
            "search_results": []
        }
        
    except Exception as e:
        logger.error(f"生成查詢失敗: {e}")
        return {
            "search_queries": ["動區 昨天 文章", "BlockTempo 最新文章", "動區 2025年8月16日"],
            "research_loop_count": 0,
            "is_sufficient": False,
            "max_research_loops": 3,
            "search_results": []
        }

def web_research(state: AgentState) -> AgentState:
    """執行網路研究 - 按照 Google 的並行搜尋方式"""
    try:
        search_results = []
        
        for query in state["search_queries"]:
            result = search_web.invoke({"query": query})
            search_results.append(f"查詢: {query}\n{result}")
            logger.info(f"完成搜尋: {query}")
        
        return {
            "search_results": search_results
        }
        
    except Exception as e:
        logger.error(f"網路研究失敗: {e}")
        return {"search_results": [f"搜尋失敗: {str(e)}"]}

def reflection(state: AgentState, config: RunnableConfig) -> AgentState:
    """反思和知識缺口分析 - 按照 Google 的方式"""
    try:
        # 獲取用戶原始問題
        user_message = None
        for msg in reversed(state["messages"]):
            if hasattr(msg, 'content') and msg.content:
                user_message = str(msg.content)
                break
        
        # 分析搜尋結果
        all_results = "\n\n---\n\n".join(state["search_results"])
        
        structured_llm = model.with_structured_output(ReflectionResult)
        
        prompt = f"""
分析以下搜尋結果，判斷是否足夠回答用戶問題。

用戶問題: {user_message}

搜尋結果:
{all_results}

請評估:
1. 當前信息是否足夠完整回答用戶問題？
2. 還有哪些知識缺口？
3. 如果不足夠，需要什麼額外的搜尋查詢？

重要: 如果用戶要求特定數量的文章（如20-30篇），請檢查是否已收集到足夠數量。
"""
        
        result = structured_llm.invoke(prompt)
        
        return {
            "is_sufficient": result.is_sufficient,
            "knowledge_gaps": result.knowledge_gaps,
            "research_loop_count": state.get("research_loop_count", 0) + 1
        }
        
    except Exception as e:
        logger.error(f"反思失敗: {e}")
        return {
            "is_sufficient": True,  # 出錯時停止循環
            "knowledge_gaps": [],
            "research_loop_count": state.get("research_loop_count", 0) + 1
        }

def should_continue_research(state: AgentState) -> Literal["web_research", "finalize_answer"]:
    """評估是否繼續研究 - 按照 Google 的條件判斷"""
    max_loops = state.get("max_research_loops", 3)
    current_loop = state.get("research_loop_count", 0)
    
    if state.get("is_sufficient", False) or current_loop >= max_loops:
        return "finalize_answer"
    else:
        return "web_research"

def finalize_answer(state: AgentState, config: RunnableConfig) -> AgentState:
    """最終答案生成 - 按照 Google 的方式"""
    try:
        # 獲取用戶問題
        user_message = None
        for msg in reversed(state["messages"]):
            if hasattr(msg, 'content') and msg.content:
                user_message = str(msg.content)
                break
        
        # 整合所有搜尋結果
        all_results = "\n\n---\n\n".join(state["search_results"])
        
        prompt = f"""
基於以下搜尋結果，為用戶提供完整、準確的答案。

用戶問題: {user_message}

搜尋結果:
{all_results}

請提供:
1. 完整回答用戶問題
2. 統計找到的文章數量
3. 如果用戶要求特定數量，說明是否達成
4. 包含相關的網址和來源

用繁體中文回答。
"""
        
        response = model.invoke([SystemMessage(content=prompt)])
        
        return {
            "messages": [AIMessage(content=response.content)]
        }
        
    except Exception as e:
        logger.error(f"最終答案生成失敗: {e}")
        return {
            "messages": [AIMessage(content=f"抱歉，生成答案時發生錯誤: {str(e)}")]
        }

# 構建圖 - 按照 Google 的架構
workflow = StateGraph(AgentState)

# 添加節點
workflow.add_node("generate_queries", generate_queries)
workflow.add_node("web_research", web_research)
workflow.add_node("reflection", reflection)
workflow.add_node("finalize_answer", finalize_answer)

# 設置流程
workflow.add_edge(START, "generate_queries")
workflow.add_edge("generate_queries", "web_research")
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
app = workflow.compile()

logger.info("✅ 按照 Google 標準的 ReAct Agent 初始化完成")

__all__ = ["app"]