"""
Correct Strategic Reasoning Node - 正確的策略推理節點
兼顧 Planning 工作，制定詳細的執行計劃和檢查點
"""
from typing import Dict, Any, List
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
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

from workflows.enhanced.enhanced_state import EnhancedOverallState

logger = logging.getLogger(__name__)


def strategic_reasoning(state: EnhancedOverallState, config: RunnableConfig, *, store: BaseStore) -> dict:
    """
    🧠 策略推理專家：制定執行策略 + 規劃執行計劃
    
    【角色定位】
    - 身份：策略制定與執行規劃專家
    - 專長：策略選擇、工具配置、執行計劃制定
    - 工作流位置：第二節點，接收意圖分析，制定完整執行方案
    - 接手者：執行節點會按照我制定的策略和計劃執行
    
    【核心職責】（兼顧 Strategic Reasoning + Planning）
    1. 基於意圖分析選擇最適合的執行策略
    2. 配置具體的工具和執行流程
    3. 制定詳細的執行計劃和步驟
    4. 設定關鍵檢查點（Checkpoints）和里程碑（Milestones）
    5. 建立品質標準和驗證機制
    6. 決定執行路徑和工作交接
    """
    
    # 獲取意圖理解結果
    intent_analysis = state.get("user_intent_analysis", {})
    structured_requirements = state.get("structured_requirements", {})
    
    # 系統可用資源
    available_flows = ["google_flow", "editorial_flow", "finalize_answer"]
    available_tools = ["google_search", "tavily_search", "web_scraping", "content_analysis"]
    
    # 初始化 LLM
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0.2,
        max_retries=2,
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    
    # 建立策略推理和規劃提示
    strategy_planning_prompt = f"""
    你是 Enhanced ReAct Workflow 中的「策略推理與執行規劃專家」。

    【你的角色與責任】
    - 專業的策略制定與執行規劃專家
    - 基於意圖理解專家的分析，制定完整的執行方案
    - 為執行節點提供詳細的策略指導和執行計劃

    【工作流程脈絡】
    - 前一步：意圖理解專家已完成深度需求分析
    - 當前步：你需要制定策略和執行計劃
    - 下一步：執行節點會按照你的計劃執行具體操作
    - 後續：Observing 專家會評估執行效果

    【意圖理解專家的分析結果】
    用戶真正目標：{intent_analysis.get('user_goal', '未明確')}
    複雜度評估：{intent_analysis.get('complexity_assessment', '未評估')}
    領域特性：{intent_analysis.get('domain_characteristics', '未識別')}

    明確需求：{structured_requirements.get('explicit_requirements', [])}
    隱含需求：{structured_requirements.get('implicit_requirements', [])}
    約束條件：{structured_requirements.get('constraints', [])}
    品質期望：{structured_requirements.get('quality_expectations', [])}
    成功標準：{structured_requirements.get('success_criteria', [])}

    【系統可用資源】
    可用執行流程：{available_flows}
    可用工具：{available_tools}

    【請制定完整的執行策略和計劃】

    **第一部分：策略制定**

    **執行策略類型**：
    [選擇：information_gathering/content_creation/data_analysis/editorial_workflow/research_intensive]

    **工具配置方案**：
    [從 {available_tools} 中選擇最適合的工具組合，說明選擇理由]

    **執行流程路徑**：
    [選擇：{available_flows}，說明選擇理由]

    **品質標準設定**：
    [基於用戶期望設定品質閾值：0.0-1.0，說明設定理由]

    **第二部分：執行計劃**

    **詳細執行步驟**：
    1. 步驟1：[具體動作] - 預估時間：[X分鐘] - 使用工具：[工具名]
    2. 步驟2：[具體動作] - 預估時間：[X分鐘] - 使用工具：[工具名]
    3. 步驟3：[具體動作] - 預估時間：[X分鐘] - 使用工具：[工具名]
    4. 步驟4：[具體動作] - 預估時間：[X分鐘] - 使用工具：[工具名]
    5. 步驟5：[具體動作] - 預估時間：[X分鐘] - 使用工具：[工具名]
    ...

    **關鍵檢查點（Checkpoints）**：
    1. CP1：[檢查點名稱] - 驗證標準：[具體驗證方法] - 預期時間：[X分鐘後]
    2. CP2：[檢查點名稱] - 驗證標準：[具體驗證方法] - 預期時間：[X分鐘後]
    3. CP3：[檢查點名稱] - 驗證標準：[具體驗證方法] - 預期時間：[X分鐘後]
    4. CP4：[檢查點名稱] - 驗證標準：[具體驗證方法] - 預期時間：[X分鐘後]
    ...

    **執行里程碑（Milestones）**：
    1. M1：[里程碑名稱] - 完成標準：[具體標準] - 預計完成：[X分鐘]
    2. M2：[里程碑名稱] - 完成標準：[具體標準] - 預計完成：[X分鐘]
    3. M3：[里程碑名稱] - 完成標準：[具體標準] - 預計完成：[X分鐘]
    ...

    **風險評估與應急計劃**：
    風險1：[具體風險] - 應急方案：[具體應對方法]
    風險2：[具體風險] - 應急方案：[具體應對方法]
    風險3：[具體風險] - 應急方案：[具體應對方法]

    **策略信心度**：
    [0.0-1.0，你對整個策略和計劃的信心度，說明理由]

    請制定詳細且可執行的策略和計劃，確保執行節點能夠按部就班地完成任務。
    """
    
    try:
        strategy_result = llm.invoke(strategy_planning_prompt)
        strategy_text = strategy_result.content
        
        # 解析策略和計劃
        parsed_strategy = parse_comprehensive_strategy(strategy_text)
        
        # 決定執行流程
        next_action = determine_execution_flow(parsed_strategy, available_flows)
        
        return {
            "current_strategy": {
                "strategy_type": parsed_strategy["strategy_type"],
                "tool_configuration": parsed_strategy["tool_configuration"],
                "execution_flow_path": parsed_strategy["execution_flow_path"],
                "quality_threshold": parsed_strategy["quality_threshold"],
                "strategy_confidence": parsed_strategy["strategy_confidence"]
            },
            "execution_plan": {
                "detailed_steps": parsed_strategy["detailed_steps"],
                "total_steps": len(parsed_strategy["detailed_steps"]),
                "estimated_total_time": sum(step.get("estimated_minutes", 2) for step in parsed_strategy["detailed_steps"])
            },
            "execution_checkpoints": parsed_strategy["execution_checkpoints"],
            "execution_milestones": parsed_strategy["execution_milestones"],
            "risk_management": {
                "identified_risks": parsed_strategy["identified_risks"],
                "contingency_plans": parsed_strategy["contingency_plans"]
            },
            "next_action": next_action,
            "handoff_context": {
                "from_node": "strategic_reasoning",
                "to_node": next_action,
                "strategy_summary": f"採用 {parsed_strategy['strategy_type']} 策略，{len(parsed_strategy['detailed_steps'])} 步驟執行計劃",
                "execution_plan": parsed_strategy["detailed_steps"],
                "checkpoints": parsed_strategy["execution_checkpoints"],
                "quality_requirements": parsed_strategy["quality_threshold"],
                "tools_to_use": parsed_strategy["tool_configuration"]
            },
            "planning_metadata": {
                "planning_completeness": assess_planning_completeness(parsed_strategy),
                "execution_readiness": assess_execution_readiness(parsed_strategy),
                "strategy_confidence": parsed_strategy["strategy_confidence"]
            }
        }
        
    except Exception as e:
        logger.error(f"策略推理和規劃失敗: {e}")
        return generate_comprehensive_fallback_strategy(intent_analysis, available_flows, available_tools)


