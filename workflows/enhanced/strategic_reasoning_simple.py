"""
Simple Strategic Reasoning Node - 簡單有效的策略推理節點
直接讓 LLM 生成結構化的策略和計劃，不搞複雜解析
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


class Checkpoint(BaseModel):
    """檢查點"""
    checkpoint_id: str = Field(description="檢查點ID")
    name: str = Field(description="檢查點名稱")
    verification_criteria: str = Field(description="驗證標準")
    expected_minutes: int = Field(description="預期在幾分鐘後達到")


class Milestone(BaseModel):
    """里程碑"""
    milestone_id: str = Field(description="里程碑ID")
    name: str = Field(description="里程碑名稱")
    completion_criteria: str = Field(description="完成標準")
    estimated_minutes: int = Field(description="預計完成時間（分鐘）")


class StrategyPlan(BaseModel):
    """策略計劃"""
    strategy_type: str = Field(description="策略類型")
    execution_flow: str = Field(description="執行流程")
    tools_needed: List[str] = Field(description="需要的工具")
    quality_threshold: float = Field(description="品質閾值")
    
    execution_steps: List[ExecutionStep] = Field(description="詳細執行步驟")
    checkpoints: List[Checkpoint] = Field(description="關鍵檢查點")
    milestones: List[Milestone] = Field(description="執行里程碑")
    
    identified_risks: List[str] = Field(description="識別的風險")
    contingency_plans: List[str] = Field(description="應急計劃")
    
    strategy_confidence: float = Field(description="策略信心度")


def strategic_reasoning(state: EnhancedOverallState, config: RunnableConfig, *, store: BaseStore) -> dict:
    """
    🧠 策略推理與執行規劃專家
    
    職責：制定策略 + 詳細規劃 + 檢查點設定
    """
    
    # 獲取意圖理解結果
    intent_analysis = state.get("user_intent_analysis", {})
    structured_requirements = state.get("structured_requirements", {})
    
    # 初始化 LLM
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0.2,
        max_retries=2,
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    
    # 使用結構化輸出
    structured_llm = llm.with_structured_output(StrategyPlan)
    
    strategy_prompt = f"""
    你是策略推理與執行規劃專家。基於意圖理解專家的分析，制定完整的執行策略和詳細計劃。

    【意圖分析結果】
    用戶目標：{intent_analysis.get('user_goal', '未明確')}
    複雜度：{intent_analysis.get('complexity_assessment', '未評估')}
    明確需求：{structured_requirements.get('explicit_requirements', [])}
    隱含需求：{structured_requirements.get('implicit_requirements', [])}

    【可用資源】
    執行流程：google_flow, editorial_flow, finalize_answer
    可用工具：google_search, tavily_search, web_scraping, content_analysis

    請制定：
    1. 執行策略類型（information_gathering/editorial_workflow/research_intensive等）
    2. 選擇執行流程（google_flow/editorial_flow/finalize_answer）
    3. 配置需要的工具
    4. 設定品質閾值（0.0-1.0）
    5. 制定詳細執行步驟（至少4-6步）
    6. 設定關鍵檢查點（至少3-4個）
    7. 設定執行里程碑（至少2-3個）
    8. 識別風險和制定應急計劃
    9. 評估策略信心度

    注意：這是一個複雜任務，需要多個步驟才能完成，不是一步就能搞定的！
    """
    
    try:
        strategy_plan = structured_llm.invoke(strategy_prompt)
        
        return {
            "current_strategy": {
                "strategy_type": strategy_plan.strategy_type,
                "tool_configuration": strategy_plan.tools_needed,
                "execution_flow_path": strategy_plan.execution_flow,
                "quality_threshold": strategy_plan.quality_threshold,
                "strategy_confidence": strategy_plan.strategy_confidence
            },
            "execution_plan": {
                "detailed_steps": [step.dict() for step in strategy_plan.execution_steps],
                "total_steps": len(strategy_plan.execution_steps),
                "estimated_total_time": sum(step.estimated_minutes for step in strategy_plan.execution_steps)
            },
            "execution_checkpoints": [cp.dict() for cp in strategy_plan.checkpoints],
            "execution_milestones": [ms.dict() for ms in strategy_plan.milestones],
            "risk_management": {
                "identified_risks": strategy_plan.identified_risks,
                "contingency_plans": strategy_plan.contingency_plans
            },
            "next_action": strategy_plan.execution_flow,
            "handoff_context": {
                "from_node": "strategic_reasoning",
                "to_node": strategy_plan.execution_flow,
                "strategy_summary": f"採用 {strategy_plan.strategy_type} 策略，{len(strategy_plan.execution_steps)} 步驟執行",
                "execution_plan": [step.dict() for step in strategy_plan.execution_steps],
                "checkpoints": [cp.dict() for cp in strategy_plan.checkpoints],
                "quality_requirements": strategy_plan.quality_threshold,
                "tools_to_use": strategy_plan.tools_needed
            },
            "planning_metadata": {
                "planning_completeness": 1.0,
                "execution_readiness": 1.0,
                "strategy_confidence": strategy_plan.strategy_confidence
            }
        }
        
    except Exception as e:
        logger.error(f"策略規劃失敗: {e}")
        # 提供完整的後備計劃
        return {
            "current_strategy": {
                "strategy_type": "information_gathering",
                "tool_configuration": ["google_search", "tavily_search"],
                "execution_flow_path": "google_flow",
                "quality_threshold": 0.7,
                "strategy_confidence": 0.6
            },
            "execution_plan": {
                "detailed_steps": [
                    {"step_id": "step_1", "action": "搜索動區網站信息", "estimated_minutes": 3, "tools": ["google_search"]},
                    {"step_id": "step_2", "action": "訪問動區網站", "estimated_minutes": 2, "tools": ["web_scraping"]},
                    {"step_id": "step_3", "action": "分析網站結構", "estimated_minutes": 5, "tools": ["web_scraping"]},
                    {"step_id": "step_4", "action": "提取新聞列表", "estimated_minutes": 10, "tools": ["web_scraping"]},
                    {"step_id": "step_5", "action": "篩選昨天新聞", "estimated_minutes": 5, "tools": ["content_analysis"]},
                    {"step_id": "step_6", "action": "提取詳細信息", "estimated_minutes": 15, "tools": ["web_scraping", "content_analysis"]},
                    {"step_id": "step_7", "action": "整理格式化結果", "estimated_minutes": 5, "tools": ["content_analysis"]}
                ],
                "total_steps": 7,
                "estimated_total_time": 45
            },
            "execution_checkpoints": [
                {"checkpoint_id": "cp_1", "name": "網站訪問成功", "verification_criteria": "成功獲得網站回應", "expected_minutes": 5},
                {"checkpoint_id": "cp_2", "name": "新聞列表獲取", "verification_criteria": "至少獲得10篇新聞", "expected_minutes": 15},
                {"checkpoint_id": "cp_3", "name": "昨天新聞篩選", "verification_criteria": "篩選出昨天的新聞", "expected_minutes": 20},
                {"checkpoint_id": "cp_4", "name": "詳細信息提取", "verification_criteria": "所有字段提取完成", "expected_minutes": 35},
                {"checkpoint_id": "cp_5", "name": "結果格式化", "verification_criteria": "結果整理完成", "expected_minutes": 40}
            ],
            "execution_milestones": [
                {"milestone_id": "m_1", "name": "數據收集階段", "completion_criteria": "所有原始數據獲取完成", "estimated_minutes": 25},
                {"milestone_id": "m_2", "name": "數據處理階段", "completion_criteria": "數據清洗和格式化完成", "estimated_minutes": 40},
                {"milestone_id": "m_3", "name": "最終交付", "completion_criteria": "用戶可用的結果生成", "estimated_minutes": 45}
            ],
            "risk_management": {
                "identified_risks": ["網站反爬蟲", "數據不完整", "時間解析錯誤"],
                "contingency_plans": ["調整爬蟲策略", "使用備用工具", "手動時間驗證"]
            },
            "next_action": "google_flow",
            "handoff_context": {
                "from_node": "strategic_reasoning",
                "to_node": "google_flow",
                "strategy_summary": "多步驟信息收集策略",
                "execution_plan": "7步驟詳細計劃",
                "checkpoints": "5個關鍵檢查點",
                "quality_requirements": 0.7,
                "tools_to_use": ["google_search", "tavily_search"]
            },
            "planning_metadata": {
                "planning_completeness": 1.0,
                "execution_readiness": 1.0,
                "strategy_confidence": 0.6,
                "fallback_used": True
            }
        }


def intelligent_action_selector(state: EnhancedOverallState) -> str:
    """智能行動選擇器"""
    next_action = state.get("next_action", "google_flow")
    logger.info(f"🎯 選擇執行流程: {next_action}")
    return next_action
