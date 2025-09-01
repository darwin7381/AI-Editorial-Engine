"""
Truly Correct Strategic Reasoning Node - 真正讓 Agent 明白自己角色的版本
"""
from typing import Dict, Any
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from datetime import datetime, timedelta
import os
import logging

from workflows.enhanced.enhanced_state import EnhancedOverallState

logger = logging.getLogger(__name__)


def strategic_reasoning(state: EnhancedOverallState, config: RunnableConfig, *, store) -> dict:
    """策略推理專家"""
    
    intent_analysis = state.get("user_intent_analysis", {})
    requirements = state.get("structured_requirements", {})
    time_context = state.get("time_context", {})
    current_results = state.get("web_research_result", [])
    current_iteration = state.get("execution_count", 0)
    
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0.1,
        max_retries=2,
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    
    if current_iteration == 0:
        prompt = f"""
你是一個策略規劃專家，正在幫助用戶完成任務。

【重要】你在一個 AI 助手系統中工作：
- 你制定策略後，會有專門的執行助手去執行具體操作
- 執行助手有各種工具可以搜索網站、分析內容、提取信息
- 你只需要告訴執行助手該做什麼，不需要考慮技術實現

【用戶需求】
{intent_analysis.get('user_goal', '未明確')}

【具體要求】
{chr(10).join(f'- {req}' for req in requirements.get('explicit_requirements', []))}

【時間信息】
昨天的具體日期：{time_context.get('yesterday_date', '未知')}
時間範圍：{time_context.get('yesterday_start', '未知')} 到 {time_context.get('yesterday_end', '未知')}

【你需要制定策略】
請告訴執行助手應該怎麼做：

**選擇執行方式**：
[選擇：google_flow（搜索）/ deep_search_flow（深度搜索）/ verification_flow（驗證）/ synthesis_flow（分析）/ finalize_answer（直接回答）]

**執行步驟**：
[告訴執行助手需要做哪些事情，按順序列出]

**檢查要點**：
[每個步驟完成後應該檢查什麼]

**品質要求**：
[設定 0.0-1.0 的品質標準]

請制定清晰的執行策略。
"""
    else:
        prompt = f"""
你是策略規劃專家，正在第 {current_iteration + 1} 輪策略調整。

【當前情況】
用戶原始需求：{intent_analysis.get('user_goal', '未明確')}
昨天日期：{time_context.get('yesterday_date', '未知')}

【執行助手已完成的工作】
獲得了 {len(current_results)} 個結果：
{chr(10).join(f'- {result.get("content", str(result))[:80]}...' for result in current_results[:3])}

【你需要重新評估】
基於這些結果，執行助手下一步應該做什麼？

**選擇執行方式**：
[選擇下一步最合適的方式]

**執行步驟**：
[告訴執行助手接下來要做什麼]

**檢查要點**：
[如何驗證下一步是否成功]

**品質要求**：
[調整品質標準]

請基於當前結果調整策略。
"""
    
    try:
        response = llm.invoke(prompt)
        analysis = response.content
        
        # 簡單解析
        selected_flow = extract_selected_flow(analysis)
        steps = extract_steps(analysis)
        checkpoints = extract_checkpoints(analysis)
        quality = extract_quality(analysis)
        
        return {
            "current_strategy": {
                "selected_action": selected_flow,
                "quality_threshold": quality
            },
            "execution_plan": {
                "steps": steps,
                "checkpoints": checkpoints
            },
            "next_action": selected_flow,
            "raw_strategy_analysis": analysis
        }
        
    except Exception as e:
        logger.error(f"策略推理失敗: {e}")
        return {
            "current_strategy": {
                "selected_action": "google_flow",
                "quality_threshold": 0.7
            },
            "execution_plan": {
                "steps": ["執行搜索"],
                "checkpoints": ["檢查結果"]
            },
            "next_action": "google_flow",
            "error": str(e)
        }


def extract_selected_flow(text: str) -> str:
    """提取選擇的流程"""
    import re
    flows = ["google_flow", "deep_search_flow", "verification_flow", "synthesis_flow", "finalize_answer"]
    
    for flow in flows:
        if flow in text:
            return flow
    
    return "google_flow"


def extract_steps(text: str) -> list:
    """提取執行步驟"""
    import re
    
    steps_match = re.search(r'\*\*執行步驟\*\*(.+?)(?=\*\*檢查要點|\*\*品質|$)', text, re.DOTALL)
    if not steps_match:
        return ["執行基本操作"]
    
    lines = re.findall(r'(?:^|\n)\s*(?:\d+\.|\-|\*)\s*(.+)', steps_match.group(1))
    return [line.strip() for line in lines if line.strip() and len(line.strip()) > 5]


def extract_checkpoints(text: str) -> list:
    """提取檢查點"""
    import re
    
    cp_match = re.search(r'\*\*檢查要點\*\*(.+?)(?=\*\*品質|$)', text, re.DOTALL)
    if not cp_match:
        return ["檢查基本結果"]
    
    lines = re.findall(r'(?:^|\n)\s*(?:\d+\.|\-|\*)\s*(.+)', cp_match.group(1))
    return [line.strip() for line in lines if line.strip() and len(line.strip()) > 5]


def extract_quality(text: str) -> float:
    """提取品質要求"""
    import re
    
    quality_match = re.search(r'[0-9]\.[0-9]+', text)
    if quality_match:
        try:
            return float(quality_match.group())
        except:
            pass
    
    return 0.7


def intelligent_action_selector(state: EnhancedOverallState) -> str:
    """行動選擇器"""
    return state.get("next_action", "google_flow")
