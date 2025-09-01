"""
Enhanced ReAct Agent - 主入口文件
一步到位實現 Enhanced ReAct Workflow

包含：
1. 100% Google 標準功能（真正的 Gemini API + Google Search + Grounding）
2. Enhanced ReAct 循環架構
3. 智能工具選擇和記憶管理
4. 與現有 Editorial Engine 的完美整合
"""
from workflows.enhanced.enhanced_graph import (
    create_enhanced_research_system, 
    setup_production_system,
    run_enhanced_research,
    enhanced_graph
)
from workflows.enhanced.enhanced_state import EnhancedOverallState
from workflows.enhanced.google_subgraph import create_google_subgraph
from workflows.enhanced.editorial_subgraph import create_editorial_subgraph

import logging

logger = logging.getLogger(__name__)

# 主圖實例（為了支持 LangGraph Studio，直接使用基礎配置）
graph = enhanced_graph
logger.info("✅ Enhanced ReAct Agent 已啟動（支持 LangGraph Studio）")

# 導出主要接口
__all__ = [
    "graph",
    "enhanced_graph", 
    "create_enhanced_research_system",
    "run_enhanced_research",
    "EnhancedOverallState",
    "create_google_subgraph",
    "create_editorial_subgraph"
]