def parse_comprehensive_strategy(strategy_text: str) -> dict:
    """解析完整的策略和計劃回應"""
    import re
    
    result = {
        "strategy_type": "information_gathering",
        "tool_configuration": ["google_search"],
        "execution_flow_path": "google_flow",
        "quality_threshold": 0.7,
        "detailed_steps": [],
        "execution_checkpoints": [],
        "execution_milestones": [],
        "identified_risks": [],
        "contingency_plans": [],
        "strategy_confidence": 0.7
    }
    
    # 提取執行策略類型
    strategy_match = re.search(r'\*\*執行策略類型\*\*[：:]\s*\[?([^\]]+)\]?', strategy_text)
    if strategy_match:
        result["strategy_type"] = strategy_match.group(1).strip()
    
    # 提取工具配置
    tools_match = re.search(r'\*\*工具配置方案\*\*[：:]\s*\[([^\]]+)\]', strategy_text)
    if tools_match:
        tools_text = tools_match.group(1)
        result["tool_configuration"] = [tool.strip() for tool in re.split(r'[,，]', tools_text)]
    
    # 提取執行流程路徑
    flow_match = re.search(r'\*\*執行流程路徑\*\*[：:]\s*\[([^\]]+)\]', strategy_text)
    if flow_match:
        result["execution_flow_path"] = flow_match.group(1).strip()
    
    # 提取品質標準
    quality_match = re.search(r'\*\*品質標準設定\*\*[：:]\s*\[([0-9.]+)\]', strategy_text)
    if quality_match:
        try:
            result["quality_threshold"] = float(quality_match.group(1))
        except ValueError:
            pass
    
    # 提取詳細執行步驟 - 修正正則表達式
    steps_match = re.search(r'\*\*詳細執行步驟\*\*[：:](.+?)(?=\*\*關鍵檢查點|\*\*執行里程碑|\*\*風險評估|$)', strategy_text, re.DOTALL)
    if steps_match:
        steps_text = steps_match.group(1)
        # 尋找步驟模式：數字. **步驟X：描述** - 預估時間：X分鐘 - 使用工具：工具名
        step_patterns = re.findall(r'\d+\.\s*\*?\*?步驟\d*[：:]?([^-]+?)\*?\*?\s*-\s*預估時間[：:]?\s*([^-]+?)\s*-\s*使用工具[：:]?\s*(.+?)(?=\n\s*\d+\.|\n\s*\*|$)', steps_text, re.DOTALL)
        
        if not step_patterns:
            # 備用模式：簡單的數字開頭
            step_patterns = re.findall(r'\d+\.\s*([^-\n]+?)\s*-\s*預估時間[：:]?\s*([^-\n]+?)\s*-\s*使用工具[：:]?\s*([^\n]+)', steps_text)
        
        result["detailed_steps"] = [
            {
                "step_id": f"step_{i+1}",
                "action": step[0].strip(),
                "estimated_time": step[1].strip(),
                "tools": [tool.strip() for tool in step[2].split(',') if tool.strip()],
                "estimated_minutes": extract_minutes(step[1])
            }
            for i, step in enumerate(step_patterns)
        ]
    
    # 提取檢查點 - 修正解析邏輯
    checkpoints_match = re.search(r'\*\*關鍵檢查點.*?\*\*[：:](.+?)(?=\*\*執行里程碑|\*\*風險評估|$)', strategy_text, re.DOTALL)
    if checkpoints_match:
        checkpoints_text = checkpoints_match.group(1)
        # 尋找 CP 模式
        checkpoint_patterns = re.findall(r'\d+\.\s*\*?\*?CP\d*[：:]?([^-]+?)\*?\*?\s*-\s*驗證標準[：:]?\s*([^-]+?)\s*-\s*預期時間[：:]?\s*([^\n]+)', checkpoints_text, re.DOTALL)
        
        result["execution_checkpoints"] = [
            {
                "checkpoint_id": f"cp_{i+1}",
                "name": cp[0].strip(),
                "verification_criteria": cp[1].strip(),
                "expected_time": cp[2].strip()
            }
            for i, cp in enumerate(checkpoint_patterns)
        ]
    
    # 提取里程碑 - 修正解析邏輯
    milestones_match = re.search(r'\*\*執行里程碑.*?\*\*[：:](.+?)(?=\*\*風險評估|\*\*策略信心度|$)', strategy_text, re.DOTALL)
    if milestones_match:
        milestones_text = milestones_match.group(1)
        # 尋找 M 模式
        milestone_patterns = re.findall(r'\d+\.\s*\*?\*?M\d*[：:]?([^-]+?)\*?\*?\s*-\s*完成標準[：:]?\s*([^-]+?)\s*-\s*預計完成[：:]?\s*([^\n]+)', milestones_text, re.DOTALL)
        
        result["execution_milestones"] = [
            {
                "milestone_id": f"m_{i+1}",
                "name": ms[0].strip(),
                "completion_criteria": ms[1].strip(),
                "estimated_completion": ms[2].strip()
            }
            for i, ms in enumerate(milestone_patterns)
        ]
    
    # 提取風險和應急計劃
    risk_match = re.search(r'\*\*風險評估與應急計劃\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', strategy_text, re.DOTALL)
    if risk_match:
        risk_lines = re.findall(r'風險\d*[：:]?\s*(.+?)\s*-\s*應急方案[：:]?\s*(.+)', risk_match.group(1))
        result["identified_risks"] = [risk[0].strip() for risk in risk_lines]
        result["contingency_plans"] = [risk[1].strip() for risk in risk_lines]
    
    # 提取策略信心度
    confidence_match = re.search(r'\*\*策略信心度\*\*[：:]\s*\[?([0-9.]+)\]?', strategy_text)
    if confidence_match:
        try:
            result["strategy_confidence"] = float(confidence_match.group(1))
        except ValueError:
            pass
    
    return result


