"""
Enhanced Intent Understanding Node - 增強型用戶意圖理解節點
基於 LLM 的深度智能分析，支持複雜多層次任務理解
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
import json

from workflows.enhanced.enhanced_state import EnhancedOverallState

logger = logging.getLogger(__name__)


def parse_analysis_response(analysis_text: str) -> dict:
    """解析 LLM 分析回應並結構化"""
    import re
    
    result = {
        "user_goal": "",
        "intent_categories": [],
        "complexity_assessment": "",
        "explicit_requirements": [],
        "implicit_requirements": [],
        "quality_expectations": ["準確性", "完整性"],
        "output_format_preferences": ["結構化列表"],
        "task_hierarchy": [],
        "critical_path": [],
        "parallel_opportunities": [],
        "domain_context": "",
        "temporal_constraints": [],
        "resource_requirements": [],
        "potential_challenges": [],
        "recommended_approach": "",
        "alternative_approaches": [],
        "risk_factors": []
    }
    
    # 提取最終目標
    goal_match = re.search(r'\*\*最終目標\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', analysis_text, re.DOTALL)
    if goal_match:
        result["user_goal"] = goal_match.group(1).strip()
    
    # 提取複雜度評估
    complexity_match = re.search(r'\*\*複雜度評估\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', analysis_text, re.DOTALL)
    if complexity_match:
        result["complexity_assessment"] = complexity_match.group(1).strip()
    
    # 提取明確需求
    explicit_match = re.search(r'\*\*明確需求\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', analysis_text, re.DOTALL)
    if explicit_match:
        requirements = re.findall(r'\d+\.\s*(.+)', explicit_match.group(1))
        result["explicit_requirements"] = [req.strip() for req in requirements]
    
    # 提取隱含需求
    implicit_match = re.search(r'\*\*隱含需求\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', analysis_text, re.DOTALL)
    if implicit_match:
        requirements = re.findall(r'\d+\.\s*(.+)', implicit_match.group(1))
        result["implicit_requirements"] = [req.strip() for req in requirements]
    
    # 提取任務分解
    tasks_match = re.search(r'\*\*任務分解\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', analysis_text, re.DOTALL)
    if tasks_match:
        task_lines = re.findall(r'\d+\.\s*任務\d*[：:]?\s*(.+)', tasks_match.group(1))
        for i, task_line in enumerate(task_lines):
            # 解析任務詳情
            priority_match = re.search(r'優先級[：:]?\s*(\d+)', task_line)
            complexity_match = re.search(r'複雜度[：:]?\s*(\d+)', task_line)
            tools_match = re.search(r'需要工具[：:]?\s*\[(.+?)\]', task_line)
            
            task_desc = re.sub(r'\s*\([^)]*\)\s*$', '', task_line).strip()
            
            task = {
                "id": f"task_{i+1}",
                "description": task_desc,
                "type": "analysis",
                "dependencies": [],
                "priority": int(priority_match.group(1)) if priority_match else 5,
                "complexity": int(complexity_match.group(1)) if complexity_match else 5,
                "estimated_time": "未知",
                "required_tools": tools_match.group(1).split(',') if tools_match else ["llm"],
                "success_criteria": ["完成任務描述"]
            }
            result["task_hierarchy"].append(task)
            result["critical_path"].append(task["id"])
    
    # 提取領域上下文
    domain_match = re.search(r'\*\*領域上下文\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', analysis_text, re.DOTALL)
    if domain_match:
        result["domain_context"] = domain_match.group(1).strip()
    
    # 提取推薦方法
    approach_match = re.search(r'\*\*推薦方法\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', analysis_text, re.DOTALL)
    if approach_match:
        result["recommended_approach"] = approach_match.group(1).strip()
    
    # 提取潛在挑戰
    challenges_match = re.search(r'\*\*潛在挑戰\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', analysis_text, re.DOTALL)
    if challenges_match:
        challenges = re.findall(r'\d+\.\s*(.+)', challenges_match.group(1))
        result["potential_challenges"] = [challenge.strip() for challenge in challenges]
    
    # 提取風險因素
    risks_match = re.search(r'\*\*風險因素\*\*[：:]\s*(.+?)(?=\n\*\*|\n\n|$)', analysis_text, re.DOTALL)
    if risks_match:
        risks = re.findall(r'\d+\.\s*(.+)', risks_match.group(1))
        result["risk_factors"] = [risk.strip() for risk in risks]
    
    # 設置意圖類別
    if "新聞" in result["user_goal"] or "資訊" in result["user_goal"]:
        result["intent_categories"] = ["information_gathering", "content_curation"]
    else:
        result["intent_categories"] = ["general_request"]
    
    return result


class TaskNode(BaseModel):
    """任務節點結構"""
    id: str = Field(description="任務唯一標識")
    description: str = Field(description="任務描述")
    type: str = Field(description="任務類型")
    dependencies: List[str] = Field(default=[], description="依賴的任務ID列表")
    priority: int = Field(description="優先級 1-10")
    complexity: int = Field(description="複雜度 1-10")
    estimated_time: str = Field(description="預估執行時間")
    required_tools: List[str] = Field(description="需要的工具列表")
    success_criteria: List[str] = Field(description="成功標準")


class IntentAnalysisOutput(BaseModel):
    """意圖分析結構化輸出"""
    # 核心理解
    user_goal: str = Field(description="用戶的最終目標")
    intent_categories: List[str] = Field(description="意圖類別列表")
    complexity_assessment: str = Field(description="複雜度評估描述")
    
    # 需求分析
    explicit_requirements: List[str] = Field(description="明確提到的需求")
    implicit_requirements: List[str] = Field(description="隱含的需求")
    quality_expectations: List[str] = Field(description="品質期望")
    output_format_preferences: List[str] = Field(description="輸出格式偏好")
    
    # 任務分解
    task_hierarchy: List[TaskNode] = Field(description="分層任務結構")
    critical_path: List[str] = Field(description="關鍵路徑任務ID")
    parallel_opportunities: List[List[str]] = Field(description="可並行執行的任務組")
    
    # 上下文理解
    domain_context: str = Field(description="領域上下文")
    temporal_constraints: List[str] = Field(description="時間約束")
    resource_requirements: List[str] = Field(description="資源需求")
    potential_challenges: List[str] = Field(description="潛在挑戰")
    
    # 策略指導
    recommended_approach: str = Field(description="推薦的執行方法")
    alternative_approaches: List[str] = Field(description="替代方法")
    risk_factors: List[str] = Field(description="風險因素")


def intent_understanding(state: EnhancedOverallState, config: RunnableConfig, *, store: BaseStore) -> dict:
    """
    🎯 增強型用戶意圖理解節點：深度智能分析用戶真正需求
    
    職責：
    1. 深度理解用戶的最終目標和多層次需求
    2. 智能分解複雜任務為可執行的子任務
    3. 識別任務依賴關係和執行順序
    4. 評估資源需求和潛在挑戰
    5. 提供策略性執行建議
    """
    
    # 處理不同的消息格式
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
    
    # 使用 LLM 進行深度分析
    analysis_prompt = f"""
    作為一個專業的任務分析專家，請深度分析以下用戶請求。

    用戶請求：{user_request}

    請按以下格式提供分析：

    **最終目標**：[用戶的最終目標是什麼？]

    **複雜度評估**：[這是一個簡單/中等/複雜的任務，因為...]

    **明確需求**：
    1. [用戶明確提到的需求1]
    2. [用戶明確提到的需求2]
    ...

    **隱含需求**：
    1. [隱含的需求1]
    2. [隱含的需求2]
    ...

    **任務分解**：
    1. 任務1：[描述] (優先級：X/10, 複雜度：Y/10, 需要工具：[工具列表])
    2. 任務2：[描述] (優先級：X/10, 複雜度：Y/10, 需要工具：[工具列表])
    ...

    **領域上下文**：[這個請求屬於什麼領域？]

    **推薦方法**：[最佳執行策略是什麼？]

    **潛在挑戰**：
    1. [挑戰1]
    2. [挑戰2]
    ...

    **風險因素**：
    1. [風險1]
    2. [風險2]
    ...

    請提供詳細且實用的分析，特別注重任務分解的準確性。
    """
    
    try:
        analysis_result = llm.invoke(analysis_prompt)
        analysis_text = analysis_result.content
        
        # 解析 LLM 回應並結構化
        result_dict = parse_analysis_response(analysis_text)
        
        return {
            "user_intent_analysis": {
                "user_goal": result_dict["user_goal"],
                "intent_categories": result_dict["intent_categories"],
                "complexity_assessment": result_dict["complexity_assessment"],
                "llm_analysis": f"目標: {result_dict['user_goal']}, 複雜度: {result_dict['complexity_assessment']}"
            },
            "structured_requirements": {
                "explicit_requirements": result_dict["explicit_requirements"],
                "implicit_requirements": result_dict["implicit_requirements"],
                "quality_expectations": result_dict["quality_expectations"],
                "output_format_preferences": result_dict["output_format_preferences"]
            },
            "preliminary_task_breakdown": {
                "task_hierarchy": result_dict["task_hierarchy"],
                "critical_path": result_dict["critical_path"],
                "parallel_opportunities": result_dict["parallel_opportunities"],
                "total_tasks": len(result_dict["task_hierarchy"])
            },
            "enriched_user_context": {
                "domain_context": result_dict["domain_context"],
                "temporal_constraints": result_dict["temporal_constraints"],
                "resource_requirements": result_dict["resource_requirements"],
                "potential_challenges": result_dict["potential_challenges"],
                "recommended_approach": result_dict["recommended_approach"],
                "alternative_approaches": result_dict["alternative_approaches"],
                "risk_factors": result_dict["risk_factors"]
            },
            "original_user_request": user_request
        }
        
    except Exception as e:
        logger.error(f"Enhanced intent understanding failed: {e}")
        # 提供基本的後備分析
        return {
            "user_intent_analysis": {
                "user_goal": user_request,
                "intent_categories": ["general_request"],
                "complexity_assessment": "需要進一步分析",
                "llm_analysis": f"分析失敗，原始請求：{user_request}"
            },
            "structured_requirements": {
                "explicit_requirements": [user_request],
                "implicit_requirements": ["提供準確信息"],
                "quality_expectations": ["準確性", "完整性"],
                "output_format_preferences": ["結構化回應"]
            },
            "preliminary_task_breakdown": {
                "task_hierarchy": [{
                    "id": "fallback_task",
                    "description": user_request,
                    "type": "general",
                    "dependencies": [],
                    "priority": 5,
                    "complexity": 5,
                    "estimated_time": "未知",
                    "required_tools": ["llm"],
                    "success_criteria": ["回應用戶請求"]
                }],
                "critical_path": ["fallback_task"],
                "parallel_opportunities": [],
                "total_tasks": 1
            },
            "enriched_user_context": {
                "domain_context": "通用",
                "temporal_constraints": [],
                "resource_requirements": ["LLM推理能力"],
                "potential_challenges": ["分析複雜度"],
                "recommended_approach": "逐步處理",
                "alternative_approaches": ["簡化處理"],
                "risk_factors": ["理解偏差"]
            },
            "original_user_request": user_request,
            "error": str(e)
        }