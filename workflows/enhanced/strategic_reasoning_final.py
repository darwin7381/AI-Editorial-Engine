"""
Final Strategic Reasoning Node - 最終版策略推理節點
基於 ENHANCED_WORKFLOW_ARCHITECTURE.md 的正確設計
兼顧 Strategic Reasoning + Planning，支持多輪 ReAct 循環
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


class ExecutionStep(BaseModel):
    """執行步驟"""
    step_id: str = Field(description="步驟ID")
    action: str = Field(description="具體動作")
    estimated_minutes: int = Field(description="預估分鐘數")
    tools: List[str] = Field(description="使用的工具")
    success_criteria: str = Field(description="成功標準")


class Checkpoint(BaseModel):
    """檢查點"""
    checkpoint_id: str = Field(description="檢查點ID")
    name: str = Field(description="檢查點名稱")
    verification_method: str = Field(description="驗證方法")
    expected_minutes: int = Field(description="預期在幾分鐘後達到")


class Milestone(BaseModel):
    """里程碑"""
    milestone_id: str = Field(description="里程碑ID")
    name: str = Field(description="里程碑名稱")
    completion_criteria: str = Field(description="完成標準")
    estimated_minutes: int = Field(description="預計完成時間（分鐘）")


class TaskItem(BaseModel):
    """任務項目 - 存儲在狀態中供多輪循環使用"""
    task_id: str = Field(description="任務ID")
    description: str = Field(description="任務描述")
    status: str = Field(description="狀態：pending/in_progress/completed/failed")
    priority: int = Field(description="優先級 1-10")
    assigned_flow: str = Field(description="分配的執行流程")
    dependencies: List[str] = Field(default=[], description="依賴的任務ID")


class StrategyPlan(BaseModel):
    """策略計劃 - 完整的策略和規劃"""
    # 策略部分
    strategy_type: str = Field(description="策略類型")
    selected_flow: str = Field(description="選擇的執行流程")
    tools_needed: List[str] = Field(description="需要的工具")
    quality_threshold: float = Field(description="品質閾值")
    
    # 規劃部分
    execution_steps: List[ExecutionStep] = Field(description="詳細執行步驟")
    checkpoints: List[Checkpoint] = Field(description="關鍵檢查點")
    milestones: List[Milestone] = Field(description="執行里程碑")
    task_list: List[TaskItem] = Field(description="任務清單 - 供多輪循環使用")
    
    # 多輪循環支持
    current_iteration_focus: str = Field(description="當前輪次的重點")
    next_iteration_plan: str = Field(description="下一輪次的計劃")
    
    strategy_confidence: float = Field(description="策略信心度")


def strategic_reasoning(state: EnhancedOverallState, config: RunnableConfig, *, store: BaseStore) -> dict:
    """
    🧠 策略推理與執行規劃專家（支持多輪 ReAct 循環）
    
    【角色定位】
    - 身份：策略制定與執行規劃專家
    - 工作模式：支持多輪調用，每輪根據新情況調整策略
    - 核心職責：制定策略 + 詳細規劃 + 任務管理
    
    【工作流脈絡】（基於 ENHANCED_WORKFLOW_ARCHITECTURE.md）
    - 當前位置：Strategic Reasoning 節點
    - 前置節點：Intent Understanding（意圖理解完成）
    - 可選擇的執行流程：
      * google_flow - Google 搜索流程
      * deep_search_flow - 深度搜索流程  
      * verification_flow - 驗證流程
      * synthesis_flow - 綜合分析流程
      * finalize_answer - 直接完成
    - 後續節點：選定的執行流程 → Observing → 可能回到 Strategic Reasoning（多輪）
    
    【多輪 ReAct 支持】
    - 第1輪：制定初始策略和完整計劃
    - 後續輪：根據 Observing 結果調整策略，更新任務清單
    - 持續循環：直到所有任務完成或達到滿意度閾值
    """
    
    # 獲取輸入
    intent_analysis = state.get("user_intent_analysis", {})
    structured_requirements = state.get("structured_requirements", {})
    
    # 多輪循環狀態
    current_iteration = state.get("execution_count", 0)
    existing_task_list = state.get("task_list", [])
    completed_tasks = state.get("completed_tasks", [])
    execution_history = state.get("execution_history", [])
    
    # 根據 ENHANCED_WORKFLOW_ARCHITECTURE.md 定義的可用流程
    AVAILABLE_FLOWS = [
        "google_flow",      # Google 搜索流程
        "deep_search_flow", # 深度搜索流程
        "verification_flow", # 驗證流程  
        "synthesis_flow",   # 綜合分析流程
        "finalize_answer"   # 最終答案
    ]
    
    AVAILABLE_TOOLS = [
        "google_search",    # Google 搜索
        "tavily_search",    # Tavily 搜索
        "web_scraping",     # 網頁爬蟲
        "content_analysis", # 內容分析
        "source_verification", # 來源驗證
        "data_synthesis"    # 數據綜合
    ]
    
    # 初始化 LLM
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0.2,
        max_retries=2,
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    
    # 使用結構化輸出
    structured_llm = llm.with_structured_output(StrategyPlan)
    
    # 構建多輪循環感知的提示
    strategy_prompt = f"""
    你是 Enhanced ReAct Workflow 的「策略推理與執行規劃專家」。

    【重要】這是一個多輪 ReAct 循環系統：
    - 當前是第 {current_iteration + 1} 輪
    - 你制定的策略和任務清單會被存儲在狀態中
    - 執行節點完成後，Observing 會評估結果
    - 如果需要，會回到你這裡進行下一輪策略調整
    - 直到所有任務完成或達到用戶滿意度

    【當前狀況分析】
    用戶原始需求：{intent_analysis.get('user_goal', '未明確')}
    任務複雜度：{intent_analysis.get('complexity_assessment', '未評估')}
    
    已完成任務：{len(completed_tasks)} 個
    剩餘任務：{len([t for t in existing_task_list if t.get('status') != 'completed'])} 個
    執行歷史：{len(execution_history)} 次行動

    【系統可用資源】（基於 ENHANCED_WORKFLOW_ARCHITECTURE.md）
    可用執行流程：{AVAILABLE_FLOWS}
    可用工具：{AVAILABLE_TOOLS}

    【需求分析】
    明確需求：{structured_requirements.get('explicit_requirements', [])}
    隱含需求：{structured_requirements.get('implicit_requirements', [])}
    約束條件：{structured_requirements.get('constraints', [])}

    請制定完整的策略和執行計劃：

    strategy_type: [從這些選擇：information_gathering/deep_investigation/verification_focused/synthesis_required]
    selected_flow: [從 {AVAILABLE_FLOWS} 中選擇本輪要執行的流程]
    tools_needed: [從 {AVAILABLE_TOOLS} 中選擇需要的工具，至少2個]
    quality_threshold: [0.0-1.0 的品質閾值]

    execution_steps: [制定 4-8 個詳細執行步驟，每個包含：action, estimated_minutes, tools, success_criteria]

    checkpoints: [設定 3-5 個關鍵檢查點，每個包含：name, verification_method, expected_minutes]

    milestones: [設定 2-4 個里程碑，每個包含：name, completion_criteria, estimated_minutes]

    task_list: [創建/更新任務清單，每個任務包含：task_id, description, status, priority, assigned_flow, dependencies]

    current_iteration_focus: [本輪的重點是什麼？]
    next_iteration_plan: [如果需要下一輪，計劃是什麼？]

    strategy_confidence: [0.0-1.0 的信心度]

    注意：這是一個複雜任務，需要多個步驟和可能的多輪執行才能完成！
    """
    
    try:
        strategy_plan = structured_llm.invoke(strategy_prompt)
        
        # 將任務清單存儲到狀態中（關鍵！）
        updated_task_list = merge_task_lists(existing_task_list, strategy_plan.task_list)
        
        return {
            "current_strategy": {
                "strategy_type": strategy_plan.strategy_type,
                "selected_flow": strategy_plan.selected_flow,
                "tools_needed": strategy_plan.tools_needed,
                "quality_threshold": strategy_plan.quality_threshold,
                "strategy_confidence": strategy_plan.strategy_confidence
            },
            
            # 關鍵：規劃結果存儲在狀態中供多輪使用
            "execution_plan": {
                "detailed_steps": [step.dict() for step in strategy_plan.execution_steps],
                "total_steps": len(strategy_plan.execution_steps),
                "estimated_total_time": sum(step.estimated_minutes for step in strategy_plan.execution_steps)
            },
            
            "execution_checkpoints": [cp.dict() for cp in strategy_plan.checkpoints],
            "execution_milestones": [ms.dict() for ms in strategy_plan.milestones],
            
            # 關鍵：任務清單存儲在狀態中
            "task_list": [task.dict() for task in updated_task_list],
            
            # 多輪循環支持
            "iteration_context": {
                "current_iteration": current_iteration + 1,
                "current_focus": strategy_plan.current_iteration_focus,
                "next_iteration_plan": strategy_plan.next_iteration_plan,
                "total_iterations_planned": estimate_total_iterations(strategy_plan.task_list)
            },
            
            # 決定下一步
            "next_action": strategy_plan.selected_flow,
            
            # 工作交接
            "handoff_context": {
                "from_node": "strategic_reasoning",
                "to_node": strategy_plan.selected_flow,
                "iteration_number": current_iteration + 1,
                "strategy_summary": f"第{current_iteration + 1}輪：{strategy_plan.current_iteration_focus}",
                "execution_steps": [step.dict() for step in strategy_plan.execution_steps],
                "checkpoints": [cp.dict() for cp in strategy_plan.checkpoints],
                "tools_to_use": strategy_plan.tools_needed,
                "quality_requirements": strategy_plan.quality_threshold
            }
        }
        
    except Exception as e:
        logger.error(f"策略推理失敗: {e}")
        return generate_fallback_plan(intent_analysis, current_iteration, AVAILABLE_FLOWS)


def merge_task_lists(existing_tasks: List[dict], new_tasks: List[TaskItem]) -> List[TaskItem]:
    """合併現有任務和新任務清單"""
    
    # 轉換現有任務為 TaskItem 格式
    existing_task_items = []
    for task in existing_tasks:
        if isinstance(task, dict):
            existing_task_items.append(TaskItem(**task))
        else:
            existing_task_items.append(task)
    
    # 合併邏輯：更新現有任務狀態，添加新任務
    task_dict = {task.task_id: task for task in existing_task_items}
    
    for new_task in new_tasks:
        if new_task.task_id in task_dict:
            # 更新現有任務
            task_dict[new_task.task_id] = new_task
        else:
            # 添加新任務
            task_dict[new_task.task_id] = new_task
    
    return list(task_dict.values())


def estimate_total_iterations(task_list: List[TaskItem]) -> int:
    """估算需要的總迭代次數"""
    
    # 基於任務複雜度和依賴關係估算
    high_priority_tasks = len([t for t in task_list if t.priority >= 8])
    medium_priority_tasks = len([t for t in task_list if 5 <= t.priority < 8])
    
    # 估算邏輯
    if high_priority_tasks >= 3:
        return min(high_priority_tasks + 1, 6)  # 最多6輪
    elif medium_priority_tasks >= 2:
        return min(medium_priority_tasks + 1, 4)  # 最多4輪
    else:
        return 2  # 至少2輪


def generate_fallback_plan(intent_analysis: dict, current_iteration: int, available_flows: List[str]) -> dict:
    """生成後備計劃"""
    
    fallback_tasks = [
        TaskItem(
            task_id=f"fallback_task_{current_iteration + 1}",
            description="執行基礎搜索和分析",
            status="pending",
            priority=7,
            assigned_flow="google_flow",
            dependencies=[]
        )
    ]
    
    return {
        "current_strategy": {
            "strategy_type": "information_gathering",
            "selected_flow": "google_flow",
            "tools_needed": ["google_search"],
            "quality_threshold": 0.7,
            "strategy_confidence": 0.6
        },
        "execution_plan": {
            "detailed_steps": [
                {"step_id": "step_1", "action": "執行搜索", "estimated_minutes": 5, "tools": ["google_search"], "success_criteria": "獲得搜索結果"},
                {"step_id": "step_2", "action": "分析結果", "estimated_minutes": 3, "tools": ["content_analysis"], "success_criteria": "識別關鍵信息"}
            ],
            "total_steps": 2,
            "estimated_total_time": 8
        },
        "execution_checkpoints": [
            {"checkpoint_id": "cp_1", "name": "搜索完成", "verification_method": "檢查搜索結果數量", "expected_minutes": 5}
        ],
        "execution_milestones": [
            {"milestone_id": "m_1", "name": "基礎信息收集", "completion_criteria": "獲得基本回答", "estimated_minutes": 8}
        ],
        "task_list": [task.dict() for task in fallback_tasks],
        "iteration_context": {
            "current_iteration": current_iteration + 1,
            "current_focus": "基礎信息收集",
            "next_iteration_plan": "根據結果決定是否需要深度搜索",
            "total_iterations_planned": 2
        },
        "next_action": "google_flow",
        "handoff_context": {
            "from_node": "strategic_reasoning",
            "to_node": "google_flow",
            "iteration_number": current_iteration + 1,
            "strategy_summary": f"第{current_iteration + 1}輪：基礎信息收集",
            "execution_steps": [
                {"step_id": "step_1", "action": "執行搜索", "tools": ["google_search"]},
                {"step_id": "step_2", "action": "分析結果", "tools": ["content_analysis"]}
            ],
            "checkpoints": [{"checkpoint_id": "cp_1", "name": "搜索完成", "verification_method": "檢查搜索結果數量"}],
            "tools_to_use": ["google_search"],
            "quality_requirements": 0.7
        },
        "fallback_used": True
    }


def intelligent_action_selector(state: EnhancedOverallState) -> str:
    """
    🎯 智能行動選擇器：基於策略推理結果選擇執行流程
    """
    selected_flow = state.get("current_strategy", {}).get("selected_flow", "google_flow")
    
    # 驗證流程是否可用
    AVAILABLE_FLOWS = ["google_flow", "deep_search_flow", "verification_flow", "synthesis_flow", "finalize_answer"]
    
    if selected_flow in AVAILABLE_FLOWS:
        logger.info(f"🎯 第{state.get('execution_count', 0) + 1}輪：選擇執行流程 {selected_flow}")
        return selected_flow
    else:
        logger.warning(f"⚠️ 流程 {selected_flow} 不可用，使用默認 google_flow")
        return "google_flow"
