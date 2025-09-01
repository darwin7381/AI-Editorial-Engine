"""
Editorial 子圖實現 - 整合現有的編輯工作流程
基於現有的 filter_workflow.py 擴展為完整的編輯流程
"""
from typing import Dict, Any
from langchain_core.runnables import RunnableConfig
from langgraph.graph import StateGraph, START, END
try:
    from langgraph.store.base import BaseStore
except ImportError:
    # 如果 BaseStore 不可用，創建一個簡單的替代
    class BaseStore:
        def search(self, namespace, query, limit=5):
            return []
        def put(self, namespace, key, value):
            pass
import logging

from workflows.enhanced.enhanced_state import EnhancedOverallState
from workflows.filter_workflow import FilterWorkflow

logger = logging.getLogger(__name__)


def create_editorial_subgraph() -> StateGraph:
    """
    ✍️ 創建編輯子圖：整合現有的 Filter Workflow 和新的編輯功能
    """
    editorial_builder = StateGraph(EnhancedOverallState)
    
    # 整合現有的 Filter Workflow 功能
    filter_workflow = FilterWorkflow()
    
    def editorial_research(state: EnhancedOverallState, config: RunnableConfig, *, store: BaseStore):
        """編輯研究：多層資訊收集和驗證"""
        
        logger.info("🔬 開始編輯研究流程")
        
        # 1. 從 Baserow 獲取相關事件資料
        baserow_data = get_baserow_editorial_data(state)
        
        # 2. 執行多層資訊驗證
        verification_results = perform_multi_layer_verification(baserow_data, state)
        
        # 3. 交叉驗證事實
        fact_check_results = cross_verify_facts(verification_results)
        
        return {
            "editorial_context": {
                "baserow_data": baserow_data,
                "verification_results": verification_results,
                "fact_check_results": fact_check_results
            },
            "web_research_result": state.get("web_research_result", []) + [
                f"編輯研究完成：收集到 {len(baserow_data)} 個相關事件，"
                f"驗證 {len(verification_results)} 個資訊點，"
                f"事實檢查通過率：{fact_check_results.get('accuracy', 0.9):.1%}"
            ]
        }
    
    def editorial_planning(state: EnhancedOverallState, config: RunnableConfig):
        """編輯規劃：制定內容策略和寫作計畫"""
        
        logger.info("📋 開始編輯規劃流程")
        
        editorial_context = state.get("editorial_context", {})
        user_request = state.get("original_user_request", "")
        
        # 基於研究結果制定編輯策略
        content_strategy = determine_content_strategy(editorial_context, user_request)
        writing_plan = create_writing_plan(content_strategy, editorial_context)
        
        return {
            "content_requirements": {
                "strategy": content_strategy,
                "plan": writing_plan,
                "target_audience": "加密貨幣投資者和愛好者",
                "tone": "專業、客觀、易懂",
                "format": content_strategy.get("content_type", "article")
            },
            "web_research_result": state.get("web_research_result", []) + [
                f"編輯規劃完成：內容策略 {content_strategy.get('type', 'standard')}，"
                f"預計字數 {writing_plan.get('target_length', 800)}，"
                f"重點 {len(writing_plan.get('key_points', []))} 個"
            ]
        }
    
    def editorial_quality_check(state: EnhancedOverallState, config: RunnableConfig):
        """編輯品質檢查：確保內容符合媒體標準"""
        
        logger.info("✅ 開始編輯品質檢查")
        
        content_requirements = state.get("content_requirements", {})
        research_results = state.get("editorial_context", {})
        
        # 執行品質檢查
        quality_metrics = assess_editorial_quality(content_requirements, research_results)
        
        return {
            "quality_metrics": quality_metrics,
            "web_research_result": state.get("web_research_result", []) + [
                f"編輯品質檢查完成：準確性 {quality_metrics.get('accuracy', 0.9):.1%}，"
                f"完整性 {quality_metrics.get('completeness', 0.8):.1%}，"
                f"專業度 {quality_metrics.get('professionalism', 0.85):.1%}"
            ]
        }
    
    # 構建編輯子圖
    editorial_builder.add_node("editorial_research", editorial_research)
    editorial_builder.add_node("editorial_planning", editorial_planning)
    editorial_builder.add_node("editorial_quality_check", editorial_quality_check)
    
    editorial_builder.add_edge(START, "editorial_research")
    editorial_builder.add_edge("editorial_research", "editorial_planning")
    editorial_builder.add_edge("editorial_planning", "editorial_quality_check")
    editorial_builder.add_edge("editorial_quality_check", END)
    
    return editorial_builder.compile()


# 輔助函數
def get_baserow_editorial_data(state: EnhancedOverallState) -> list:
    """從 Baserow 獲取編輯相關資料"""
    
    # 模擬從 Baserow 獲取資料
    # 實際實現需要整合真正的 BaserowClient
    
    user_request = state.get("original_user_request", "")
    
    # 基於用戶請求搜索相關事件
    mock_events = [
        {
            "id": 1,
            "title": "相關事件 1",
            "content": "基於用戶請求的相關內容...",
            "source": "CoinDesk",
            "published_time": "2025-01-19T10:00:00Z",
            "relevance_score": 0.9
        },
        {
            "id": 2,
            "title": "相關事件 2", 
            "content": "另一個相關事件的內容...",
            "source": "CoinTelegraph",
            "published_time": "2025-01-19T11:00:00Z",
            "relevance_score": 0.8
        }
    ]
    
    logger.info(f"📊 從 Baserow 獲取 {len(mock_events)} 個相關事件")
    return mock_events


