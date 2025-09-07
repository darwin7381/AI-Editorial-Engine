"""
Enhanced Graph - Enhanced ReAct 主圖實現
基於 ENHANCED_WORKFLOW_ARCHITECTURE.md 的完整設計

實現分離式 ReAct 循環：Intent Understanding → Strategic Reasoning → Acting → Observing
"""
from langgraph.graph import StateGraph, START, END
# 移除所有 checkpointer 相關導入以支持 LangGraph Studio
from langchain_core.runnables import RunnableConfig
from langgraph.store.base import BaseStore
import os
import logging
from datetime import datetime

from workflows.enhanced.enhanced_state import (
    EnhancedOverallState, 
    map_enhanced_to_original_state, 
    map_original_to_enhanced_state
)
from workflows.enhanced.intent_understanding import intent_understanding
from workflows.enhanced.strategic_reasoning import strategic_reasoning, intelligent_action_selector
from workflows.enhanced.intelligent_observing import intelligent_observing, should_continue_enhanced
from workflows.enhanced.google_subgraph import create_google_subgraph
from workflows.enhanced.synthesis_flow import create_synthesis_subgraph

logger = logging.getLogger(__name__)


def enhanced_finalize_answer(state: EnhancedOverallState, config: RunnableConfig, *, store: BaseStore) -> dict:
    """
    Enhanced 最終答案生成：整合所有收集的資訊
    """
    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_core.messages import AIMessage
    
    # 初始化 LLM
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-pro",
        temperature=0,
        max_retries=2,
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    
    # 整合所有資訊來源
    original_request = state.get("original_user_request", "")
    web_results = state.get("web_research_result", [])
    editorial_context = state.get("editorial_context", {})
    completed_tasks = state.get("completed_tasks", [])
    quality_metrics = state.get("quality_metrics", {})
    
    # 構建綜合 prompt
    comprehensive_prompt = f"""
    基於完整的研究和分析結果，為用戶提供高品質的最終答案。

    原始用戶請求：{original_request}

    收集的研究結果：
    {chr(10).join([
        item.get("content", str(item)) if isinstance(item, dict) else str(item) 
        for item in web_results
    ])}

    編輯上下文資訊：
    {editorial_context}

    已完成任務：
    {completed_tasks}

    品質指標：
    {quality_metrics}

    請提供：
    1. 完整且準確的答案
    2. 適當的來源引用
    3. 如果是編輯相關任務，提供專業的編輯建議
    4. 確保內容符合專業媒體標準

    用繁體中文回答，保持專業且易懂的語調。
    """
    
    try:
        response = llm.invoke(comprehensive_prompt)
        
        # 處理來源引用（保持與 Google 格式相容）
        unique_sources = state.get("sources_gathered", [])
        
        return {
            "messages": [AIMessage(content=response.content)],
            "sources_gathered": unique_sources,
            "final_quality_score": quality_metrics.get("overall_quality", 0.8)
        }
        
    except Exception as e:
        logger.error(f"最終答案生成失敗: {e}")
        return {
            "messages": [AIMessage(content=f"抱歉，生成最終答案時發生錯誤：{str(e)}")],
            "sources_gathered": state.get("sources_gathered", [])
        }


def create_enhanced_research_system():
    """
    🚀 創建增強的通用研究系統
    一步到位實現 Enhanced ReAct 架構
    """
    
    # 創建子圖
    google_flow = create_google_subgraph()
    synthesis_flow = create_synthesis_subgraph()
    
    # 創建主圖
    builder = StateGraph(EnhancedOverallState)
    
    # ReAct 主循環節點（分離架構）
    builder.add_node("intent_understanding", intent_understanding)
    builder.add_node("strategic_reasoning", strategic_reasoning)
    builder.add_node("acting", intelligent_action_selector)  # 獨立的 Acting 節點
    builder.add_node("observing", intelligent_observing)
    
    # 各種執行流程
    builder.add_node("google_flow", google_flow)
    builder.add_node("synthesis_flow", synthesis_flow)
    
    # 最終答案生成
    builder.add_node("finalize_answer", enhanced_finalize_answer)
    
    # Enhanced 流程連接
    builder.add_edge(START, "intent_understanding")
    builder.add_edge("intent_understanding", "strategic_reasoning")
    builder.add_edge("strategic_reasoning", "acting")  # Strategic Reasoning → Acting
    
    # 條件路由：從 Acting 到各種執行流程（不包括 finalize_answer）
    builder.add_conditional_edges(
        "acting", 
        lambda state: state.get("next_action", "google_flow"),
        [
            "google_flow", 
            "synthesis_flow"  # 暫時只保留有效的流程
        ]
    )
    
    # 所有行動都導向觀察
    builder.add_edge("google_flow", "observing")
    builder.add_edge("synthesis_flow", "observing")
    
    # 循環控制
    builder.add_conditional_edges(
        "observing", 
        should_continue_enhanced, 
        {
            "strategic_reasoning": "strategic_reasoning",  # 回到策略推理
            "finalize_answer": "finalize_answer"
        }
    )
    
    # 結束
    builder.add_edge("finalize_answer", END)
    
    return builder


def setup_production_system():
    """
    🏭 設置生產級系統
    為了支持 LangGraph Studio，完全不使用任何 checkpointer
    """
    
    # 直接返回基礎圖，不使用任何持久化功能
    return enhanced_graph


# 創建主圖實例（不使用 checkpointer 以支持 LangGraph Studio）
# 強制重新編譯以確保包含所有新的流程
def _create_fresh_graph():
    return create_enhanced_research_system().compile()

enhanced_graph = _create_fresh_graph()


def run_enhanced_research(user_question: str, user_id: str = "default_user"):
    """
    🎯 運行增強研究系統
    """
    try:
        graph = setup_production_system()
    except:
        graph = enhanced_graph
    
    config = {
        "configurable": {
            "thread_id": f"research_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "user_id": user_id,
            "max_iterations": 8
        }
    }
    
    # 執行研究
    initial_state = {
        "messages": [{"role": "user", "content": user_question}],
        "current_strategy": "initial_analysis",
        "information_gaps": [],
        "execution_history": [],
        "search_query": [],
        "web_research_result": [],
        "sources_gathered": [],
        "working_memory": [],
        "priority_information": [],
        "task_list": [],
        "completed_tasks": [],
        "overall_readiness_score": 0.0,
        "execution_count": 0,
        "context_summary": "",
        "semantic_cache": {},
        "knowledge_graph": {},
        "confidence_scores": {},
        "user_satisfaction_likelihood": 0.0,
        "editorial_context": {},
        "content_requirements": {},
        "quality_metrics": {},
        "initial_search_query_count": 3,
        "max_research_loops": 3,
        "research_loop_count": 0,
        "reasoning_model": "gemini-2.5-flash"
    }
    
    try:
        result = graph.invoke(initial_state, config)
        return result
    except Exception as e:
        logger.error(f"Enhanced 研究執行失敗: {e}")
        raise


logger.info("✅ Enhanced Research System 創建完成")
