"""
Enhanced Strategic Reasoning Node - 基於 Context Engineering 的策略推理節點
實現角色上下文、記憶管理、動態策略生成和智能工作交接
"""
from typing import Dict, Any, List, Optional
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
import json
import uuid
from datetime import datetime

from workflows.enhanced.enhanced_state import EnhancedOverallState

logger = logging.getLogger(__name__)


class StrategyDecision(BaseModel):
    """策略決策結構"""
    strategy_type: str = Field(description="策略類型")
    execution_approach: str = Field(description="執行方法")
    tool_selection: List[str] = Field(description="選擇的工具列表")
    priority_sequence: List[str] = Field(description="優先執行順序")
    quality_threshold: float = Field(description="品質閾值")
    risk_assessment: List[str] = Field(description="風險評估")
    success_criteria: List[str] = Field(description="成功標準")
    contingency_plans: List[str] = Field(description="應急計劃")


class WorkflowHandoff(BaseModel):
    """工作交接結構"""
    from_node: str = Field(description="來源節點")
    to_node: str = Field(description="目標節點")
    handoff_summary: str = Field(description="交接摘要")
    key_insights: List[str] = Field(description="關鍵洞察")
    execution_instructions: List[str] = Field(description="執行指令")
    context_priorities: List[str] = Field(description="上下文優先級")
    expected_outcomes: List[str] = Field(description="預期結果")


class ContextMemoryManager:
    """上下文記憶管理器"""
    
    def __init__(self, store: BaseStore, user_id: str):
        self.store = store
        self.user_id = user_id
        self.namespace = ("strategic_reasoning", user_id)
    
    def remember_successful_strategy(self, intent_pattern: str, strategy: dict, outcome: dict):
        """記住成功的策略模式"""
        memory_entry = {
            "id": str(uuid.uuid4()),
            "timestamp": datetime.now().isoformat(),
            "intent_pattern": intent_pattern,
            "successful_strategy": strategy,
            "outcome_metrics": outcome,
            "context_factors": self._extract_context_factors(strategy)
        }
        
        try:
            self.store.put(self.namespace, memory_entry["id"], memory_entry)
            logger.info(f"記錄成功策略: {intent_pattern}")
        except Exception as e:
            logger.warning(f"策略記憶儲存失敗: {e}")
    
    def retrieve_similar_strategies(self, current_intent: dict, limit: int = 5) -> List[dict]:
        """檢索相似的策略經驗"""
        search_query = self._build_search_query(current_intent)
        
        try:
            memories = list(self.store.search(self.namespace, query=search_query, limit=limit))
            return [memory.value for memory in memories if hasattr(memory, 'value')]
        except Exception as e:
            logger.warning(f"策略記憶檢索失敗: {e}")
            return []
    
    def _extract_context_factors(self, strategy: dict) -> dict:
        """提取上下文因素"""
        return {
            "complexity": strategy.get("complexity_level", "medium"),
            "domain": strategy.get("domain", "general"),
            "tools_used": strategy.get("tools", []),
            "success_rate": strategy.get("success_rate", 0.5)
        }
    
    def _build_search_query(self, intent: dict) -> str:
        """構建搜索查詢"""
        components = [
            intent.get("user_goal", ""),
            " ".join(intent.get("intent_categories", [])),
            intent.get("domain_context", ""),
            intent.get("complexity_assessment", "")
        ]
        return " ".join(filter(None, components))


