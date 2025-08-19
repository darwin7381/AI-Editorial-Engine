"""
Agent State Definitions - 按照 Google 標準實現
參考：https://github.com/google-gemini/gemini-fullstack-langgraph-quickstart
"""
from __future__ import annotations
from typing import TypedDict, List, Dict, Any, Optional
from typing_extensions import Annotated
import operator
from langgraph.graph import add_messages

class OverallState(TypedDict):
    """主要狀態 - 使用 operator.add 進行狀態聚合"""
    messages: Annotated[list, add_messages]
    search_query: Annotated[list, operator.add]           # 關鍵：使用 operator.add 累積
    web_research_result: Annotated[list, operator.add]    # 關鍵：累積研究結果
    sources_gathered: Annotated[list, operator.add]       # 關鍵：累積來源
    initial_search_query_count: int
    max_research_loops: int
    research_loop_count: int
    reasoning_model: str

class QueryGenerationState(TypedDict):
    """查詢生成狀態"""
    search_query: List[str]

class ReflectionState(TypedDict):
    """反思狀態"""
    is_sufficient: bool
    knowledge_gap: str
    follow_up_queries: Annotated[list, operator.add]
    research_loop_count: int
    number_of_ran_queries: int

class WebSearchState(TypedDict):
    """網路搜尋狀態"""
    search_query: str
    id: int