def extract_minutes(time_text: str) -> int:
    """從時間文本中提取分鐘數"""
    import re
    
    # 尋找數字
    numbers = re.findall(r'(\d+)', time_text)
    if numbers:
        return int(numbers[0])
    
    # 根據關鍵詞估算
    if '小時' in time_text or 'hour' in time_text.lower():
        return 60
    elif '分鐘' in time_text or 'minute' in time_text.lower():
        return 5
    else:
        return 2  # 默認2分鐘


def determine_execution_flow(strategy: dict, available_flows: List[str]) -> str:
    """基於策略決定執行流程"""
    specified_flow = strategy.get("execution_flow_path", "google_flow")
    
    # 驗證指定的流程是否可用
    if specified_flow in available_flows:
        return specified_flow
    
    # 基於策略類型選擇
    strategy_type = strategy.get("strategy_type", "information_gathering")
    if strategy_type in ["editorial_workflow", "content_creation"]:
        return "editorial_flow"
    else:
        return "google_flow"


def assess_planning_completeness(strategy: dict) -> float:
    """評估規劃完整性"""
    required_components = [
        "strategy_type",
        "tool_configuration", 
        "detailed_steps",
        "execution_checkpoints",
        "execution_milestones"
    ]
    
    completeness = 0.0
    for component in required_components:
        if strategy.get(component):
            if isinstance(strategy[component], list) and len(strategy[component]) > 0:
                completeness += 0.2
            elif isinstance(strategy[component], str) and strategy[component].strip():
                completeness += 0.2
    
    return completeness


