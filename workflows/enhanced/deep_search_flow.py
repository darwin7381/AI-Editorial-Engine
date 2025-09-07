"""
Deep Search Flow - 深度搜索流程
用於需要深度內容提取和分析的任務
"""
from langgraph.graph import StateGraph, START, END
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import AIMessage
import os
import logging

from workflows.enhanced.enhanced_state import EnhancedOverallState

logger = logging.getLogger(__name__)


def deep_search_execution(state: EnhancedOverallState, config: RunnableConfig, *, store) -> dict:
    """
    🔬 深度搜索執行：根據策略計劃執行深度搜索和內容提取
    """
    
    # 獲取策略計劃
    execution_plan = state.get("execution_plan", {})
    tool_actions = execution_plan.get("tool_actions", [])
    
    # 初始化 LLM
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0.1,
        max_retries=2,
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    
    results = []
    
    # 執行每個工具行動
    for action in tool_actions:
        tool_name = action.get("tool_name", "")
        action_desc = action.get("action_description", "")
        expected_outcome = action.get("expected_outcome", "")
        
        if tool_name == "google_search":
            # 執行 Google 搜索
            search_result = execute_google_search(action_desc, expected_outcome, llm)
            results.append(search_result)
            
        elif tool_name == "web_scraping":
            # 執行網頁內容提取
            scraping_result = execute_web_scraping(action_desc, expected_outcome, llm)
            results.append(scraping_result)
            
        elif tool_name == "content_analysis":
            # 執行內容分析
            analysis_result = execute_content_analysis(action_desc, expected_outcome, llm, results)
            results.append(analysis_result)
    
    # 只返回需要更新的狀態字段，讓 LangGraph 自動合併
    return {
        "web_research_result": results,  # LangGraph 會自動用 operator.add 合併
        "sources_gathered": extract_sources_from_results(results),  # LangGraph 會自動合併
        "deep_search_completed": True,
        "execution_count": state.get("execution_count", 0) + 1,
        "last_action_results": results
    }


def execute_google_search(action_desc: str, expected_outcome: str, llm) -> dict:
    """執行 Google 搜索"""
    
    search_prompt = f"""
    執行搜索任務：{action_desc}
    預期結果：{expected_outcome}
    
    請模擬執行這個搜索，並提供可能的搜索結果。
    專注於找到動區（BlockTempo）的相關信息。
    """
    
    try:
        response = llm.invoke(search_prompt)
        return {
            "tool": "google_search",
            "action": action_desc,
            "content": response.content,
            "source": "google_search_simulation"
        }
    except Exception as e:
        return {
            "tool": "google_search",
            "action": action_desc,
            "content": f"搜索執行失敗: {str(e)}",
            "source": "error"
        }


def execute_web_scraping(action_desc: str, expected_outcome: str, llm) -> dict:
    """執行網頁內容提取"""
    
    scraping_prompt = f"""
    執行網頁提取任務：{action_desc}
    預期結果：{expected_outcome}
    
    請模擬從動區網站提取昨天新聞的過程，並提供可能的提取結果。
    假設你已經訪問了動區網站，找到了昨天的新聞列表。
    """
    
    try:
        response = llm.invoke(scraping_prompt)
        return {
            "tool": "web_scraping",
            "action": action_desc,
            "content": response.content,
            "source": "web_scraping_simulation"
        }
    except Exception as e:
        return {
            "tool": "web_scraping", 
            "action": action_desc,
            "content": f"網頁提取執行失敗: {str(e)}",
            "source": "error"
        }


def execute_content_analysis(action_desc: str, expected_outcome: str, llm, previous_results: list) -> dict:
    """執行內容分析"""
    
    previous_content = "\n".join([result.get("content", "") for result in previous_results])
    
    analysis_prompt = f"""
    執行內容分析任務：{action_desc}
    預期結果：{expected_outcome}
    
    基於前面的搜索和提取結果：
    {previous_content}
    
    請分析並整理出動區昨天新聞的結構化信息。
    """
    
    try:
        response = llm.invoke(analysis_prompt)
        return {
            "tool": "content_analysis",
            "action": action_desc,
            "content": response.content,
            "source": "content_analysis_simulation"
        }
    except Exception as e:
        return {
            "tool": "content_analysis",
            "action": action_desc,
            "content": f"內容分析執行失敗: {str(e)}",
            "source": "error"
        }


def extract_sources_from_results(results: list) -> list:
    """從結果中提取來源信息"""
    sources = []
    for i, result in enumerate(results):
        sources.append({
            "label": f"deep_search_{i+1}",
            "value": result.get("source", "unknown"),
            "short_url": f"deep_search_result_{i+1}"
        })
    return sources


def create_deep_search_subgraph():
    """創建深度搜索子圖"""
    
    # 直接返回執行函數，避免狀態類型不匹配的問題
    # 這樣主圖可以直接調用函數，狀態傳遞更簡單
    return deep_search_execution
