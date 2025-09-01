"""
修正版 Google 子圖 - 不包含 finalize_answer，讓主圖控制結束
"""
import os
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from google.genai import Client

from langgraph.graph import StateGraph, START, END
from langgraph.types import Send
from typing_extensions import Annotated, TypedDict
import operator
from langgraph.graph import add_messages
from pydantic import BaseModel, Field
from datetime import datetime
import logging

# 導入所有 Google 標準組件
from .google_subgraph import (
    Configuration, OverallState, ReflectionState, QueryGenerationState, WebSearchState,
    SearchQueryList, Reflection, get_current_date, get_research_topic,
    resolve_urls, insert_citation_markers, get_citations,
    query_writer_instructions, web_searcher_instructions, reflection_instructions,
    generate_query, continue_to_web_research, web_research, reflection, evaluate_research
)

logger = logging.getLogger(__name__)


def create_google_subgraph_without_finalize() -> StateGraph:
    """
    📦 創建不包含 finalize_answer 的 Google 子圖
    讓主圖控制最終答案生成和結束流程
    """
    google_builder = StateGraph(OverallState, config_schema=Configuration)
    
    # 只添加搜索和反思節點，不包含 finalize_answer
    google_builder.add_node("generate_query", generate_query)
    google_builder.add_node("web_research", web_research)
    google_builder.add_node("reflection", reflection)
    
    # 修改路由邏輯：reflection 完成後直接結束子圖
    def evaluate_research_for_subgraph(state: ReflectionState, config: RunnableConfig):
        """修改版的評估函數：只決定是否繼續搜索，不決定 finalize"""
        configurable = Configuration.from_runnable_config(config)
        max_research_loops = (
            state.get("max_research_loops")
            if state.get("max_research_loops") is not None
            else configurable.max_research_loops
        )
        
        if state["is_sufficient"] or state["research_loop_count"] >= max_research_loops:
            return END  # 直接結束子圖，讓主圖接管
        else:
            return [
                Send(
                    "web_research",
                    {
                        "search_query": follow_up_query,
                        "id": state["number_of_ran_queries"] + int(idx),
                    },
                )
                for idx, follow_up_query in enumerate(state["follow_up_queries"])
            ]
    
    # 設置邊連接
    google_builder.add_edge(START, "generate_query")
    google_builder.add_conditional_edges(
        "generate_query", 
        continue_to_web_research, 
        ["web_research"]
    )
    google_builder.add_edge("web_research", "reflection")
    google_builder.add_conditional_edges(
        "reflection", 
        evaluate_research_for_subgraph, 
        ["web_research", END]  # 直接到 END，不經過 finalize_answer
    )
    
    return google_builder.compile()


logger.info("✅ 修正版 Google 子圖（無 finalize_answer）創建完成")
