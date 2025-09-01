"""
Actually Correct Intent Understanding Node - 真正正確的意圖理解節點
讓 Agent 明確知道自己在 Agent 工作流中的角色
"""
from typing import Dict, Any
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from datetime import datetime, timedelta
import os
import logging

from workflows.enhanced.enhanced_state import EnhancedOverallState

logger = logging.getLogger(__name__)


def intent_understanding(state: EnhancedOverallState, config: RunnableConfig, *, store) -> dict:
    """
    🎯 意圖理解專家：深度理解用戶需求
    """
    
    # 處理消息格式
    last_message = state["messages"][-1]
    if hasattr(last_message, 'content'):
        user_request = last_message.content
    elif isinstance(last_message, dict):
        user_request = last_message.get('content', str(last_message))
    else:
        user_request = str(last_message)
    
    # 計算具體時間
    now = datetime.now()
    yesterday = now - timedelta(days=1)
    yesterday_date = yesterday.strftime("%Y年%m月%d日")
    yesterday_start = yesterday.strftime("%Y-%m-%d 00:00:00")
    yesterday_end = yesterday.strftime("%Y-%m-%d 23:59:59")
    
    # 初始化 LLM
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0.1,
        max_retries=2,
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    
    prompt = f"""
你是一個需求分析專家，正在一個 AI 工作流系統中工作。

【你的角色】
- 你是意圖理解專家，專門分析用戶的真正需求
- 你在一個 AI Agent 工作流中，你分析完後會有策略專家制定執行計劃
- 你不需要制定執行策略，只需要深度理解用戶要什麼

【用戶請求】
{user_request}

【重要時間信息】
- 今天是：{now.strftime("%Y年%m月%d日")}
- 昨天是：{yesterday_date}
- 昨天的時間範圍：{yesterday_start} 到 {yesterday_end}

【請深度分析用戶需求】

**用戶的真正目標是什麼？**
[不只是表面請求，而是用戶想達成什麼目的]

**明確提到的需求：**
[用戶明確說了要什麼]

**隱含的需求：**
[用戶沒說但必須滿足的需求]

**約束條件：**
[時間、格式、品質等限制]

**複雜度評估：**
[這個任務簡單還是複雜？為什麼？]

**成功的標準：**
[什麼情況下用戶會滿意？]

請專注分析需求，不要建議技術方案。
"""
    
    try:
        response = llm.invoke(prompt)
        analysis = response.content
        
        # 簡單解析
        parsed = parse_intent_analysis_simple(analysis)
        
        return {
            "user_intent_analysis": {
                "user_goal": parsed["user_goal"],
                "complexity_assessment": parsed["complexity_assessment"],
                "raw_analysis": analysis
            },
            "structured_requirements": {
                "explicit_requirements": parsed["explicit_requirements"],
                "implicit_requirements": parsed["implicit_requirements"],
                "constraints": parsed["constraints"],
                "success_criteria": parsed["success_criteria"]
            },
            "time_context": {
                "yesterday_date": yesterday_date,
                "yesterday_start": yesterday_start,
                "yesterday_end": yesterday_end,
                "current_time": now.strftime("%Y-%m-%d %H:%M:%S")
            },
            "original_user_request": user_request
        }
        
    except Exception as e:
        logger.error(f"意圖理解失敗: {e}")
        return {
            "user_intent_analysis": {
                "user_goal": user_request,
                "complexity_assessment": "需要進一步分析",
                "raw_analysis": f"分析失敗: {str(e)}"
            },
            "structured_requirements": {
                "explicit_requirements": [user_request],
                "implicit_requirements": ["提供準確回答"],
                "constraints": ["無特殊約束"],
                "success_criteria": ["回答用戶問題"]
            },
            "time_context": {
                "yesterday_date": yesterday_date,
                "yesterday_start": yesterday_start,
                "yesterday_end": yesterday_end,
                "current_time": now.strftime("%Y-%m-%d %H:%M:%S")
            },
            "original_user_request": user_request
        }


def parse_intent_analysis_simple(analysis_text: str) -> dict:
    """簡單解析意圖分析"""
    import re
    
    # 提取用戶目標
    goal_match = re.search(r'\*\*用戶的真正目標是什麼？\*\*(.+?)(?=\*\*明確提到|$)', analysis_text, re.DOTALL)
    user_goal = goal_match.group(1).strip() if goal_match else "未明確"
    
    # 提取明確需求
    explicit_match = re.search(r'\*\*明確提到的需求[：:]?\*\*(.+?)(?=\*\*隱含|$)', analysis_text, re.DOTALL)
    explicit_requirements = []
    if explicit_match:
        lines = re.findall(r'(?:^|\n)\s*(?:\d+\.|\-|\*)\s*(.+)', explicit_match.group(1))
        explicit_requirements = [line.strip() for line in lines if line.strip()]
    
    # 提取隱含需求
    implicit_match = re.search(r'\*\*隱含的需求[：:]?\*\*(.+?)(?=\*\*約束|$)', analysis_text, re.DOTALL)
    implicit_requirements = []
    if implicit_match:
        lines = re.findall(r'(?:^|\n)\s*(?:\d+\.|\-|\*)\s*(.+)', implicit_match.group(1))
        implicit_requirements = [line.strip() for line in lines if line.strip()]
    
    # 提取約束條件
    constraints_match = re.search(r'\*\*約束條件[：:]?\*\*(.+?)(?=\*\*複雜度|$)', analysis_text, re.DOTALL)
    constraints = []
    if constraints_match:
        lines = re.findall(r'(?:^|\n)\s*(?:\d+\.|\-|\*)\s*(.+)', constraints_match.group(1))
        constraints = [line.strip() for line in lines if line.strip()]
    
    # 提取複雜度評估
    complexity_match = re.search(r'\*\*複雜度評估[：:]?\*\*(.+?)(?=\*\*成功|$)', analysis_text, re.DOTALL)
    complexity_assessment = complexity_match.group(1).strip() if complexity_match else "中等複雜度"
    
    # 提取成功標準
    success_match = re.search(r'\*\*成功的標準[：:]?\*\*(.+?)(?=\n\*\*|$)', analysis_text, re.DOTALL)
    success_criteria = []
    if success_match:
        lines = re.findall(r'(?:^|\n)\s*(?:\d+\.|\-|\*)\s*(.+)', success_match.group(1))
        success_criteria = [line.strip() for line in lines if line.strip()]
    
    return {
        "user_goal": user_goal,
        "explicit_requirements": explicit_requirements,
        "implicit_requirements": implicit_requirements,
        "constraints": constraints,
        "complexity_assessment": complexity_assessment,
        "success_criteria": success_criteria
    }