def strategic_reasoning(state: EnhancedOverallState, config: RunnableConfig, *, store: BaseStore) -> dict:
    """
    🧠 增強型策略推理節點：基於 Context Engineering 的智能策略制定
    
    角色定位：策略制定專家，負責將意圖分析轉化為具體的執行策略
    工作流位置：接收意圖理解專家的分析，為執行節點提供策略指導
    """
    
    # 1. 建立角色上下文
    role_context = build_role_context()
    
    # 2. 獲取和處理輸入上下文
    intent_analysis = state.get("user_intent_analysis", {})
    structured_requirements = state.get("structured_requirements", {})
    task_breakdown = state.get("preliminary_task_breakdown", {})
    enriched_context = state.get("enriched_user_context", {})
    
    # 3. 初始化記憶管理器
    user_id = config.get("configurable", {}).get("user_id", "default_user")
    memory_manager = ContextMemoryManager(store, user_id)
    
    # 4. 檢索相似策略經驗
    similar_strategies = memory_manager.retrieve_similar_strategies(intent_analysis)
    
    # 5. 分析當前執行狀況
    current_state_analysis = analyze_current_execution_state(state)
    
    # 6. 生成動態策略
    strategy_decision = generate_dynamic_strategy(
        intent_analysis,
        structured_requirements,
        task_breakdown,
        enriched_context,
        similar_strategies,
        current_state_analysis,
        role_context
    )
    
    # 7. 準備工作交接
    handoff_context = prepare_workflow_handoff(
        strategy_decision,
        intent_analysis,
        current_state_analysis
    )
    
    # 8. 記錄策略決策（為未來學習）
    record_strategy_decision(memory_manager, intent_analysis, strategy_decision)
    
    return {
        "current_strategy": strategy_decision.dict() if hasattr(strategy_decision, 'dict') else strategy_decision,
        "handoff_context": handoff_context.dict() if hasattr(handoff_context, 'dict') else handoff_context,
        "information_gaps": identify_execution_gaps(current_state_analysis, strategy_decision),
        "next_action": determine_optimal_next_action(strategy_decision, current_state_analysis),
        "reasoning_context": {
            "role_context": role_context,
            "similar_strategies_count": len(similar_strategies),
            "strategy_confidence": calculate_strategy_confidence(strategy_decision, similar_strategies),
            "execution_readiness": assess_execution_readiness(current_state_analysis, strategy_decision)
        }
    }


def build_role_context() -> dict:
    """建立角色上下文"""
    return {
        "identity": "策略制定專家 (Strategic Planning Expert)",
        "current_task": "基於意圖理解結果制定最優執行策略",
        "workflow_position": "第二個節點：意圖理解 → [策略推理] → 執行節點",
        "responsibilities": [
            "分析意圖理解結果並制定執行策略",
            "選擇最適合的工具和執行方法",
            "評估風險並制定應急計劃",
            "為執行節點提供清晰的指導"
        ],
        "handoff_targets": [
            "google_flow (Google搜索執行)",
            "editorial_flow (編輯工作流程)",
            "finalize_answer (直接完成回答)"
        ],
        "success_criteria": [
            "制定明確可執行的策略",
            "選擇最適合的工具組合",
            "提供清晰的執行指導",
            "預測和規避潛在風險"
        ]
    }


def analyze_current_execution_state(state: EnhancedOverallState) -> dict:
    """分析當前執行狀態"""
    return {
        "available_information": {
            "search_results": len(state.get("web_research_result", [])),
            "sources_count": len(state.get("sources_gathered", [])),
            "completed_tasks": len(state.get("completed_tasks", [])),
            "total_tasks": len(state.get("task_list", []))
        },
        "execution_history": {
            "loop_count": state.get("research_loop_count", 0),
            "max_loops": state.get("max_research_loops", 2),
            "execution_count": state.get("execution_count", 0)
        },
        "quality_metrics": {
            "readiness_score": state.get("overall_readiness_score", 0.0),
            "satisfaction_likelihood": state.get("user_satisfaction_likelihood", 0.0)
        },
        "resource_status": {
            "context_length": estimate_context_length(state),
            "processing_time": estimate_processing_time(state)
        }
    }


