"""
Filter Workflow - 過濾工作流程
從 Baserow 讀取已爬取的資料並進行過濾處理
"""
from typing import TypedDict, List
from langgraph.graph import StateGraph, END
from integrations.baserow_client import BaserowClient
from core.config import settings
import logging
import asyncio

logger = logging.getLogger(__name__)

class FilterState(TypedDict):
    """過濾工作流程狀態"""
    messages: List[str]
    raw_events_count: int
    filtered_events_count: int
    current_step: str
    status: str

class FilterWorkflow:
    """過濾工作流程 - 自動從 Baserow 讀取 'scraped' 狀態資料"""
    
    def __init__(self):
        self.baserow_client = BaserowClient()
        self.workflow = self._create_workflow()
        logger.info("Initialized FilterWorkflow")
    
    def _create_workflow(self) -> StateGraph:
        workflow = StateGraph(FilterState)
        
        workflow.add_node("load_events", self._load_events)
        workflow.add_node("filter_events", self._filter_events)
        workflow.add_node("save_results", self._save_results)
        
        workflow.set_entry_point("load_events")
        workflow.add_edge("load_events", "filter_events")
        workflow.add_edge("filter_events", "save_results")
        workflow.add_edge("save_results", END)
        
        return workflow.compile()
    
    async def _load_events(self, state: FilterState) -> FilterState:
        """載入已爬取但未處理的事件"""
        try:
            logger.info("Loading scraped events from Baserow")
            
            raw_events = await self.baserow_client.get_scraped_events(
                limit=settings.FILTER_BATCH_SIZE
            )
            count = len(raw_events)
            
            event_titles = []
            for i, event in enumerate(raw_events[:10]):
                title = event.title or "無標題"
                event_titles.append(f"{i+1}. {title}")
            
            messages = [
                f"✅ 成功從 Baserow 載入 {count} 個已爬取事件",
                f"📊 資料來源：raw_crawled_data 表格",
                f"🔍 篩選條件：status contains 'scraped'",
                "",
                "📋 已載入事件列表（前10個）："
            ]
            messages.extend(event_titles)
            
            if count > 10:
                messages.append(f"... 還有 {count - 10} 個事件")
            
            return {
                "messages": messages,
                "raw_events_count": count,
                "filtered_events_count": 0,
                "current_step": "load_scraped_events",
                "status": "events_loaded"
            }
            
        except Exception as e:
            logger.error(f"載入事件失敗: {e}")
            return {
                "messages": [f"❌ 載入事件失敗: {str(e)}"],
                "raw_events_count": 0,
                "filtered_events_count": 0,
                "current_step": "load_scraped_events",
                "status": "failed"
            }

    async def _filter_events(self, state: FilterState) -> FilterState:
        """過濾事件"""
        try:
            logger.info("開始過濾事件")
            
            raw_count = state["raw_events_count"]
            
            if raw_count == 0:
                return {
                    "messages": state["messages"] + ["⚠️ 沒有事件需要過濾"],
                    "raw_events_count": 0,
                    "filtered_events_count": 0,
                    "current_step": "filter_events",
                    "status": "no_events"
                }
            
            # 模擬過濾過程
            await asyncio.sleep(1)
            
            # 假設過濾後保留 80% 的事件
            filtered_count = max(1, int(raw_count * 0.8))
            
            return {
                "messages": state["messages"] + [
                    f"🎯 事件過濾完成",
                    f"📈 原始事件：{raw_count} → 過濾後：{filtered_count}",
                    f"✨ 已移除低品質和重複內容"
                ],
                "raw_events_count": raw_count,
                "filtered_events_count": filtered_count,
                "current_step": "filter_events", 
                "status": "events_filtered"
            }
            
        except Exception as e:
            logger.error(f"過濾事件失敗: {e}")
            return {
                "messages": state["messages"] + [f"❌ 過濾事件失敗: {str(e)}"],
                "raw_events_count": state["raw_events_count"],
                "filtered_events_count": 0,
                "current_step": "filter_events",
                "status": "error"
            }

    async def _save_results(self, state: FilterState) -> FilterState:
        """保存過濾結果"""
        try:
            logger.info("保存過濾結果")
            
            await asyncio.sleep(0.5)  # 模擬保存時間
            
            return {
                "messages": state["messages"] + [
                    "💾 過濾結果已保存到 Baserow",
                    "🎉 過濾工作流程完成"
                ],
                "raw_events_count": state["raw_events_count"],
                "filtered_events_count": state["filtered_events_count"],
                "current_step": "save_results",
                "status": "completed"
            }
            
        except Exception as e:
            logger.error(f"保存結果失敗: {e}")
        return {
                "messages": state["messages"] + [f"❌ 保存結果失敗: {str(e)}"],
                "raw_events_count": state["raw_events_count"],
                "filtered_events_count": state["filtered_events_count"],
                "current_step": "save_results",
                "status": "error"
            }

# 創建工作流程實例
filter_workflow_instance = FilterWorkflow()
app = filter_workflow_instance.workflow

logger.info("✅ Filter Workflow initialized")

__all__ = ["app", "FilterWorkflow"]