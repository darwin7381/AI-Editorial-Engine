"""
Actually Correct Strategic Reasoning Node - 真正正確的策略推理節點
讓 Agent 明確知道自己的角色和環境
"""
from typing import Dict, Any, List
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from datetime import datetime, timedelta
import os
import logging

from workflows.enhanced.enhanced_state import EnhancedOverallState

logger = logging.getLogger(__name__)


def strategic_reasoning(state: EnhancedOverallState, config: RunnableConfig, *, store) -> dict:
    """
    🧠 策略推理專家：制定執行策略
    """
    
    # 獲取輸入
    intent_analysis = state.get("user_intent_analysis", {})
    requirements = state.get("structured_requirements", {})
    current_results = state.get("web_research_result", [])
    current_iteration = state.get("execution_count", 0)
    
    # 計算具體的昨天日期
    yesterday = datetime.now() - timedelta(days=1)
    yesterday_date = yesterday.strftime("%Y年%m月%d日")
    
    # 初始化 LLM
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0.1,
        max_retries=2,
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    
    if current_iteration == 0:
        # 初始策略制定
        prompt = f"""
你是一個策略規劃專家，正在一個 AI 工作流系統中工作。

【你的身份和環境】
- 你是策略制定專家，負責分析情況並制定執行計劃
- 你在一個 AI Agent 工作流中，你制定策略後會有其他專門的執行 Agent 去執行
- 你不需要寫程式或開發工具，只需要制定策略
- 執行 Agent 會有各種現成的工具可以使用

【當前任務分析】
用戶目標：{intent_analysis.get('user_goal', '未明確')}

用戶明確要求：
{chr(10).join(f'- {req}' for req in requirements.get('explicit_requirements', []))}

【重要】昨天的具體日期是：{yesterday_date}

【你需要制定策略】
你的工作是分析這個任務，然後制定執行策略。

1. 這個任務需要什麼樣的執行方法？
2. 應該選擇哪個執行流程？（可選：google_flow, deep_search_flow, verification_flow, synthesis_flow, finalize_answer）
3. 執行時需要什麼工具？
4. 需要哪些具體的執行步驟？
5. 如何驗證每個步驟是否成功？
6. 品質標準應該設定多高？

請分析並制定策略：

**選擇執行流程**：[從可選流程中選一個]

**執行步驟清單**：
[列出需要的具體步驟，不限數量，根據任務複雜度決定]

**檢查點清單**：
[列出關鍵的驗證點，確保每步都能檢查是否成功]

**品質要求**：[0.0-1.0]

**策略說明**：[簡單說明為什麼選擇這個策略]
"""
    else:
        # 策略調整
        results_summary = f"目前已獲得 {len(current_results)} 個結果"
        prompt = f"""
你是策略規劃專家，正在第 {current_iteration + 1} 輪策略調整。

【當前情況】
用戶原始目標：{intent_analysis.get('user_goal', '未明確')}
昨天的具體日期：{yesterday_date}

【前一輪執行結果】
{results_summary}

執行結果內容：
{chr(10).join(f'- {result.get("content", str(result))[:100]}...' for result in current_results[:3])}

【你需要重新評估】
基於這些執行結果，你需要決定：

1. 這些結果是否足夠完成用戶目標？
2. 如果不夠，下一步應該做什麼？
3. 需要調整執行策略嗎？

請重新制定策略：

**選擇執行流程**：[選擇下一步最合適的流程]

**執行步驟清單**：
[基於當前結果，列出下一步需要的具體步驟]

**檢查點清單**：
[列出如何驗證下一步是否成功]

**品質要求**：[0.0-1.0]

**調整說明**：[說明為什麼需要這樣調整]
"""
    
    try:
        response = llm.invoke(prompt)
        analysis = response.content
        
        # 簡單解析（不強制結構）
        parsed = parse_strategy_response_simple(analysis)
        
        return {
            "current_strategy": {
                "selected_action": parsed["selected_flow"],
                "reasoning": parsed["strategy_explanation"],
                "quality_threshold": parsed["quality_requirement"]
            },
            "execution_plan": {
                "steps": parsed["execution_steps"],
                "checkpoints": parsed["checkpoints"],
                "raw_analysis": analysis  # 保留完整分析
            },
            "next_action": parsed["selected_flow"],
            "iteration_context": {
                "current_iteration": current_iteration + 1,
                "is_initial": current_iteration == 0
            }
        }
        
    except Exception as e:
        logger.error(f"策略推理失敗: {e}")
        return {
            "current_strategy": {
                "selected_action": "google_flow",
                "reasoning": "策略分析失敗，使用基礎搜索",
                "quality_threshold": 0.7
            },
            "execution_plan": {
                "steps": ["執行基礎搜索"],
                "checkpoints": ["檢查搜索結果"],
                "raw_analysis": f"錯誤: {str(e)}"
            },
            "next_action": "google_flow",
            "iteration_context": {
                "current_iteration": current_iteration + 1,
                "is_initial": current_iteration == 0
            }
        }


def parse_strategy_response_simple(analysis_text: str) -> dict:
    """簡單解析策略回應，不強制複雜結構"""
    import re
    
    # 提取選擇的流程
    flow_match = re.search(r'\*\*選擇執行流程\*\*[：:]\s*\[?([^\]]+)\]?', analysis_text)
    selected_flow = flow_match.group(1).strip() if flow_match else "google_flow"
    
    # 提取執行步驟
    steps_match = re.search(r'\*\*執行步驟清單\*\*[：:](.+?)(?=\*\*檢查點|\*\*品質|$)', analysis_text, re.DOTALL)
    steps = []
    if steps_match:
        step_lines = re.findall(r'(?:^|\n)\s*(?:\d+\.|\-|\*)\s*(.+)', steps_match.group(1))
        steps = [step.strip() for step in step_lines if step.strip()]
    
    # 提取檢查點
    checkpoints_match = re.search(r'\*\*檢查點清單\*\*[：:](.+?)(?=\*\*品質|\*\*策略|$)', analysis_text, re.DOTALL)
    checkpoints = []
    if checkpoints_match:
        checkpoint_lines = re.findall(r'(?:^|\n)\s*(?:\d+\.|\-|\*)\s*(.+)', checkpoints_match.group(1))
        checkpoints = [cp.strip() for cp in checkpoint_lines if cp.strip()]
    
    # 提取品質要求
    quality_match = re.search(r'\*\*品質要求\*\*[：:]\s*\[?([0-9.]+)\]?', analysis_text)
    quality_requirement = float(quality_match.group(1)) if quality_match else 0.7
    
    # 提取策略說明
    explanation_match = re.search(r'\*\*(?:策略說明|調整說明)\*\*[：:](.+?)(?=\n\*\*|$)', analysis_text, re.DOTALL)
    strategy_explanation = explanation_match.group(1).strip() if explanation_match else "無說明"
    
    return {
        "selected_flow": selected_flow,
        "execution_steps": steps,
        "checkpoints": checkpoints,
        "quality_requirement": quality_requirement,
        "strategy_explanation": strategy_explanation
    }


def intelligent_action_selector(state: EnhancedOverallState) -> str:
    """智能行動選擇器"""
    selected_action = state.get("current_strategy", {}).get("selected_action", "google_flow")
    
    valid_actions = ["google_flow", "deep_search_flow", "verification_flow", "synthesis_flow", "finalize_answer"]
    
    if selected_action in valid_actions:
        return selected_action
    else:
        return "google_flow"