def generate_dynamic_strategy(
    intent_analysis: dict,
    structured_requirements: dict,
    task_breakdown: dict,
    enriched_context: dict,
    similar_strategies: List[dict],
    current_state: dict,
    role_context: dict
) -> dict:
    """基於 LLM 生成動態策略"""
    
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0.2,
        max_retries=2,
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    
    strategy_prompt = f"""
    {role_context['identity']}，你正在處理 Enhanced ReAct Workflow 的策略制定階段。

    【你的角色與責任】
    - 身份：{role_context['identity']}
    - 當前任務：{role_context['current_task']}
    - 工作流位置：{role_context['workflow_position']}
    - 接手者：{', '.join(role_context['handoff_targets'])}

    【輸入分析結果】
    用戶最終目標：{intent_analysis.get('user_goal', '未明確')}
    意圖類別：{intent_analysis.get('intent_categories', [])}
    複雜度評估：{intent_analysis.get('complexity_assessment', '未評估')}
    
    明確需求：{structured_requirements.get('explicit_requirements', [])}
    隱含需求：{structured_requirements.get('implicit_requirements', [])}
    
    任務分解：{len(task_breakdown.get('task_hierarchy', []))} 個任務
    關鍵路徑：{task_breakdown.get('critical_path', [])}
    
    領域上下文：{enriched_context.get('domain_context', '未識別')}
    推薦方法：{enriched_context.get('recommended_approach', '未定義')}
    潛在挑戰：{enriched_context.get('potential_challenges', [])}
    風險因素：{enriched_context.get('risk_factors', [])}

    【當前執行狀態】
    已有信息：{current_state['available_information']}
    執行歷史：{current_state['execution_history']}
    品質指標：{current_state['quality_metrics']}

    【歷史成功策略】
    找到 {len(similar_strategies)} 個相似的成功策略案例。

    【請制定最優策略】
    基於以上分析，請制定具體的執行策略，包括：

    **策略類型**：[根據任務特性選擇：research_intensive/editorial_workflow/information_gathering/general_inquiry]

    **執行方法**：[選擇最適合的方法：sequential/parallel/iterative/adaptive]

    **工具選擇**：[選擇最適合的工具組合，可選：google_search/web_scraping/content_analysis/editorial_tools]

    **優先執行順序**：
    1. [第一優先行動]
    2. [第二優先行動]
    3. [第三優先行動]

    **品質閾值**：[0.0-1.0，根據任務重要性設定]

    **風險評估**：
    - [主要風險1]
    - [主要風險2]

    **成功標準**：
    - [成功標準1]
    - [成功標準2]

    **應急計劃**：
    - [應急方案1]
    - [應急方案2]

    請提供詳細且實用的策略，確保執行節點能夠清楚地理解和執行。
    """
    
    try:
        strategy_response = llm.invoke(strategy_prompt)
        strategy_text = strategy_response.content
        
        # 解析 LLM 回應
        parsed_strategy = parse_strategy_response(strategy_text)
        
        return parsed_strategy
        
    except Exception as e:
        logger.error(f"策略生成失敗: {e}")
        return generate_fallback_strategy(intent_analysis, current_state)


