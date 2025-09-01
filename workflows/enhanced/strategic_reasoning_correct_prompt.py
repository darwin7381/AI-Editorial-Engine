"""
Correct Strategic Reasoning Node - 正確的策略推理節點
基於正確的 Context Engineering 和 Agent 視角設計
"""
from typing import Dict, Any, List
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
try:
    from langgraph.store.base import BaseStore
except ImportError:
    class BaseStore:
        def search(self, namespace, query, limit=5):
            return []
        def put(self, namespace, key, value):
            pass
import os
import logging

from workflows.enhanced.enhanced_state import EnhancedOverallState

logger = logging.getLogger(__name__)


class StrategyDecision(BaseModel):
    """策略決策結構"""
    selected_action: str = Field(description="選擇的下一步行動")
    reasoning: str = Field(description="選擇理由")
    tools_needed: List[str] = Field(description="需要的工具")
    quality_target: float = Field(description="品質目標")
    execution_steps: List[str] = Field(description="執行步驟清單")
    checkpoints: List[str] = Field(description="檢查點清單")
    estimated_time: int = Field(description="預估完成時間（分鐘）")
    confidence: float = Field(description="策略信心度")


def strategic_reasoning(state: EnhancedOverallState, config: RunnableConfig, *, store: BaseStore) -> dict:
    """
    🧠 策略推理專家：制定執行策略和計劃
    """
    
    # 從狀態中獲取必要信息
    intent_analysis = state.get("user_intent_analysis", {})
    requirements = state.get("structured_requirements", {})
    current_results = state.get("web_research_result", [])
    current_iteration = state.get("execution_count", 0)
    existing_tasks = state.get("task_list", [])
    completed_tasks = state.get("completed_tasks", [])
    
    # 檢查是否是初始規劃還是中途調整
    is_initial_planning = current_iteration == 0
    has_previous_results = len(current_results) > 0
    
    # 初始化 LLM
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0.2,
        max_retries=2,
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    
    # 使用結構化輸出
    structured_llm = llm.with_structured_output(StrategyDecision)
    
    if is_initial_planning:
        # 初始策略制定
        prompt = build_initial_planning_prompt(intent_analysis, requirements)
    else:
        # 中途策略調整
        prompt = build_adjustment_planning_prompt(
            intent_analysis, 
            requirements, 
            current_results, 
            existing_tasks, 
            completed_tasks,
            current_iteration
        )
    
    try:
        strategy_decision = structured_llm.invoke(prompt)
        
        # 更新任務清單
        updated_tasks = update_task_list(
            existing_tasks, 
            completed_tasks, 
            strategy_decision.execution_steps,
            strategy_decision.selected_action
        )
        
        return {
            "current_strategy": {
                "strategy_type": extract_strategy_type(strategy_decision.selected_action),
                "selected_action": strategy_decision.selected_action,
                "tools_needed": strategy_decision.tools_needed,
                "quality_threshold": strategy_decision.quality_target,
                "reasoning": strategy_decision.reasoning,
                "confidence": strategy_decision.confidence
            },
            "execution_plan": {
                "steps": strategy_decision.execution_steps,
                "checkpoints": strategy_decision.checkpoints,
                "estimated_time": strategy_decision.estimated_time
            },
            "task_list": updated_tasks,
            "next_action": strategy_decision.selected_action,
            "iteration_context": {
                "current_iteration": current_iteration + 1,
                "is_initial_planning": is_initial_planning,
                "has_previous_results": has_previous_results
            }
        }
        
    except Exception as e:
        logger.error(f"策略推理失敗: {e}")
        return generate_simple_fallback(current_iteration)


def build_initial_planning_prompt(intent_analysis: dict, requirements: dict) -> str:
    """構建初始規劃提示（Agent 第一人稱視角）"""
    
    user_goal = intent_analysis.get('user_goal', '未明確')
    complexity = intent_analysis.get('complexity_assessment', '未評估')
    explicit_reqs = requirements.get('explicit_requirements', [])
    implicit_reqs = requirements.get('implicit_requirements', [])
    
    return f"""
你是一個策略規劃專家。你的任務是分析用戶需求並制定執行策略。

【當前情況】
用戶想要達成的目標：{user_goal}

任務複雜度分析：{complexity}

用戶明確提到的需求：
{chr(10).join(f'- {req}' for req in explicit_reqs)}

用戶隱含的需求：
{chr(10).join(f'- {req}' for req in implicit_reqs)}

【你的可選行動】
你可以選擇以下行動之一：
- google_flow：使用 Google 搜索獲取信息
- deep_search_flow：進行深度搜索和分析
- verification_flow：驗證信息的準確性
- synthesis_flow：綜合分析現有信息
- finalize_answer：直接提供答案

【你需要決定】
1. 選擇最適合的下一步行動
2. 說明選擇的理由
3. 列出需要的工具
4. 設定品質目標（0.0-1.0）
5. 制定執行步驟清單
6. 設定檢查點清單
7. 估算完成時間
8. 評估你的信心度

請基於分析制定策略。
"""


