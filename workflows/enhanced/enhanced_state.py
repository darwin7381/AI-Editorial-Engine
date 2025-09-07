"""
Enhanced State Management - 增強狀態管理
基於 ENHANCED_WORKFLOW_ARCHITECTURE.md 的設計實現

包含所有 Google 原有優勢 + Enhanced 新功能
"""
from __future__ import annotations
from typing import TypedDict, List, Dict, Any, Optional
from typing_extensions import Annotated
import operator
from langgraph.graph import add_messages
from datetime import datetime


def working_memory_reducer(existing: list, new: list) -> list:
    """
    基於 Miller's 7±2 原則的有限工作記憶
    維持有限的工作記憶，自動遺忘舊資訊
    """
    combined = existing + new
    if len(combined) > 7:  # Miller's 7±2 rule
        return combined[-7:]
    return combined


def priority_reducer(existing: list, new: list) -> list:
    """
    根據重要性和相關性對資訊排序
    只保留最重要的資訊
    """
    combined = existing + new
    
    # 按優先級排序（假設每個項目都有 priority_score 屬性）
    try:
        sorted_items = sorted(
            combined, 
            key=lambda x: getattr(x, 'priority_score', 0.5) if hasattr(x, 'priority_score') else x.get('priority_score', 0.5), 
            reverse=True
        )
        return sorted_items[:10]  # 只保留前10個最重要的
    except:
        # 如果排序失敗，簡單截取最新的10個
        return combined[-10:] if len(combined) > 10 else combined


def task_list_reducer(existing: list, new: list) -> list:
    """
    任務清單管理：合併任務並去重
    """
    combined = existing + new
    
    # 去重（基於任務ID或內容）
    seen = set()
    unique_tasks = []
    for task in combined:
        task_id = task.get('id') if isinstance(task, dict) else str(task)
        if task_id not in seen:
            seen.add(task_id)
            unique_tasks.append(task)
    
    return unique_tasks


class EnhancedOverallState(TypedDict):
    """
    Enhanced 狀態定義
    完全包含 Google 原有優勢 + Enhanced 新功能
    """
    
    # ===== 保持 Google 原有優勢（完全不變） =====
    messages: Annotated[list, add_messages]
    search_query: Annotated[list, operator.add]
    web_research_result: Annotated[list, operator.add]
    sources_gathered: Annotated[list, operator.add]
    initial_search_query_count: int
    max_research_loops: int
    research_loop_count: int
    reasoning_model: str
    
    # ===== Enhanced 新增字段 =====
    # 用戶意圖理解
    user_intent_analysis: dict
    structured_requirements: dict
    time_context: dict
    preliminary_task_breakdown: dict
    enriched_user_context: dict
    original_user_request: str
    
    # 策略推理
    current_strategy: str
    execution_plan: dict
    information_gaps: list
    next_action: str
    task_list: Annotated[list, task_list_reducer]
    reasoning_context: dict
    
    # 智能記憶管理
    working_memory: Annotated[list, working_memory_reducer]
    priority_information: Annotated[list, priority_reducer]
    context_summary: str
    semantic_cache: dict
    knowledge_graph: dict
    
    # 執行狀態管理
    completed_tasks: list
    overall_readiness_score: float
    execution_count: int
    execution_history: list
    confidence_scores: dict
    user_satisfaction_likelihood: float
    
    # Editorial Engine 特有
    editorial_context: dict
    content_requirements: dict
    quality_metrics: dict


# Google 原有狀態定義（保持完全不變）
class OriginalOverallState(TypedDict):
    """Google 原始狀態定義 - 用於子圖"""
    messages: Annotated[list, add_messages]
    search_query: Annotated[list, operator.add]
    web_research_result: Annotated[list, operator.add]
    sources_gathered: Annotated[list, operator.add]
    initial_search_query_count: int
    max_research_loops: int
    research_loop_count: int
    reasoning_model: str
    strategic_plan: dict  # 新增：傳遞Strategic Reasoning的計劃


class ReflectionState(TypedDict):
    """反思狀態"""
    is_sufficient: bool
    knowledge_gap: str
    follow_up_queries: Annotated[list, operator.add]
    research_loop_count: int
    number_of_ran_queries: int


class QueryGenerationState(TypedDict):
    """查詢生成狀態"""
    search_query: list


class WebSearchState(TypedDict):
    """網路搜尋狀態"""
    search_query: str
    id: int


# 狀態映射函數
def map_enhanced_to_original_state(enhanced_state: EnhancedOverallState) -> OriginalOverallState:
    """將 Enhanced 狀態映射為 Google 原始狀態"""
    return {
        "messages": enhanced_state["messages"],
        "search_query": [],  # 每次進入Google子圖都重置，避免累積
        "web_research_result": [],  # 每次重置，讓Google子圖獨立運作
        "sources_gathered": enhanced_state["sources_gathered"],
        "initial_search_query_count": enhanced_state["initial_search_query_count"],
        "max_research_loops": enhanced_state["max_research_loops"],
        "research_loop_count": enhanced_state["research_loop_count"],
        "reasoning_model": enhanced_state["reasoning_model"],
        "strategic_plan": enhanced_state.get("strategic_plan", {}),  # 傳遞Strategic計劃
    }


def map_original_to_enhanced_state(
    original_state: OriginalOverallState, 
    enhanced_state: EnhancedOverallState
) -> EnhancedOverallState:
    """將 Google 原始狀態結果映射回 Enhanced 狀態"""
    # 只更新必要字段，保持 Enhanced 狀態的累積機制
    enhanced_state.update({
        "messages": original_state["messages"],
        # 不更新 search_query，讓它保持 Enhanced 的累積
        # 不更新 web_research_result，讓它保持 Enhanced 的累積  
        "sources_gathered": original_state["sources_gathered"],
        "research_loop_count": original_state["research_loop_count"],
    })
    
    # Google 的結果會通過 operator.add 自動累積，不需要手動處理
    
    return enhanced_state