def parse_strategy_response(strategy_text: str) -> dict:
    """解析策略回應"""
    import re
    
    strategy = {
        "strategy_type": "general_inquiry",
        "execution_approach": "sequential",
        "tool_selection": ["google_search"],
        "priority_sequence": ["基礎搜索", "整理回答"],
        "quality_threshold": 0.7,
        "risk_assessment": ["執行失敗風險"],
        "success_criteria": ["提供有用回答"],
        "contingency_plans": ["重新嘗試搜索"]
    }
    
    # 提取策略類型
    strategy_type_match = re.search(r'\*\*策略類型\*\*[：:]\s*\[?([^\]]+)\]?', strategy_text)
    if strategy_type_match:
        strategy["strategy_type"] = strategy_type_match.group(1).strip()
    
    # 提取執行方法
    execution_match = re.search(r'\*\*執行方法\*\*[：:]\s*\[?([^\]]+)\]?', strategy_text)
    if execution_match:
        strategy["execution_approach"] = execution_match.group(1).strip()
    
    # 提取工具選擇
    tools_match = re.search(r'\*\*工具選擇\*\*[：:]\s*\[([^\]]+)\]', strategy_text)
    if tools_match:
        tools_text = tools_match.group(1)
        strategy["tool_selection"] = [tool.strip() for tool in tools_text.split('/')]
    
    # 提取優先順序
    priority_match = re.search(r'\*\*優先執行順序\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', strategy_text, re.DOTALL)
    if priority_match:
        priority_lines = re.findall(r'\d+\.\s*(.+)', priority_match.group(1))
        strategy["priority_sequence"] = [line.strip() for line in priority_lines]
    
    # 提取品質閾值
    quality_match = re.search(r'\*\*品質閾值\*\*[：:]\s*([0-9.]+)', strategy_text)
    if quality_match:
        try:
            strategy["quality_threshold"] = float(quality_match.group(1))
        except ValueError:
            pass
    
    # 提取風險評估
    risk_match = re.search(r'\*\*風險評估\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', strategy_text, re.DOTALL)
    if risk_match:
        risks = re.findall(r'-\s*(.+)', risk_match.group(1))
        strategy["risk_assessment"] = [risk.strip() for risk in risks]
    
    # 提取成功標準
    success_match = re.search(r'\*\*成功標準\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', strategy_text, re.DOTALL)
    if success_match:
        criteria = re.findall(r'-\s*(.+)', success_match.group(1))
        strategy["success_criteria"] = [criterion.strip() for criterion in criteria]
    
    # 提取應急計劃
    contingency_match = re.search(r'\*\*應急計劃\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', strategy_text, re.DOTALL)
    if contingency_match:
        plans = re.findall(r'-\s*(.+)', contingency_match.group(1))
        strategy["contingency_plans"] = [plan.strip() for plan in plans]
    
    return strategy


def prepare_workflow_handoff(strategy_decision: dict, intent_analysis: dict, current_state: dict) -> dict:
    """準備工作交接上下文"""
    
    next_node = determine_optimal_next_action(strategy_decision, current_state)
    
    handoff = {
        "from_node": "strategic_reasoning",
        "to_node": next_node,
        "handoff_summary": f"策略制定完成，採用 {strategy_decision.get('strategy_type', '通用')} 策略，執行方法為 {strategy_decision.get('execution_approach', '順序執行')}",
        "key_insights": [
            f"用戶目標：{intent_analysis.get('user_goal', '未明確')}",
            f"複雜度：{intent_analysis.get('complexity_assessment', '中等')}",
            f"推薦工具：{', '.join(strategy_decision.get('tool_selection', ['google_search']))}"
        ],
        "execution_instructions": strategy_decision.get("priority_sequence", ["執行基本搜索"]),
        "context_priorities": [
            "保持用戶目標的清晰度",
            "遵循策略制定的品質標準",
            "注意風險因素和應急計劃"
        ],
        "expected_outcomes": strategy_decision.get("success_criteria", ["提供有用的回答"])
    }
    
    return handoff


def determine_optimal_next_action(strategy_decision: dict, current_state: dict) -> str:
    """確定最優的下一步行動"""
    
    strategy_type = strategy_decision.get("strategy_type", "general_inquiry")
    tool_preference = strategy_decision.get("tool_selection", ["google_search"])[0]
    
    # 基於策略類型和工具偏好決定下一個節點
    if strategy_type in ["editorial_workflow", "content_curation"]:
        return "editorial_flow"
    elif "web_scraping" in tool_preference or "content_analysis" in tool_preference:
        return "google_flow"  # 使用 Google 流程處理複雜搜索
    elif current_state["quality_metrics"]["readiness_score"] > 0.8:
        return "finalize_answer"
    else:
        return "google_flow"


