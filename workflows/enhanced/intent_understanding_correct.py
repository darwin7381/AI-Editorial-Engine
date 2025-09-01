"""
Correct Intent Understanding Node - 正確的意圖理解節點
專注於深度理解用戶需求，不做策略制定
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

from workflows.enhanced.enhanced_state import EnhancedOverallState

logger = logging.getLogger(__name__)


def intent_understanding(state: EnhancedOverallState, config: RunnableConfig, *, store: BaseStore) -> dict:
    """
    🎯 意圖理解專家：深度理解用戶真正要什麼
    
    【角色定位】
    - 身份：意圖理解專家
    - 專長：深度分析用戶需求和隱含要求
    - 工作流位置：第一節點，為策略制定提供基礎
    - 接手者：策略推理專家會基於我的分析制定執行策略
    
    【核心職責】
    1. 深度理解用戶的真正需求（不只是表面請求）
    2. 拆解需求的各個層面和維度
    3. 識別隱含需求和約束條件
    4. 評估任務的複雜度和領域特性
    5. 為策略制定提供清晰的需求基礎
    
    【後續工作流程】
    - 接下來：Strategic Reasoning 專家會基於我的分析制定執行策略和計劃
    - 然後：執行節點（Google Flow/Editorial Flow）會按策略執行具體操作
    - 接著：Observing 專家會評估執行結果和品質
    - 最後：根據評估決定是否需要進一步行動
    
    【我可以提供的策略建議】
    - 基於需求複雜度建議適合的執行方法
    - 基於領域特性建議可能需要的工具類型
    - 基於約束條件建議執行時的注意事項
    """
    
    # 處理消息格式
    last_message = state["messages"][-1]
    if hasattr(last_message, 'content'):
        user_request = last_message.content
    elif isinstance(last_message, dict):
        user_request = last_message.get('content', str(last_message))
    else:
        user_request = str(last_message)
    
    # 初始化 LLM
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0.1,
        max_retries=2,
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    
    # 建立角色上下文和深度分析提示
    role_context = """
    你是 Enhanced ReAct Workflow 中的「意圖理解專家」。

    【你的身份與職責】
    - 專業的需求分析師，專精於理解複雜用戶需求
    - 你的工作是深度分析用戶請求，理解他們真正要什麼
    - 你不負責制定策略或選擇工具，那是「策略推理專家」的工作
    - 你的分析將成為後續策略制定的重要基礎

    【工作流位置】
    - 當前位置：第一個節點（意圖理解）
    - 前置節點：無（直接接收用戶請求）
    - 後續節點：策略推理專家會基於你的分析制定執行策略
    - 最終目標：為整個工作流提供清晰的需求理解基礎
    """
    
    analysis_prompt = f"""
    {role_context}

    【用戶請求】
    {user_request}

    【請進行深度意圖分析】
    
    **用戶真正的目標**：
    [不只是表面請求，而是用戶的真正目的是什麼？]

    **明確需求拆解**：
    1. [用戶明確提到的具體需求1]
    2. [用戶明確提到的具體需求2]
    3. [用戶明確提到的具體需求3]
    ...

    **隱含需求識別**：
    1. [用戶沒說但必須滿足的需求1]
    2. [用戶沒說但必須滿足的需求2]
    3. [用戶沒說但必須滿足的需求3]
    ...

    **約束條件分析**：
    1. [時間約束]
    2. [格式約束]
    3. [品質約束]
    4. [資源約束]
    ...

    **複雜度評估**：
    [這個任務的複雜度如何？為什麼？涉及哪些技術挑戰？]

    **領域特性**：
    [這個請求屬於什麼領域？有什麼特殊性？]

    **品質期望**：
    [用戶對結果的品質期望是什麼？]

    **成功標準**：
    [什麼情況下用戶會認為任務成功完成？]

    **給後續節點的策略建議**：
    [基於你的分析，給 Strategic Reasoning 專家什麼建議？]

    請專注於深度理解和需求分析，同時為後續節點提供有用的策略建議。
    """
    
    try:
        analysis_result = llm.invoke(analysis_prompt)
        analysis_text = analysis_result.content
        
        # 解析並結構化回應
        parsed_analysis = parse_intent_analysis(analysis_text)
        
        return {
            "user_intent_analysis": {
                "user_goal": parsed_analysis["user_goal"],
                "complexity_assessment": parsed_analysis["complexity_assessment"],
                "domain_characteristics": parsed_analysis["domain_characteristics"],
                "raw_llm_analysis": analysis_text  # 保留完整分析
            },
            "structured_requirements": {
                "explicit_requirements": parsed_analysis["explicit_requirements"],
                "implicit_requirements": parsed_analysis["implicit_requirements"],
                "constraints": parsed_analysis["constraints"],
                "quality_expectations": parsed_analysis["quality_expectations"],
                "success_criteria": parsed_analysis["success_criteria"]
            },
            "analysis_metadata": {
                "analysis_depth": "comprehensive",
                "confidence_level": assess_analysis_confidence(parsed_analysis),
                "handoff_readiness": True,
                "next_node": "strategic_reasoning"
            },
            "original_user_request": user_request
        }
        
    except Exception as e:
        logger.error(f"意圖分析失敗: {e}")
        return {
            "user_intent_analysis": {
                "user_goal": user_request,
                "complexity_assessment": "需要進一步分析",
                "domain_characteristics": "未識別",
                "raw_llm_analysis": f"分析失敗: {str(e)}"
            },
            "structured_requirements": {
                "explicit_requirements": [user_request],
                "implicit_requirements": ["提供準確回答"],
                "constraints": ["無特殊約束"],
                "quality_expectations": ["基本準確性"],
                "success_criteria": ["回答用戶問題"]
            },
            "analysis_metadata": {
                "analysis_depth": "basic",
                "confidence_level": 0.3,
                "handoff_readiness": False,
                "next_node": "strategic_reasoning"
            },
            "original_user_request": user_request,
            "error": str(e)
        }


def parse_intent_analysis(analysis_text: str) -> dict:
    """解析意圖分析結果"""
    import re
    
    result = {
        "user_goal": "",
        "explicit_requirements": [],
        "implicit_requirements": [],
        "constraints": [],
        "complexity_assessment": "",
        "domain_characteristics": "",
        "quality_expectations": [],
        "success_criteria": []
    }
    
    # 提取用戶真正目標
    goal_match = re.search(r'\*\*用戶真正的目標\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', analysis_text, re.DOTALL)
    if goal_match:
        result["user_goal"] = goal_match.group(1).strip()
    
    # 提取明確需求
    explicit_match = re.search(r'\*\*明確需求拆解\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', analysis_text, re.DOTALL)
    if explicit_match:
        requirements = re.findall(r'\d+\.\s*(.+)', explicit_match.group(1))
        result["explicit_requirements"] = [req.strip() for req in requirements]
    
    # 提取隱含需求
    implicit_match = re.search(r'\*\*隱含需求識別\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', analysis_text, re.DOTALL)
    if implicit_match:
        requirements = re.findall(r'\d+\.\s*(.+)', implicit_match.group(1))
        result["implicit_requirements"] = [req.strip() for req in requirements]
    
    # 提取約束條件
    constraints_match = re.search(r'\*\*約束條件分析\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', analysis_text, re.DOTALL)
    if constraints_match:
        constraints = re.findall(r'\d+\.\s*(.+)', constraints_match.group(1))
        result["constraints"] = [constraint.strip() for constraint in constraints]
    
    # 提取複雜度評估
    complexity_match = re.search(r'\*\*複雜度評估\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', analysis_text, re.DOTALL)
    if complexity_match:
        result["complexity_assessment"] = complexity_match.group(1).strip()
    
    # 提取領域特性
    domain_match = re.search(r'\*\*領域特性\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', analysis_text, re.DOTALL)
    if domain_match:
        result["domain_characteristics"] = domain_match.group(1).strip()
    
    # 提取品質期望
    quality_match = re.search(r'\*\*品質期望\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', analysis_text, re.DOTALL)
    if quality_match:
        result["quality_expectations"] = [quality_match.group(1).strip()]
    
    # 提取成功標準
    success_match = re.search(r'\*\*成功標準\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', analysis_text, re.DOTALL)
    if success_match:
        result["success_criteria"] = [success_match.group(1).strip()]
    
    return result


def assess_analysis_confidence(parsed_analysis: dict) -> float:
    """評估分析信心度"""
    confidence = 0.5
    
    # 基於分析完整性
    required_fields = ["user_goal", "explicit_requirements", "implicit_requirements", "complexity_assessment"]
    filled_fields = sum(1 for field in required_fields if parsed_analysis.get(field))
    confidence += (filled_fields / len(required_fields)) * 0.3
    
    # 基於需求數量
    total_requirements = len(parsed_analysis.get("explicit_requirements", [])) + len(parsed_analysis.get("implicit_requirements", []))
    if total_requirements >= 3:
        confidence += 0.2
    
    return min(confidence, 1.0)