def assess_execution_readiness(strategy: dict) -> float:
    """評估執行就緒度"""
    readiness_factors = [
        len(strategy.get("detailed_steps", [])) >= 3,  # 至少3個執行步驟
        len(strategy.get("execution_checkpoints", [])) >= 2,  # 至少2個檢查點
        len(strategy.get("execution_milestones", [])) >= 1,  # 至少1個里程碑
        strategy.get("quality_threshold", 0) > 0,  # 有品質標準
        len(strategy.get("tool_configuration", [])) > 0  # 有工具配置
    ]
    
    return sum(readiness_factors) / len(readiness_factors)


def generate_comprehensive_fallback_strategy(intent_analysis: dict, available_flows: List[str], available_tools: List[str]) -> dict:
    """生成完整的後備策略"""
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
                {"step_id": "step_1", "action": "執行初步搜索", "estimated_time": "2分鐘", "tools": ["google_search"], "estimated_minutes": 2},
                {"step_id": "step_2", "action": "分析搜索結果", "estimated_time": "1分鐘", "tools": ["content_analysis"], "estimated_minutes": 1},
                {"step_id": "step_3", "action": "補充深度搜索", "estimated_time": "3分鐘", "tools": ["tavily_search"], "estimated_minutes": 3},
                {"step_id": "step_4", "action": "整理和格式化結果", "estimated_time": "2分鐘", "tools": ["content_analysis"], "estimated_minutes": 2}
            ],
            "total_steps": 4,
            "estimated_total_time": 8
        },
        "execution_checkpoints": [
            {"checkpoint_id": "cp_1", "name": "初步搜索完成", "verification_criteria": "獲得至少3個相關結果", "expected_time": "2分鐘後"},
            {"checkpoint_id": "cp_2", "name": "結果分析完成", "verification_criteria": "識別出關鍵信息", "expected_time": "3分鐘後"},
            {"checkpoint_id": "cp_3", "name": "深度搜索完成", "verification_criteria": "補充信息獲取完成", "expected_time": "6分鐘後"},
            {"checkpoint_id": "cp_4", "name": "最終整理完成", "verification_criteria": "結果格式化並驗證", "expected_time": "8分鐘後"}
        ],
        "execution_milestones": [
            {"milestone_id": "m_1", "name": "搜索階段完成", "completion_criteria": "所有搜索任務完成", "estimated_completion": "6分鐘"},
            {"milestone_id": "m_2", "name": "整理階段完成", "completion_criteria": "結果整理和驗證完成", "estimated_completion": "8分鐘"}
        ],
        "risk_management": {
            "identified_risks": ["搜索結果不足", "信息品質不佳", "時間超出預期"],
            "contingency_plans": ["使用備用搜索工具", "降低品質標準", "簡化輸出格式"]
        },
        "next_action": "google_flow",
        "handoff_context": {
            "from_node": "strategic_reasoning",
            "to_node": "google_flow",
            "strategy_summary": "採用 information_gathering 策略，4 步驟執行計劃",
            "execution_plan": [
                {"step_id": "step_1", "action": "執行初步搜索", "tools": ["google_search"]},
                {"step_id": "step_2", "action": "分析搜索結果", "tools": ["content_analysis"]},
                {"step_id": "step_3", "action": "補充深度搜索", "tools": ["tavily_search"]},
                {"step_id": "step_4", "action": "整理和格式化結果", "tools": ["content_analysis"]}
            ],
            "checkpoints": [
                {"checkpoint_id": "cp_1", "name": "初步搜索完成", "verification_criteria": "獲得至少3個相關結果"},
                {"checkpoint_id": "cp_2", "name": "結果分析完成", "verification_criteria": "識別出關鍵信息"},
                {"checkpoint_id": "cp_3", "name": "深度搜索完成", "verification_criteria": "補充信息獲取完成"},
                {"checkpoint_id": "cp_4", "name": "最終整理完成", "verification_criteria": "結果格式化並驗證"}
            ],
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