def identify_execution_gaps(current_state: dict, strategy_decision: dict) -> List[str]:
    """識別執行缺口"""
    gaps = []
    
    # 檢查信息充足性
    if current_state["available_information"]["search_results"] < 1:
        gaps.append("缺少基本搜索結果")
    
    # 檢查品質要求
    required_quality = strategy_decision.get("quality_threshold", 0.7)
    current_quality = current_state["quality_metrics"]["readiness_score"]
    
    if current_quality < required_quality:
        gaps.append(f"品質未達標準 ({current_quality:.2f} < {required_quality:.2f})")
    
    # 檢查任務完成度
    available_info = current_state["available_information"]
    if available_info["completed_tasks"] < available_info["total_tasks"] * 0.5:
        gaps.append("任務完成度不足")
    
    return gaps


def generate_fallback_strategy(intent_analysis: dict, current_state: dict) -> dict:
    """生成後備策略"""
    return {
        "strategy_type": "general_inquiry",
        "execution_approach": "sequential",
        "tool_selection": ["google_search"],
        "priority_sequence": ["基礎搜索", "整理回答"],
        "quality_threshold": 0.6,
        "risk_assessment": ["策略生成失敗，使用後備方案"],
        "success_criteria": ["提供基本回答"],
        "contingency_plans": ["重新嘗試策略生成"]
    }


def calculate_strategy_confidence(strategy_decision: dict, similar_strategies: List[dict]) -> float:
    """計算策略信心度"""
    base_confidence = 0.7
    
    # 基於歷史經驗調整
    if similar_strategies:
        success_rate = sum(s.get("outcome_metrics", {}).get("success_rate", 0.5) for s in similar_strategies) / len(similar_strategies)
        base_confidence += (success_rate - 0.5) * 0.3
    
    # 基於策略完整性調整
    required_fields = ["strategy_type", "execution_approach", "tool_selection", "success_criteria"]
    completeness = sum(1 for field in required_fields if strategy_decision.get(field)) / len(required_fields)
    base_confidence *= completeness
    
    return min(base_confidence, 1.0)


def assess_execution_readiness(current_state: dict, strategy_decision: dict) -> float:
    """評估執行就緒度"""
    readiness_factors = [
        current_state["quality_metrics"]["readiness_score"],
        min(strategy_decision.get("quality_threshold", 0.7), 1.0),
        1.0 if strategy_decision.get("tool_selection") else 0.5,
        1.0 if strategy_decision.get("success_criteria") else 0.5
    ]
    
    return sum(readiness_factors) / len(readiness_factors)


def record_strategy_decision(memory_manager: ContextMemoryManager, intent_analysis: dict, strategy_decision: dict):
    """記錄策略決策供未來學習"""
    try:
        intent_pattern = f"{intent_analysis.get('user_goal', '')} | {' '.join(intent_analysis.get('intent_categories', []))}"
        
        # 這裡暫時記錄，實際的結果評估會在執行完成後進行
        outcome_placeholder = {
            "timestamp": datetime.now().isoformat(),
            "strategy_applied": True,
            "preliminary_confidence": calculate_strategy_confidence(strategy_decision, [])
        }
        
        memory_manager.remember_successful_strategy(intent_pattern, strategy_decision, outcome_placeholder)
        
    except Exception as e:
        logger.warning(f"策略決策記錄失敗: {e}")


# 輔助函數
def estimate_context_length(state: EnhancedOverallState) -> int:
    """估算上下文長度"""
    total_length = 0
    
    # 估算各個字段的長度
    for key, value in state.items():
        if isinstance(value, str):
            total_length += len(value)
        elif isinstance(value, (list, dict)):
            total_length += len(str(value))
    
    return total_length


def estimate_processing_time(state: EnhancedOverallState) -> float:
    """估算處理時間"""
    # 基於執行歷史估算
    execution_count = state.get("execution_count", 0)
    return min(execution_count * 2.0 + 5.0, 60.0)  # 最多60秒


def intelligent_action_selector(state: EnhancedOverallState) -> str:
    """智能行動選擇器"""
    next_action = state.get("next_action", "google_flow")
    
    logger.info(f"🎯 策略推理完成，選擇執行流程: {next_action}")
    
    return next_action