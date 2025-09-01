"""
Strategic Reasoning with Complete Context - 完整上下文的策略推理節點
給 Agent 完整清楚的角色定義和環境說明，不用正則表達式解析
"""
from typing import Dict, Any, List
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
import os
import logging

from workflows.enhanced.enhanced_state import EnhancedOverallState

logger = logging.getLogger(__name__)


class ToolAction(BaseModel):
    """工具使用行動"""
    tool_name: str = Field(description="要使用的工具名稱")
    action_description: str = Field(description="用這個工具要做什麼事")
    expected_outcome: str = Field(description="預期達成的結果")


class ExecutionPlan(BaseModel):
    """執行計劃"""
    next_flow: str = Field(description="下一個要執行的流程")
    tool_actions: List[ToolAction] = Field(description="具體的工具使用計劃")
    checkpoints: List[str] = Field(description="檢查點清單")
    quality_threshold: float = Field(description="品質要求 0.0-1.0")
    reasoning: str = Field(description="策略推理說明")


def strategic_reasoning(state: EnhancedOverallState, config: RunnableConfig, *, store) -> dict:
    """
    🧠 策略推理與執行規劃專家
    """
    
    # 獲取完整的前置輸出
    intent_analysis = state.get("user_intent_analysis", {})
    requirements = state.get("structured_requirements", {})
    time_context = state.get("time_context", {})
    current_results = state.get("web_research_result", [])
    current_iteration = state.get("execution_count", 0)
    
    # 初始化 LLM
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0.1,
        max_retries=2,
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    
    # 使用結構化輸出，避免正則表達式
    structured_llm = llm.with_structured_output(ExecutionPlan)
    
    if current_iteration == 0:
        # 初始規劃 - 完整上下文
        prompt = f"""
【你的身份】
你是一個策略推理與執行規劃專家。

【你的工作環境】
- 你在一個 AI 工作流系統中工作
- 這是一個 Enhanced ReAct Workflow，支持多輪循環執行
- 你的工作是制定策略和詳細的執行計劃
- 你制定計劃後，會有專門的執行系統去調用各種工具完成具體操作

【你的具體角色】
- 你是第二個節點：Strategic Reasoning
- 前面的 Intent Understanding 專家已經分析了用戶需求
- 你的任務是基於他的分析，制定具體的執行策略和計劃
- 你制定的計劃會被執行系統使用，調用實際的工具來完成任務

【你現在的工作模式】
- 這是第 {current_iteration + 1} 輪規劃
- 這是初始規劃階段
- 你需要制定完整的執行策略
- 執行完成後，Observing 專家會評估結果
- 如果需要，會回到你這裡進行下一輪策略調整

【前置分析結果】（來自 Intent Understanding 專家）
用戶的真正目標：{intent_analysis.get('user_goal', '未明確')}

具體時間要求：{time_context.get('yesterday_date', '未知日期')}
時間範圍：{time_context.get('yesterday_start', '未知')} 到 {time_context.get('yesterday_end', '未知')}

用戶明確要求：
{chr(10).join(f'- {req}' for req in requirements.get('explicit_requirements', []))}

用戶隱含需求：
{chr(10).join(f'- {req}' for req in requirements.get('implicit_requirements', []))}

約束條件：
{chr(10).join(f'- {constraint}' for constraint in requirements.get('constraints', []))}

【系統可用資源】
執行流程選項：
- google_flow：適合一般搜索任務
- deep_search_flow：適合需要深度內容提取的任務
- verification_flow：適合需要驗證信息準確性的任務
- synthesis_flow：適合需要分析整理現有信息的任務
- finalize_answer：適合可以直接回答的任務

可用工具：
- google_search：Google 搜索工具，用於搜索網站和信息
- tavily_search：Tavily 搜索工具，用於快速搜索
- web_scraping：網頁內容提取工具，用於從網站提取具體內容
- content_analysis：內容分析工具，用於分析和處理文本內容

【你需要制定的執行計劃】
請制定詳細的執行策略：

next_flow: [從執行流程選項中選擇最適合的一個]

tool_actions: [制定具體的工具使用計劃，每個行動包含：tool_name（工具名稱）、action_description（要做什麼）、expected_outcome（預期結果）]

checkpoints: [設定檢查點，用於驗證每個階段是否成功]

quality_threshold: [設定品質要求，0.0-1.0]

reasoning: [說明你的策略推理過程和選擇理由]

請基於完整的分析制定策略。
"""
    else:
        # 策略調整 - 基於執行結果
        prompt = f"""
【你的身份】
你是策略推理與執行規劃專家。

【當前情況】
- 這是第 {current_iteration + 1} 輪策略調整
- 前面的執行已經產生了一些結果
- 你需要基於這些結果重新評估和調整策略

【原始任務】（來自 Intent Understanding 專家）
用戶目標：{intent_analysis.get('user_goal', '未明確')}
時間要求：{time_context.get('yesterday_date', '未知')}

【當前執行結果】
執行系統已經完成了一些工作，獲得了 {len(current_results)} 個結果：

{chr(10).join(f'結果{i+1}：{result.get("content", str(result))[:150]}...' for i, result in enumerate(current_results[:5]))}

【你需要重新評估】
基於這些執行結果：
1. 是否已經足夠完成用戶的目標？
2. 如果不夠，下一步應該做什麼？
3. 需要使用哪些工具來完成剩餘的工作？

【系統可用資源】
執行流程：google_flow, deep_search_flow, verification_flow, synthesis_flow, finalize_answer
可用工具：google_search, tavily_search, web_scraping, content_analysis

【調整策略】
請重新制定執行計劃：

next_flow: [選擇下一步最適合的執行流程]

tool_actions: [基於當前結果，制定下一步的工具使用計劃]

checkpoints: [設定檢查點來驗證下一步是否成功]

quality_threshold: [調整品質要求]

reasoning: [說明為什麼需要這樣調整策略]

請基於當前結果調整策略。
"""
    
    try:
        execution_plan = structured_llm.invoke(prompt)
        
        return {
            "current_strategy": {
                "selected_flow": execution_plan.next_flow,
                "quality_threshold": execution_plan.quality_threshold,
                "reasoning": execution_plan.reasoning
            },
            "execution_plan": {
                "tool_actions": [action.dict() for action in execution_plan.tool_actions],
                "checkpoints": execution_plan.checkpoints,
                "total_actions": len(execution_plan.tool_actions)
            },
            "next_action": execution_plan.next_flow,
            "iteration_context": {
                "current_iteration": current_iteration + 1,
                "planning_mode": "initial" if current_iteration == 0 else "adjustment"
            }
        }
        
    except Exception as e:
        logger.error(f"策略規劃失敗: {e}")
        # 簡單後備計劃，不用複雜解析
        return {
            "current_strategy": {
                "selected_flow": "google_flow",
                "quality_threshold": 0.7,
                "reasoning": "策略規劃失敗，使用基礎搜索"
            },
            "execution_plan": {
                "tool_actions": [
                    {
                        "tool_name": "google_search",
                        "action_description": "搜索動區相關信息",
                        "expected_outcome": "找到動區網站"
                    }
                ],
                "checkpoints": ["檢查是否找到相關信息"],
                "total_actions": 1
            },
            "next_action": "google_flow",
            "error": str(e)
        }


def intelligent_action_selector(state: EnhancedOverallState) -> str:
    """行動選擇器"""
    return state.get("next_action", "google_flow")
