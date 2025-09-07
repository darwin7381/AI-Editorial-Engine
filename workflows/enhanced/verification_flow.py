"""
Verification Flow - 驗證流程
用於驗證信息準確性的任務
"""
from langgraph.graph import StateGraph, START, END
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
import os

from workflows.enhanced.enhanced_state import EnhancedOverallState


def verification_execution(state: EnhancedOverallState, config: RunnableConfig, *, store) -> dict:
    """驗證執行"""
    
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0.1,
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    
    current_results = state.get("web_research_result", [])
    
    verification_prompt = f"""
    驗證當前收集的信息是否準確和完整：
    {chr(10).join([str(result) for result in current_results])}
    
    請提供驗證結果和建議。
    """
    
    try:
        response = llm.invoke(verification_prompt)
        return {
            "web_research_result": [{
                "tool": "verification",
                "content": response.content,
                "source": "verification_analysis"
            }],
            "verification_completed": True
        }
    except Exception as e:
        return {
            "web_research_result": [{
                "tool": "verification",
                "content": f"驗證失敗: {str(e)}",
                "source": "error"
            }],
            "verification_completed": False
        }


def create_verification_subgraph():
    """創建驗證子圖"""
    
    # 直接返回執行函數
    return verification_execution
