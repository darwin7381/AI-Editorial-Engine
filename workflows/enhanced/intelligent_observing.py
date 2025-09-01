"""
Intelligent Observing Node - 智能觀察節點
基於 ENHANCED_WORKFLOW_ARCHITECTURE.md 的設計實現
"""
from typing import Dict, Any
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
try:
    from langgraph.store.base import BaseStore
except ImportError:
    # 如果 BaseStore 不可用，創建一個簡單的替代
    class BaseStore:
        def search(self, namespace, query, limit=5):
            return []
        def put(self, namespace, key, value):
            pass
import os
import logging
import uuid
from datetime import datetime

from workflows.enhanced.enhanced_state import EnhancedOverallState

logger = logging.getLogger(__name__)


def intelligent_observing(state: EnhancedOverallState, config: RunnableConfig, *, store: BaseStore) -> dict:
    """
    👁️ Observing 節點：負責全面評估和狀態更新
    
    職責：
    1. 評估當前行動效果
    2. 更新任務狀態
    3. 計算用戶需求滿足度
    4. 提供綜合評分給 Continue 使用
    """
    
    # 1. 評估當前行動的效果
    action_effectiveness = evaluate_action_results(
        state.get("current_strategy", {}),
        state.get("web_research_result", [])
    )
    
    # 2. 更新任務完成狀態
    updated_tasks = update_task_completion_status(
        state.get("task_list", []),
        state.get("completed_tasks", []),
        action_effectiveness
    )
    
    # 3. 使用 LLM 動態評估用戶需求滿足度
    user_satisfaction = evaluate_user_satisfaction_with_llm(
        original_request=state.get("original_user_request", ""),
        current_results=state.get("web_research_result", []),
        completed_tasks=updated_tasks["completed"]
    )
    
    # 4. 評估資訊完整性
    information_completeness = assess_information_completeness(
        state.get("original_user_request", ""),
        state.get("web_research_result", []),
        state.get("information_gaps", [])
    )
    
    # 5. 計算執行效率
    execution_efficiency = calculate_execution_efficiency(
        state.get("execution_count", 0),
        len(updated_tasks["completed"]),
        datetime.now()
    )
    
    # 6. 計算多維度完成度指標
    completion_metrics = {
        "task_completion_rate": len(updated_tasks["completed"]) / max(len(state.get("task_list", [])), 1),
        "user_satisfaction": user_satisfaction,
        "information_completeness": information_completeness,
        "execution_efficiency": execution_efficiency
    }
    
    # 7. 綜合評分（提供給 Continue 條件邊函數使用）
    overall_readiness_score = calculate_overall_readiness(completion_metrics)
    
    # 8. 存儲學習經驗
    user_id = config.get("configurable", {}).get("user_id", "default_user")
    learning_namespace = ("learning", user_id)
    
    learning_record = {
        "strategy": state.get("current_strategy", {}),
        "effectiveness": action_effectiveness.get("score", 0.5),
        "context": str(state.get("messages", [])[-1].content if state.get("messages") else ""),
        "timestamp": datetime.now().isoformat()
    }
    
    try:
        if store and hasattr(store, 'put'):
            store.put(learning_namespace, str(uuid.uuid4()), learning_record)
        else:
            logger.info("Store 不可用，跳過學習記錄存儲")
    except Exception as e:
        logger.warning(f"學習記錄存儲失敗: {e}")
    
    return {
        "completion_metrics": completion_metrics,
        "overall_readiness_score": overall_readiness_score,  # 關鍵：給 Continue 使用
        "completed_tasks": updated_tasks["completed"],
        "task_list": updated_tasks["remaining"],
        "execution_count": state.get("execution_count", 0) + 1,
        "execution_history": state.get("execution_history", []) + [learning_record]
    }


def evaluate_user_satisfaction_with_llm(original_request: str, current_results: list, completed_tasks: list) -> float:
    """
    使用 LLM 動態評估用戶需求滿足度
    返回 0.0-1.0 的滿足度分數
    """
    
    # 初始化 LLM
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0.1,
        max_retries=2,
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    
    evaluation_prompt = f"""
    請評估當前結果是否滿足用戶的原始需求。

    原始用戶需求：{original_request}

    已完成的任務：{completed_tasks}

    當前收集的結果：{current_results}

    請分析：
    1. 用戶的核心需求是什麼？
    2. 當前結果在多大程度上滿足了這些需求？
    3. 還有哪些重要資訊缺失？

    請返回一個 0.0-1.0 的滿足度分數，其中：
    - 0.0-0.3: 幾乎沒有滿足需求
    - 0.4-0.6: 部分滿足需求
    - 0.7-0.8: 大部分滿足需求
    - 0.9-1.0: 完全滿足需求

    只返回數字分數，不需要解釋。
    """
    
    try:
        satisfaction_response = llm.invoke(evaluation_prompt)
        satisfaction_score = float(satisfaction_response.content.strip())
        return max(0.0, min(1.0, satisfaction_score))  # 確保在 0-1 範圍內
    except Exception as e:
        logger.warning(f"用戶滿意度評估失敗: {e}")
        return 0.5  # 評估失敗時返回中等分數


