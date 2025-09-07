"""
Synthesis Flow - 綜合分析流程
用於分析整理現有信息的任務
"""
from langgraph.graph import StateGraph, START, END
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
import os

from workflows.enhanced.enhanced_state import EnhancedOverallState


def synthesis_execution(state: EnhancedOverallState, config: RunnableConfig, *, store) -> dict:
    """綜合分析執行"""
    
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0.1,
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    
    current_results = state.get("web_research_result", [])
    original_request = state.get("original_user_request", "")
    
    synthesis_prompt = f"""
    基於收集的信息，進行綜合分析和整理：
    
    原始用戶請求：{original_request}
    
    收集的信息：
    {chr(10).join([str(result) for result in current_results])}
    
    請整理出結構化的最終結果。
    """
    
    try:
        response = llm.invoke(synthesis_prompt)
        return {
            "web_research_result": [{
                "tool": "synthesis",
                "content": response.content,
                "source": "synthesis_analysis"
            }],
            "synthesis_completed": True
        }
    except Exception as e:
        return {
            "web_research_result": [{
                "tool": "synthesis",
                "content": f"綜合分析失敗: {str(e)}",
                "source": "error"
            }],
            "synthesis_completed": False
        }


def create_synthesis_subgraph():
    """創建綜合分析子圖"""
    
    # 直接返回執行函數
    return synthesis_execution
