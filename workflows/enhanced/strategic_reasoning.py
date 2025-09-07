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
from datetime import datetime

from workflows.enhanced.enhanced_state import EnhancedOverallState

logger = logging.getLogger(__name__)


class ToolAction(BaseModel):
    """工具使用行動"""
    tool_name: str = Field(description="要使用的工具名稱")
    action_description: str = Field(description="用這個工具要做什麼事")
    expected_outcome: str = Field(description="預期達成的結果")


class TaskItem(BaseModel):
    """任務項目"""
    id: str = Field(description="任務ID")
    description: str = Field(description="任務描述")
    status: str = Field(description="任務狀態：pending, in_progress, completed")
    priority: float = Field(description="優先級 0.0-1.0")

class ExecutionPlan(BaseModel):
    """執行計劃"""
    next_flow: str = Field(description="下一個要執行的流程")
    tool_actions: List[ToolAction] = Field(description="具體的工具使用計劃")
    task_breakdown: List[TaskItem] = Field(description="任務分解列表")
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
- 你在一個 Enhanced ReAct Workflow 系統中工作
- 這是一個 AI 工作流，支持多輪循環執行，直到完全滿足用戶需求
- 你是第二個節點：Strategic Reasoning（策略推理）
- 你的工作是基於前面的意圖分析，制定詳細的執行策略和計劃

【你的具體角色】
- 你是策略制定專家，專門基於需求分析制定可執行的計劃
- 你不負責執行具體操作，那是後續執行節點的工作
- 你不需要重新分析用戶需求，前面的 Intent Understanding 專家已經完成了
- 你的策略計劃會成為後續執行的重要指導

【後續工作流程】
你制定策略後，工作流會這樣進行：
1. 下一個節點：Acting 專家會根據你選擇的流程進行路由
2. 然後：執行系統（如 Google Flow）會調用各種工具執行具體操作
3. 接著：Observing 專家會評估執行結果和品質
4. 最後：根據評估決定是否需要回到你這裡進行下一輪策略調整
5. 循環：直到完全滿足用戶需求或達到品質標準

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

複雜度評估：{intent_analysis.get('complexity_assessment', '未評估')}

Intent Understanding 專家的策略建議：
{chr(10).join(f'- {suggestion}' for suggestion in intent_analysis.get('strategy_suggestions', []))}

【系統可用資源】
執行流程選項（你必須從中選擇一個）：
- google_flow：搜索和研究流程，包含網路搜索、內容分析、多輪反思循環，適合需要外部信息收集的任務
- synthesis_flow：綜合分析流程，適合需要分析整理現有信息的任務

**重要：next_flow 必須是 "google_flow" 或 "synthesis_flow" 其中之一**

【你的具體任務】
基於 Intent Understanding 專家的深度分析，制定詳細的執行策略。

【重要認知】
你在Enhanced ReAct Workflow中，這是一個迭代式的問題解決框架：
- 你可以進行多輪策略調整和執行
- 有些複雜任務需要假設、驗證、然後持續推進
- 如果第一輪執行不完整，Observing專家會評估並要求調整
- 這是正常的ReAct循環：推理→行動→觀察→再推理
- 不是所有任務都能一次性完美解決
- 當前日期：{datetime.now().strftime("%Y年%m月%d日")}（用於時間相關任務的參考）

【搜索策略智能調整】
當你選擇 google_flow 時，要考慮搜索策略的層次：
- 第一輪：通常先用綜合性查詢測試目標
- 如果綜合查詢效果不佳，下一輪應該考慮拆解式策略
- Google Flow 會自動根據 reflection 結果進行查詢拆解
- 你的任務是制定搜索的總體策略和方向，具體的查詢拆解由 Google Flow 處理

【策略制定原則】
1. 分析任務的複雜度和信息需求
2. 選擇最適合的執行流程
3. 制定可執行的計劃步驟
4. 設定合理的品質標準和檢查點
5. 為可能的多輪調整做好準備

【執行計劃格式要求】
next_flow: "google_flow" 或 "synthesis_flow"

