"""
Intent Understanding with Complete Context - 完整上下文的意圖理解節點
給 Agent 完整清楚的角色定義和環境說明
"""
from typing import Dict, Any, List
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
from datetime import datetime, timedelta
import os
import logging

from workflows.enhanced.enhanced_state import EnhancedOverallState

logger = logging.getLogger(__name__)


class RequirementAnalysis(BaseModel):
    """需求分析結構"""
    user_goal: str = Field(description="用戶的真正目標")
    explicit_requirements: List[str] = Field(description="明確提到的需求")
    implicit_requirements: List[str] = Field(description="隱含的需求")
    constraints: List[str] = Field(description="約束條件")
    complexity_assessment: str = Field(description="複雜度評估")
    success_criteria: List[str] = Field(description="成功標準")
    strategy_suggestions: List[str] = Field(description="給後續節點的策略建議")


def intent_understanding(state: EnhancedOverallState, config: RunnableConfig, *, store) -> dict:
    """
    🎯 意圖理解專家：深度分析用戶需求
    """
    
    # 處理消息格式
    last_message = state["messages"][-1]
    if hasattr(last_message, 'content'):
        user_request = last_message.content
    elif isinstance(last_message, dict):
        user_request = last_message.get('content', str(last_message))
    else:
        user_request = str(last_message)
    
    # 計算具體時間
    now = datetime.now()
    yesterday = now - timedelta(days=1)
    yesterday_date = yesterday.strftime("%Y年%m月%d日")
    yesterday_start = yesterday.strftime("%Y-%m-%d 00:00:00")
    yesterday_end = yesterday.strftime("%Y-%m-%d 23:59:59")
    
    # 初始化 LLM
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0.1,
        max_retries=2,
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    
    # 使用結構化輸出
    structured_llm = llm.with_structured_output(RequirementAnalysis)
    
    # 完整上下文 prompt
    prompt = f"""
【你的身份】
你是一個專業的需求分析專家。

【你的工作環境】
- 你在一個 Enhanced ReAct Workflow 系統中工作
- 這是一個 AI 工作流，支持多輪循環執行，直到完全滿足用戶需求
- 你是第一個節點：Intent Understanding（意圖理解）
- 你的工作是深度分析和理解用戶的真正需求

【你的具體角色】
- 你是需求分析專家，專門深度理解用戶要什麼
- 你不負責制定執行策略，那是後續節點的工作
- 你的分析結果會成為後續策略制定的重要基礎

【後續工作流程】
你分析完成後，工作流會這樣進行：
1. 下一個節點：Strategic Reasoning 專家會基於你的分析制定執行策略和具體計劃
2. 然後：執行系統會調用各種工具（搜索、網頁提取、內容分析等）執行具體操作
3. 接著：Observing 專家會評估執行結果和品質
4. 最後：根據評估決定是否需要回到 Strategic Reasoning 進行下一輪調整
5. 循環：直到完全滿足用戶需求或達到品質標準

【重要時間信息】
- 當前時間：{now.strftime("%Y年%m月%d日 %H:%M")}
- 昨天的具體日期：{yesterday_date}
- 昨天的完整時間範圍：{yesterday_start} 到 {yesterday_end}

【用戶原始請求】
{user_request}

【你需要深度分析】
請深度分析用戶的真正需求：

user_goal: [用戶的最終目標是什麼？不只是表面請求，而是深層目的]

explicit_requirements: [用戶明確提到的具體需求，逐項列出]

implicit_requirements: [用戶沒說但必須滿足的隱含需求]

constraints: [時間、格式、來源、品質等約束條件]

complexity_assessment: [這個任務的複雜度如何？為什麼？]

success_criteria: [什麼情況下用戶會認為任務成功完成？]

strategy_suggestions: [基於你的分析，給 Strategic Reasoning 專家什麼策略建議？]

請提供完整且深入的需求分析。
"""
    
    try:
        analysis_result = structured_llm.invoke(prompt)
        
        return {
            "user_intent_analysis": {
                "user_goal": analysis_result.user_goal,
                "complexity_assessment": analysis_result.complexity_assessment,
                "strategy_suggestions": analysis_result.strategy_suggestions
            },
            "structured_requirements": {
                "explicit_requirements": analysis_result.explicit_requirements,
                "implicit_requirements": analysis_result.implicit_requirements,
                "constraints": analysis_result.constraints,
                "success_criteria": analysis_result.success_criteria
            },
            "time_context": {
                "yesterday_date": yesterday_date,
                "yesterday_start": yesterday_start,
                "yesterday_end": yesterday_end,
                "current_time": now.strftime("%Y-%m-%d %H:%M:%S")
            },
            "analysis_metadata": {
                "analysis_completeness": "comprehensive",
                "next_node": "strategic_reasoning",
                "workflow_position": "first_node"
            },
            "original_user_request": user_request
        }
        
    except Exception as e:
        logger.error(f"意圖分析失敗: {e}")
        return {
            "user_intent_analysis": {
                "user_goal": user_request,
                "complexity_assessment": "需要進一步分析",
                "strategy_suggestions": ["使用基礎搜索策略"]
            },
            "structured_requirements": {
                "explicit_requirements": [user_request],
                "implicit_requirements": ["提供準確信息"],
                "constraints": ["無特殊約束"],
                "success_criteria": ["回答用戶問題"]
            },
            "time_context": {
                "yesterday_date": yesterday_date,
                "yesterday_start": yesterday_start,
                "yesterday_end": yesterday_end,
                "current_time": now.strftime("%Y-%m-%d %H:%M:%S")
            },
            "analysis_metadata": {
                "analysis_completeness": "basic",
                "next_node": "strategic_reasoning",
                "workflow_position": "first_node"
            },
            "original_user_request": user_request,
            "error": str(e)
        }
