"""
Final Fix Strategic Reasoning Node - 最終修正版
讓 Agent 明白自己只是在做決策，不是在做技術規劃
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
    """策略推理專家：決定下一步該做什麼"""
    
    intent_analysis = state.get("user_intent_analysis", {})
    requirements = state.get("structured_requirements", {})
    current_results = state.get("web_research_result", [])
    current_iteration = state.get("execution_count", 0)
    
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0.1,
        max_retries=2,
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    
    if current_iteration == 0:
        # 初始決策
        prompt = f"""
我需要幫助用戶完成這個任務：{intent_analysis.get('user_goal', '未明確')}

用戶的具體要求：
{chr(10).join(f'- {req}' for req in requirements.get('explicit_requirements', []))}

我有以下選項可以選擇：
1. google_flow - 使用搜索工具找信息
2. deep_search_flow - 進行深度搜索和內容提取
3. verification_flow - 驗證信息準確性
4. synthesis_flow - 分析和整理現有信息
5. finalize_answer - 直接回答用戶

我應該選擇哪個？為什麼？

我的選擇：
我選擇：[選一個]
原因：[簡單說明為什麼]

我需要執行助手做這些事：
1. [第一件事]
2. [第二件事]
3. [第三件事]
...

完成後我需要檢查：
- [檢查點1]
- [檢查點2]
- [檢查點3]
...

品質要求：[0.0-1.0]
"""
    else:
        # 基於結果調整
        prompt = f"""
我正在幫用戶完成：{intent_analysis.get('user_goal', '未明確')}

目前執行助手已經完成了一些工作，結果是：
{chr(10).join(f'- {result.get("content", str(result))[:100]}' for result in current_results[:5])}

現在我需要決定下一步：

這些結果夠了嗎？還是需要繼續？

我的決定：
我選擇：[google_flow/deep_search_flow/verification_flow/synthesis_flow/finalize_answer]
原因：[為什麼這樣選擇]

接下來要做：
1. [下一步要做的事]
2. [還需要做的事]
...

檢查重點：
- [需要檢查什麼]
- [如何確認成功]
...

品質要求：[0.0-1.0]
"""
    
    try:
        response = llm.invoke(prompt)
        analysis = response.content
        
        # 提取關鍵信息
        selected_flow = extract_choice(analysis)
        reasoning = extract_reasoning(analysis)
        steps = extract_todo_items(analysis)
        checkpoints = extract_check_items(analysis)
        quality = extract_quality_number(analysis)
        
        return {
            "current_strategy": {
                "selected_action": selected_flow,
                "reasoning": reasoning,
                "quality_threshold": quality
            },
            "execution_plan": {
                "steps": steps,
                "checkpoints": checkpoints
            },
            "next_action": selected_flow,
            "raw_analysis": analysis,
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
                "reasoning": "策略分析失敗，使用搜索",
                "quality_threshold": 0.7
            },
            "execution_plan": {
                "steps": ["搜索相關信息"],
                "checkpoints": ["檢查搜索結果"]
            },
            "next_action": "google_flow",
            "error": str(e)
        }


def extract_choice(text: str) -> str:
    """提取選擇的流程"""
    flows = ["google_flow", "deep_search_flow", "verification_flow", "synthesis_flow", "finalize_answer"]
    
    for flow in flows:
        if flow in text:
            return flow
    
    # 基於關鍵詞判斷
    if "搜索" in text or "找" in text:
        return "google_flow"
    elif "深度" in text or "詳細" in text:
        return "deep_search_flow"
    elif "驗證" in text or "確認" in text:
        return "verification_flow"
    elif "分析" in text or "整理" in text:
        return "synthesis_flow"
    else:
        return "google_flow"


def extract_reasoning(text: str) -> str:
    """提取推理原因"""
    import re
    
    reason_match = re.search(r'原因[：:](.+?)(?=\n\n|\n我需要|\n接下來|$)', text, re.DOTALL)
    if reason_match:
        return reason_match.group(1).strip()
    
    return "未提供原因"


def extract_todo_items(text: str) -> list:
    """提取要做的事情"""
    import re
    
    # 尋找 "我需要執行助手做" 或 "接下來要做" 部分
    todo_match = re.search(r'(?:我需要執行助手做|接下來要做)(.+?)(?=完成後|檢查重點|\n\n|品質要求|$)', text, re.DOTALL)
    if not todo_match:
        return ["執行相關操作"]
    
    lines = re.findall(r'(?:^|\n)\s*(?:\d+\.|\-)\s*(.+)', todo_match.group(1))
    return [line.strip() for line in lines if line.strip()]


def extract_check_items(text: str) -> list:
    """提取檢查項目"""
    import re
    
    check_match = re.search(r'(?:完成後我需要檢查|檢查重點)(.+?)(?=品質要求|\n\n|$)', text, re.DOTALL)
    if not check_match:
        return ["檢查基本結果"]
    
    lines = re.findall(r'(?:^|\n)\s*(?:\-|\*)\s*(.+)', check_match.group(1))
    return [line.strip() for line in lines if line.strip()]


def extract_quality_number(text: str) -> float:
    """提取品質數字"""
    import re
    
    quality_match = re.search(r'品質要求[：:]\s*\[?([0-9.]+)\]?', text)
    if quality_match:
        try:
            return float(quality_match.group(1))
        except:
            pass
    
    return 0.8


def intelligent_action_selector(state: EnhancedOverallState) -> str:
    """行動選擇器"""
    return state.get("next_action", "google_flow")