def build_adjustment_planning_prompt(
    intent_analysis: dict, 
    requirements: dict, 
    current_results: list, 
    existing_tasks: list, 
    completed_tasks: list,
    current_iteration: int
) -> str:
    """構建策略調整提示（基於執行結果）"""
    
    user_goal = intent_analysis.get('user_goal', '未明確')
    results_summary = f"已獲得 {len(current_results)} 個搜索結果"
    completed_summary = f"已完成 {len(completed_tasks)} 個任務"
    remaining_tasks = [t for t in existing_tasks if t.get('status') != 'completed']
    
    return f"""
你是一個策略規劃專家。這是第 {current_iteration + 1} 輪策略調整。

【原始目標】
用戶想要達成：{user_goal}

【當前執行狀況】
{results_summary}
{completed_summary}
剩餘待完成任務：{len(remaining_tasks)} 個

【當前執行結果分析】
從之前的行動中，你獲得了一些結果。現在需要分析這些結果是否足夠，還是需要進一步行動。

目前的搜索結果包含：
{chr(10).join(f'- 結果 {i+1}: {str(result)[:100]}...' for i, result in enumerate(current_results[:3]))}

【你的可選行動】
- google_flow：繼續使用 Google 搜索
- deep_search_flow：進行更深度的搜索
- verification_flow：驗證現有信息
- synthesis_flow：綜合分析現有信息
- finalize_answer：認為信息足夠，提供最終答案

【你需要重新評估並決定】
1. 基於當前結果，選擇下一步最佳行動
2. 說明為什麼需要這個行動
3. 更新需要的工具
4. 調整品質目標
5. 更新執行步驟
6. 設定新的檢查點
7. 重新估算時間
8. 評估調整後的信心度

請基於當前狀況調整策略。
"""


def extract_strategy_type(selected_action: str) -> str:
    """從選擇的行動提取策略類型"""
    strategy_mapping = {
        "google_flow": "information_gathering",
        "deep_search_flow": "deep_investigation", 
        "verification_flow": "verification_focused",
        "synthesis_flow": "synthesis_required",
        "finalize_answer": "completion_ready"
    }
    return strategy_mapping.get(selected_action, "general")


def update_task_list(existing_tasks: list, completed_tasks: list, new_steps: list, selected_action: str) -> list:
    """更新任務清單"""
    
    # 標記已完成的任務
    updated_tasks = []
    for task in existing_tasks:
        if task.get('task_id') in [ct.get('task_id', '') for ct in completed_tasks]:
            task['status'] = 'completed'
        updated_tasks.append(task)
    
    # 基於新步驟創建新任務
    for i, step in enumerate(new_steps):
        task = {
            "task_id": f"task_{len(updated_tasks) + i + 1}",
            "description": step,
            "status": "pending",
            "priority": 7,
            "assigned_flow": selected_action
        }
        updated_tasks.append(task)
    
    return updated_tasks


def generate_simple_fallback(current_iteration: int) -> dict:
    """生成簡單後備策略"""
    return {
        "current_strategy": {
            "strategy_type": "information_gathering",
            "selected_action": "google_flow",
            "tools_needed": ["google_search"],
            "quality_threshold": 0.7,
            "reasoning": "使用基礎搜索策略",
            "confidence": 0.6
        },
        "execution_plan": {
            "steps": ["執行基礎搜索", "分析搜索結果"],
            "checkpoints": ["搜索完成", "結果分析完成"],
            "estimated_time": 10
        },
        "task_list": [
            {
                "task_id": f"fallback_task_{current_iteration + 1}",
                "description": "執行基礎搜索",
                "status": "pending",
                "priority": 5,
                "assigned_flow": "google_flow"
            }
        ],
        "next_action": "google_flow",
        "iteration_context": {
            "current_iteration": current_iteration + 1,
            "is_initial_planning": current_iteration == 0,
            "has_previous_results": False
        }
    }


def intelligent_action_selector(state: EnhancedOverallState) -> str:
    """智能行動選擇器"""
    selected_action = state.get("current_strategy", {}).get("selected_action", "google_flow")
    
    # 驗證行動是否有效
    valid_actions = ["google_flow", "deep_search_flow", "verification_flow", "synthesis_flow", "finalize_answer"]
    
    if selected_action in valid_actions:
        return selected_action
    else:
        logger.warning(f"無效行動 {selected_action}，使用 google_flow")
        return "google_flow"