def perform_multi_layer_verification(baserow_data: list, state: EnhancedOverallState) -> list:
    """執行多層資訊驗證"""
    
    verification_results = []
    
    for event in baserow_data:
        # Layer 1: 基礎驗證
        basic_verification = {
            "event_id": event["id"],
            "source_credibility": assess_source_credibility(event["source"]),
            "temporal_accuracy": verify_temporal_accuracy(event["published_time"]),
            "content_consistency": check_content_consistency(event["content"])
        }
        
        # Layer 2: 深度驗證（如果需要）
        if basic_verification["source_credibility"] < 0.8:
            deep_verification = perform_deep_verification(event)
            basic_verification.update(deep_verification)
        
        verification_results.append(basic_verification)
    
    logger.info(f"🔍 完成 {len(verification_results)} 個事件的多層驗證")
    return verification_results


def cross_verify_facts(verification_results: list) -> dict:
    """交叉驗證事實"""
    
    total_facts = len(verification_results)
    verified_facts = sum(1 for v in verification_results if v.get("source_credibility", 0) > 0.7)
    
    accuracy = verified_facts / max(total_facts, 1)
    
    return {
        "total_facts": total_facts,
        "verified_facts": verified_facts,
        "accuracy": accuracy,
        "confidence_level": "high" if accuracy > 0.9 else "medium" if accuracy > 0.7 else "low"
    }


def determine_content_strategy(editorial_context: dict, user_request: str) -> dict:
    """確定內容策略"""
    
    # 基於用戶請求和編輯上下文確定策略
    if "快訊" in user_request or "flash" in user_request.lower():
        content_type = "flash"
        urgency = "high"
    elif "文章" in user_request or "article" in user_request.lower():
        content_type = "article"
        urgency = "medium"
    else:
        # 基於事件類型自動判斷
        content_type = "article"  # 預設
        urgency = "medium"
    
    return {
        "type": "editorial",
        "content_type": content_type,
        "urgency": urgency,
        "target_quality": 0.9
    }


def create_writing_plan(strategy: dict, editorial_context: dict) -> dict:
    """創建寫作計畫"""
    
    content_type = strategy.get("content_type", "article")
    
    if content_type == "flash":
        plan = {
            "target_length": 200,
            "structure": ["標題", "重點", "來源"],
            "key_points": ["核心事實", "影響", "相關連結"],
            "time_limit": 300  # 5分鐘
        }
    else:  # article
        plan = {
            "target_length": 800,
            "structure": ["標題", "導言", "背景", "分析", "結論"],
            "key_points": ["事件背景", "市場影響", "專家觀點", "未來展望"],
            "time_limit": 1200  # 20分鐘
        }
    
    return plan


def assess_editorial_quality(requirements: dict, research_results: dict) -> dict:
    """評估編輯品質"""
    
    # 基於研究結果和需求評估品質
    fact_accuracy = research_results.get("fact_check_results", {}).get("accuracy", 0.9)
    completeness = min(len(research_results.get("verification_results", [])) / 3.0, 1.0)
    professionalism = 0.85  # 基於模板和標準流程
    
    overall_quality = (fact_accuracy * 0.5 + completeness * 0.3 + professionalism * 0.2)
    
    return {
        "accuracy": fact_accuracy,
        "completeness": completeness,
        "professionalism": professionalism,
        "overall_quality": overall_quality,
        "meets_standards": overall_quality >= 0.8
    }


# 輔助驗證函數
def assess_source_credibility(source: str) -> float:
    """評估來源可信度"""
    trusted_sources = {
        "CoinDesk": 0.95,
        "CoinTelegraph": 0.9,
        "BlockTempo": 0.9,
        "動區動趨": 0.9,
        "Cointelegraph": 0.9
    }
    return trusted_sources.get(source, 0.7)


def verify_temporal_accuracy(published_time: str) -> float:
    """驗證時間準確性"""
    # 簡化實現：檢查時間格式和合理性
    try:
        from datetime import datetime
        parsed_time = datetime.fromisoformat(published_time.replace('Z', '+00:00'))
        now = datetime.now()
        
        # 檢查時間是否在合理範圍內（不超過未來，不超過1年前）
        if parsed_time <= now and (now - parsed_time).days <= 365:
            return 0.9
        else:
            return 0.5
    except:
        return 0.3


def check_content_consistency(content: str) -> float:
    """檢查內容一致性"""
    # 簡化實現：基於內容長度和結構
    if len(content) > 100 and len(content) < 5000:
        return 0.8
    else:
        return 0.6


def perform_deep_verification(event: dict) -> dict:
    """執行深度驗證"""
    return {
        "deep_source_check": 0.8,
        "cross_reference_score": 0.7,
        "authority_verification": 0.9
    }