def evaluate_action_results(strategy: dict, results: list) -> dict:
    """評估行動結果效果"""
    
    if not results:
        return {"score": 0.1, "reason": "沒有獲得任何結果"}
    
    # 基於結果數量和品質評估
    quantity_score = min(len(results) / 3.0, 1.0)  # 3個結果為滿分
    quality_score = sum(len(r) for r in results) / max(len(results) * 200, 1)  # 平均200字為基準
    
    overall_score = (quantity_score * 0.4 + quality_score * 0.6)
    
    return {
        "score": min(overall_score, 1.0),
        "quantity_score": quantity_score,
        "quality_score": quality_score,
        "reason": f"獲得 {len(results)} 個結果，平均品質 {quality_score:.2f}"
    }


def update_task_completion_status(task_list: list, completed_tasks: list, effectiveness: dict) -> dict:
    """更新任務完成狀態"""
    
    # 如果行動有效果，標記一些任務為完成
    if effectiveness.get("score", 0) > 0.6:
        # 簡化邏輯：將前面的待處理任務標記為完成
        remaining_tasks = []
        newly_completed = []
        
        for task in task_list:
            if task.get("status") == "pending" and len(newly_completed) < 2:
                task_copy = task.copy()
                task_copy["status"] = "completed"
                task_copy["completed_at"] = datetime.now().isoformat()
                newly_completed.append(task_copy)
            else:
                remaining_tasks.append(task)
        
        all_completed = completed_tasks + newly_completed
    else:
        remaining_tasks = task_list
        all_completed = completed_tasks
    
    return {
        "completed": all_completed,
        "remaining": remaining_tasks
    }


def assess_information_completeness(original_request: str, results: list, gaps: list) -> float:
    """評估資訊完整性"""
    
    if not results:
        return 0.0
    
    # 基於結果數量和缺口數量計算
    result_score = min(len(results) / 3.0, 1.0)
    gap_penalty = len(gaps) * 0.1
    
    return max(0.0, result_score - gap_penalty)


def calculate_execution_efficiency(execution_count: int, completed_tasks: int, current_time: datetime) -> float:
    """計算執行效率"""
    
    if execution_count == 0:
        return 1.0
    
    # 簡化的效率計算
    task_per_execution = completed_tasks / max(execution_count, 1)
    efficiency = min(task_per_execution / 2.0, 1.0)  # 每次執行完成2個任務為滿分
    
    return efficiency


def calculate_overall_readiness(completion_metrics: dict) -> float:
    """
    計算綜合準備度分數
    這是決定是否繼續的關鍵指標
    """
    
    weights = {
        "task_completion_rate": 0.3,
        "user_satisfaction": 0.4,
        "information_completeness": 0.2,
        "execution_efficiency": 0.1
    }
    
    weighted_score = sum(
        completion_metrics.get(metric, 0.5) * weight
        for metric, weight in weights.items()
    )
    
    return weighted_score


def should_continue_enhanced(state: EnhancedOverallState, config: RunnableConfig) -> str:
    """
    🔄 條件邊函數：簡化的路由決策，符合正規 LangGraph ReAct 模式
    
    職責：
    - 只負責簡單的路由決策
    - 基於 Observing 節點提供的綜合評分
    - 不做複雜的評估（複雜評估由 Observing 負責）
    """
    
    # 1. 基本停止條件：防止無限循環
    max_iterations = config.get("configurable", {}).get("max_iterations", 10)
    current_iteration = state.get("execution_count", 0)
    
    if current_iteration >= max_iterations:
        logger.info(f"🔄 達到最大迭代次數 {max_iterations}，結束循環")
        return "finalize_answer"
    
    # 2. 主要決策：基於 Observing 節點的綜合評分
    readiness_score = state.get("overall_readiness_score", 0.0)
    
    if readiness_score >= 0.8:  # 80% 準備好就可以結束
        logger.info(f"🔄 準備度達到 {readiness_score:.2f}，結束循環")
        return "finalize_answer"
    else:
        logger.info(f"🔄 準備度 {readiness_score:.2f}，繼續推理")
        return "strategic_reasoning"  # 回到推理節點繼續