tool_actions: [具體的執行步驟計劃]

task_breakdown: [將任務分解為可追蹤的子任務，每個包含id, description, status, priority]

checkpoints: [關鍵驗證點]

quality_threshold: 0.8-0.95之間的數值

reasoning: [策略選擇理由和執行重點]

請制定通用的執行策略，並將任務分解為可追蹤的子任務。
"""
    else:
        # 策略調整 - 基於執行結果
        prompt = f"""
【你的身份與當前狀況】
你是策略推理專家，現在需要基於執行結果調整策略。

【執行情況分析】
- 這是第 {current_iteration + 1} 輪策略調整
- 原始目標：{intent_analysis.get('user_goal', '未明確')}
- 時間要求：{time_context.get('yesterday_date', '未知')}

【當前執行結果評估】
執行系統已獲得 {len(current_results)} 個結果：
{chr(10).join(f'結果{i+1}：{result.get("content", str(result))[:150] if isinstance(result, dict) else str(result)[:150]}...' for i, result in enumerate(current_results[:5]))}

【關鍵評估問題】
你需要分析：
1. 當前結果是否滿足了用戶的核心需求？
   - 是否找到了目標媒體網站？
   - 是否找到了完整的文章列表？
   - 是否提取了所需的詳細信息？
   - 是否確保了時間篩選的準確性？

2. 如果不滿足，具體缺少什麼？
   - 信息不完整？需要更深入的搜索？
   - 需要不同的搜索策略？
   - 需要更精確的內容提取？

3. 下一步應該採取什麼行動？
   - 需要使用哪些具體工具？
   - 需要什麼樣的搜索關鍵詞？
   - 需要什麼樣的內容處理？

【可用執行資源】
執行流程選項（你必須從中選擇一個）：
- google_flow：搜索和研究流程，包含網路搜索、內容分析、多輪反思循環，適合需要外部信息收集的任務
- synthesis_flow：綜合分析流程，適合需要分析整理現有信息的任務

**重要：next_flow 必須是 "google_flow" 或 "synthesis_flow" 其中之一**

【策略調整任務】
基於執行結果，制定針對性的改進計劃。

【ReAct循環認知】
你在Enhanced ReAct Workflow中，這是正常的迭代式問題解決過程：
- 推理→行動→觀察→再推理的循環
- 複雜任務通常需要多輪假設、驗證、調整
- 第一輪可能只是探索性的，後續輪次會更精確
- 這是ReAct框架的核心特性，不是失敗
- 當前日期：{datetime.now().strftime("%Y年%m月%d日")}（用於時間判斷參考）

【調整策略要求】
分析當前執行結果，制定改進策略：

next_flow: [選擇最適合的執行流程]

tool_actions: [針對發現問題的改進行動]

checkpoints: [驗證改進效果的標準]

quality_threshold: [調整後的品質要求]

reasoning: [問題分析和調整策略的理由]

請制定通用的改進策略。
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
            "task_list": [task.dict() for task in execution_plan.task_breakdown],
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


def intelligent_action_selector(state: EnhancedOverallState, config: RunnableConfig, *, store) -> dict:
    """
    🎯 Acting 節點：路由到適當的執行流程
    
    Strategic Reasoning已經制定了詳細的執行計劃，
    現在路由到Google Flow讓它使用真正的Google Search API和Grounding技術執行
    """
    
    # 獲取Strategic Reasoning的決策
    next_action = state.get("next_action", "google_flow")
    execution_plan = state.get("execution_plan", {})
    tool_actions = execution_plan.get("tool_actions", [])
    
    logger.info(f"🎯 Acting 節點路由到: {next_action}")
    logger.info(f"  - Strategic Reasoning制定了 {len(tool_actions)} 個執行步驟")
    logger.info(f"  - 將由 {next_action} 使用真正的Google Search API執行")
    
    # 將執行計劃傳遞給執行流程，讓Google Flow知道要執行什麼
    return {
        "next_action": next_action,
        "strategic_plan": execution_plan,  # 傳遞執行計劃給執行流程
    }
