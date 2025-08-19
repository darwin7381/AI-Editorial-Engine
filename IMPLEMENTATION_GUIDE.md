# 🚀 AI Editorial Engine 實施指南

## 📋 **快速開始檢查清單**

### ✅ **前置條件**
- [ ] Python 3.12+ 已安裝
- [ ] uv 套件管理器已安裝
- [ ] 可存取 Baserow API
- [ ] OpenAI/Anthropic API keys 已準備
- [ ] WordPress/StrAPI 存取權限已配置

### ✅ **環境設置**
```bash
# 1. 進入專案目錄
cd ai-editorial-engine

# 2. 初始化 uv 專案
uv init --python 3.12

# 3. 安裝核心依賴
uv add langchain langgraph langserve langsmith
uv add fastapi uvicorn pydantic
uv add httpx requests aiohttp
uv add pytest pytest-asyncio

# 4. 開發依賴
uv add --dev black isort flake8 mypy
uv add --dev pytest-cov pytest-mock

# 5. 創建環境變數文件
cp .env.example .env
```

## 🔧 **核心模組實施**

### 1. 配置管理 (`src/ai_editorial_engine/core/config.py`)

```python
from pydantic_settings import BaseSettings
from typing import Optional, List
import os

class Settings(BaseSettings):
    # 基礎配置
    APP_NAME: str = "AI Editorial Engine"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    
    # API 配置
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_PREFIX: str = "/api/v1"
    
    # LLM 提供商配置
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    
    # Baserow 配置
    BASEROW_API_URL: str
    BASEROW_API_TOKEN: str
    
    # WordPress 配置
    WORDPRESS_API_URL: str
    WORDPRESS_USERNAME: str
    WORDPRESS_APP_PASSWORD: str
    
    # StrAPI 配置
    STRAPI_API_URL: str
    STRAPI_API_TOKEN: str
    
    # LangSmith 配置
    LANGCHAIN_TRACING_V2: bool = True
    LANGCHAIN_API_KEY: Optional[str] = None
    LANGCHAIN_PROJECT: str = "kripto-saat-editorial"
    
    # 工作流程配置
    FILTER_BATCH_SIZE: int = 50
    MAX_PROCESSING_TIME: int = 600  # 10 minutes
    QUALITY_THRESHOLD: float = 0.8
    
    class Config:
        env_file = ".env"
        case_sensitive = True

# 全域設定實例
settings = Settings()
```

### 2. 基礎資料模型 (`src/ai_editorial_engine/models/`)

```python
# models/event.py
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum

class EventCategory(str, Enum):
    DEFI = "defi"
    NFT = "nft"
    BITCOIN = "bitcoin"
    ETHEREUM = "ethereum"
    REGULATION = "regulation"
    MARKET = "market"
    TECHNOLOGY = "technology"

class EventPriority(int, Enum):
    LOW = 1
    MEDIUM = 5
    HIGH = 8
    URGENT = 10

class RawEvent(BaseModel):
    id: int
    title: str
    content: str
    source: str
    url: str
    published_time: datetime
    crawled_time: datetime
    content_hash: str
    category: Optional[EventCategory] = None
    
class AggregatedEvent(BaseModel):
    id: Optional[int] = None
    title: str
    summary: str
    sources: List[RawEvent]
    category: EventCategory
    priority: EventPriority
    created_at: datetime = Field(default_factory=datetime.now)
    
class FilteredEvent(BaseModel):
    event: AggregatedEvent
    filter_reason: str
    content_strategy: str  # 'flash_only', 'article_only', 'both', 'skip'
    urgency_score: float
    relevance_score: float
    
# models/content.py
class ContentType(str, Enum):
    FLASH = "flash"
    ARTICLE = "article"

class ContentStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    REVIEW = "review"
    APPROVED = "approved"
    PUBLISHED = "published"
    REJECTED = "rejected"

class GeneratedContent(BaseModel):
    id: Optional[int] = None
    source_event_id: int
    content_type: ContentType
    title: str
    content: str
    summary: Optional[str] = None
    cover_image_url: Optional[str] = None
    seo_metadata: Dict[str, Any] = Field(default_factory=dict)
    quality_score: float
    status: ContentStatus = ContentStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
```

### 3. Baserow 整合客戶端 (`src/ai_editorial_engine/integrations/baserow_client.py`)

```python
import httpx
from typing import List, Dict, Optional, Any
from ..core.config import settings
from ..models.event import RawEvent, AggregatedEvent
import logging

logger = logging.getLogger(__name__)

class BaserowClient:
    def __init__(self):
        self.base_url = settings.BASEROW_API_URL.rstrip('/')
        self.headers = {
            'Authorization': f'Token {settings.BASEROW_API_TOKEN}',
            'Content-Type': 'application/json'
        }
        self.client = httpx.AsyncClient(
            headers=self.headers,
            timeout=30.0
        )
    
    async def get_pending_events(self, limit: int = 50) -> List[RawEvent]:
        """獲取待處理的原始事件"""
        try:
            url = f"{self.base_url}/api/database/rows/table/raw_content/"
            params = {
                'filter__processing_status__equal': 'pending',
                'size': limit,
                'order_by': '-created_at'
            }
            
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            events = []
            
            for row in data.get('results', []):
                event = RawEvent(
                    id=row['id'],
                    title=row['title'],
                    content=row['content'],
                    source=row['source'],
                    url=row['url'],
                    published_time=row['published_time'],
                    crawled_time=row['crawled_time'],
                    content_hash=row['content_hash']
                )
                events.append(event)
            
            logger.info(f"Retrieved {len(events)} pending events from Baserow")
            return events
            
        except Exception as e:
            logger.error(f"Failed to get pending events: {e}")
            raise
    
    async def update_processing_status(
        self, 
        event_id: int, 
        status: str, 
        notes: Optional[str] = None
    ) -> bool:
        """更新事件處理狀態"""
        try:
            url = f"{self.base_url}/api/database/rows/table/raw_content/{event_id}/"
            data = {
                'processing_status': status,
                'updated_at': datetime.now().isoformat()
            }
            if notes:
                data['processing_notes'] = notes
            
            response = await self.client.patch(url, json=data)
            response.raise_for_status()
            
            logger.info(f"Updated event {event_id} status to {status}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update event {event_id} status: {e}")
            return False
    
    async def save_aggregated_event(self, event: AggregatedEvent) -> Optional[int]:
        """保存聚合後的事件"""
        try:
            url = f"{self.base_url}/api/database/rows/table/aggregated_events/"
            data = {
                'title': event.title,
                'summary': event.summary,
                'category': event.category.value,
                'priority': event.priority.value,
                'source_count': len(event.sources),
                'source_ids': [s.id for s in event.sources],
                'created_at': event.created_at.isoformat()
            }
            
            response = await self.client.post(url, json=data)
            response.raise_for_status()
            
            result = response.json()
            event_id = result['id']
            
            logger.info(f"Saved aggregated event with ID {event_id}")
            return event_id
            
        except Exception as e:
            logger.error(f"Failed to save aggregated event: {e}")
            return None
    
    async def close(self):
        """關閉客戶端連接"""
        await self.client.aclose()
```

## 🔄 **工作流程實施**

### 1. 過濾工作流程 (`src/ai_editorial_engine/workflows/filter_workflow.py`)

```python
from typing import TypedDict, List, Annotated
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from ..models.event import RawEvent, AggregatedEvent, FilteredEvent
from ..agents.filter_agent import FilterAgent
from ..integrations.baserow_client import BaserowClient
import logging

logger = logging.getLogger(__name__)

class FilterState(TypedDict):
    raw_events: List[RawEvent]
    aggregated_events: List[AggregatedEvent] 
    filtered_events: List[FilteredEvent]
    processing_status: str
    error_message: str
    messages: Annotated[list, add_messages]

class FilterWorkflow:
    def __init__(self):
        self.filter_agent = FilterAgent()
        self.baserow_client = BaserowClient()
        self.workflow = self._create_workflow()
    
    def _create_workflow(self) -> StateGraph:
        """創建過濾工作流程圖"""
        workflow = StateGraph(FilterState)
        
        # 添加節點
        workflow.add_node("load_events", self._load_events)
        workflow.add_node("aggregate_events", self._aggregate_events)
        workflow.add_node("apply_filters", self._apply_filters)
        workflow.add_node("decide_strategy", self._decide_strategy)
        workflow.add_node("save_results", self._save_results)
        workflow.add_node("handle_error", self._handle_error)
        
        # 設定流程
        workflow.set_entry_point("load_events")
        
        # 條件分支
        workflow.add_conditional_edges(
            "load_events",
            self._check_events_loaded,
            {
                "continue": "aggregate_events",
                "error": "handle_error",
                "empty": END
            }
        )
        
        workflow.add_edge("aggregate_events", "apply_filters")
        workflow.add_edge("apply_filters", "decide_strategy")
        workflow.add_edge("decide_strategy", "save_results")
        workflow.add_edge("save_results", END)
        workflow.add_edge("handle_error", END)
        
        return workflow.compile()
    
    async def _load_events(self, state: FilterState) -> FilterState:
        """載入待處理的事件"""
        try:
            logger.info("Loading pending events from Baserow")
            raw_events = await self.baserow_client.get_pending_events()
            
            state["raw_events"] = raw_events
            state["processing_status"] = "events_loaded"
            state["messages"].append({
                "type": "info",
                "content": f"Loaded {len(raw_events)} events"
            })
            
            return state
            
        except Exception as e:
            logger.error(f"Failed to load events: {e}")
            state["processing_status"] = "error"
            state["error_message"] = str(e)
            return state
    
    async def _aggregate_events(self, state: FilterState) -> FilterState:
        """聚合相似的事件"""
        try:
            logger.info("Aggregating similar events")
            raw_events = state["raw_events"]
            
            # 使用 AI 代理進行事件聚合
            aggregated_events = await self.filter_agent.aggregate_events(raw_events)
            
            state["aggregated_events"] = aggregated_events
            state["processing_status"] = "events_aggregated"
            state["messages"].append({
                "type": "info", 
                "content": f"Aggregated into {len(aggregated_events)} event groups"
            })
            
            return state
            
        except Exception as e:
            logger.error(f"Failed to aggregate events: {e}")
            state["processing_status"] = "error"
            state["error_message"] = str(e)
            return state
    
    async def _apply_filters(self, state: FilterState) -> FilterState:
        """應用內容篩選規則"""
        try:
            logger.info("Applying content filters")
            aggregated_events = state["aggregated_events"]
            
            # 使用 AI 代理進行內容篩選
            filtered_events = await self.filter_agent.apply_filters(aggregated_events)
            
            state["filtered_events"] = filtered_events
            state["processing_status"] = "events_filtered"
            state["messages"].append({
                "type": "info",
                "content": f"Filtered to {len(filtered_events)} relevant events"
            })
            
            return state
            
        except Exception as e:
            logger.error(f"Failed to apply filters: {e}")
            state["processing_status"] = "error"
            state["error_message"] = str(e)
            return state
    
    async def _decide_strategy(self, state: FilterState) -> FilterState:
        """決定內容策略"""
        try:
            logger.info("Deciding content strategy")
            filtered_events = state["filtered_events"]
            
            # 為每個事件決定內容策略
            for event in filtered_events:
                strategy = await self.filter_agent.decide_content_strategy(event)
                event.content_strategy = strategy
            
            state["processing_status"] = "strategy_decided"
            state["messages"].append({
                "type": "info",
                "content": "Content strategy decided for all events"
            })
            
            return state
            
        except Exception as e:
            logger.error(f"Failed to decide strategy: {e}")
            state["processing_status"] = "error"
            state["error_message"] = str(e)
            return state
    
    async def _save_results(self, state: FilterState) -> FilterState:
        """保存處理結果"""
        try:
            logger.info("Saving processing results")
            filtered_events = state["filtered_events"]
            
            # 保存結果到 Baserow
            saved_count = 0
            for event in filtered_events:
                event_id = await self.baserow_client.save_aggregated_event(event.event)
                if event_id:
                    saved_count += 1
            
            state["processing_status"] = "completed"
            state["messages"].append({
                "type": "success",
                "content": f"Successfully saved {saved_count} events"
            })
            
            return state
            
        except Exception as e:
            logger.error(f"Failed to save results: {e}")
            state["processing_status"] = "error"
            state["error_message"] = str(e)
            return state
    
    def _check_events_loaded(self, state: FilterState) -> str:
        """檢查事件是否成功載入"""
        if state["processing_status"] == "error":
            return "error"
        elif not state.get("raw_events"):
            return "empty"
        else:
            return "continue"
    
    async def _handle_error(self, state: FilterState) -> FilterState:
        """處理錯誤情況"""
        logger.error(f"Workflow error: {state.get('error_message', 'Unknown error')}")
        state["messages"].append({
            "type": "error",
            "content": state.get("error_message", "Unknown error occurred")
        })
        return state
    
    async def process(self, initial_state: FilterState = None) -> FilterState:
        """執行過濾工作流程"""
        if initial_state is None:
            initial_state = {
                "raw_events": [],
                "aggregated_events": [],
                "filtered_events": [],
                "processing_status": "starting",
                "error_message": "",
                "messages": []
            }
        
        try:
            result = await self.workflow.ainvoke(initial_state)
            return result
        finally:
            await self.baserow_client.close()
```

### 2. AI 代理實施 (`src/ai_editorial_engine/agents/filter_agent.py`)

```python
from typing import List
from langchain.chat_models import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.schema import HumanMessage, SystemMessage
from ..models.event import RawEvent, AggregatedEvent, FilteredEvent, EventCategory, EventPriority
from ..core.config import settings
import logging

logger = logging.getLogger(__name__)

class FilterAgent:
    def __init__(self):
        self.llm = ChatOpenAI(
            model="gpt-4-turbo-preview",
            temperature=0.1,
            api_key=settings.OPENAI_API_KEY
        )
        
        # 事件聚合提示模板
        self.aggregation_prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content="""
你是一個專業的新聞編輯，負責將相似的新聞事件聚合在一起。

任務：
1. 分析提供的新聞事件
2. 識別相似或相關的事件
3. 將它們聚合成邏輯群組
4. 為每個群組生成統一的標題和摘要

標準：
- 相同主題的事件應該聚合
- 時間相近的相關事件可以聚合
- 保持事件的核心信息完整
- 生成吸引人且準確的標題
            """),
            HumanMessage(content="請聚合以下事件：\n\n{events}")
        ])
        
        # 內容篩選提示模板
        self.filtering_prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content="""
你是 Kripto Saat 的資深編輯，負責篩選值得報導的加密貨幣新聞。

篩選標準：
1. 新聞價值：是否對讀者有價值
2. 時效性：是否是最新或重要的發展
3. 相關性：是否與加密貨幣/區塊鏈相關
4. 影響力：是否會影響市場或行業
5. 獨特性：是否有獨特的角度或信息

對於每個事件，請評估：
- 優先級（1-10）
- 緊急度（1-10）
- 相關度（1-10）
- 篩選理由
            """),
            HumanMessage(content="請篩選以下聚合事件：\n\n{events}")
        ])
        
        # 內容策略提示模板
        self.strategy_prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content="""
你是內容策略專家，需要決定每個新聞事件的處理方式。

策略選項：
1. flash_only - 僅發布快訊（突發新聞、簡單更新）
2. article_only - 僅發布文章（深度分析、複雜話題）
3. both - 同時發布快訊和文章（重大新聞）
4. skip - 跳過（價值不足或重複內容）

決策因素：
- 事件重要性和複雜性
- 是否需要深度分析
- 時效性要求
- 目標受眾興趣
            """),
            HumanMessage(content="請為以下事件決定內容策略：\n\n{event}")
        ])
    
    async def aggregate_events(self, raw_events: List[RawEvent]) -> List[AggregatedEvent]:
        """聚合相似的事件"""
        try:
            # 準備事件數據用於 LLM 分析
            events_text = self._format_events_for_llm(raw_events)
            
            # 調用 LLM 進行事件聚合
            response = await self.llm.ainvoke(
                self.aggregation_prompt.format(events=events_text)
            )
            
            # 解析 LLM 回應並創建聚合事件
            aggregated_events = self._parse_aggregation_response(response.content, raw_events)
            
            logger.info(f"Aggregated {len(raw_events)} events into {len(aggregated_events)} groups")
            return aggregated_events
            
        except Exception as e:
            logger.error(f"Failed to aggregate events: {e}")
            # 回退策略：每個原始事件創建一個聚合事件
            return self._fallback_aggregation(raw_events)
    
    async def apply_filters(self, aggregated_events: List[AggregatedEvent]) -> List[FilteredEvent]:
        """應用內容篩選規則"""
        try:
            filtered_events = []
            
            for event in aggregated_events:
                # 準備事件數據
                event_text = self._format_single_event_for_llm(event)
                
                # 調用 LLM 進行篩選評估
                response = await self.llm.ainvoke(
                    self.filtering_prompt.format(events=event_text)
                )
                
                # 解析篩選結果
                filter_result = self._parse_filter_response(response.content)
                
                # 只保留通過篩選的事件
                if filter_result['should_include']:
                    filtered_event = FilteredEvent(
                        event=event,
                        filter_reason=filter_result['reason'],
                        content_strategy="",  # 將在後續步驟中決定
                        urgency_score=filter_result['urgency_score'],
                        relevance_score=filter_result['relevance_score']
                    )
                    filtered_events.append(filtered_event)
            
            logger.info(f"Filtered to {len(filtered_events)} relevant events")
            return filtered_events
            
        except Exception as e:
            logger.error(f"Failed to apply filters: {e}")
            # 回退策略：保留所有事件但設定較低分數
            return self._fallback_filtering(aggregated_events)
    
    async def decide_content_strategy(self, filtered_event: FilteredEvent) -> str:
        """決定內容策略"""
        try:
            # 準備事件數據
            event_text = self._format_filtered_event_for_llm(filtered_event)
            
            # 調用 LLM 決定策略
            response = await self.llm.ainvoke(
                self.strategy_prompt.format(event=event_text)
            )
            
            # 解析策略決定
            strategy = self._parse_strategy_response(response.content)
            
            logger.info(f"Decided strategy '{strategy}' for event: {filtered_event.event.title[:50]}...")
            return strategy
            
        except Exception as e:
            logger.error(f"Failed to decide strategy: {e}")
            # 回退策略：根據優先級決定
            return self._fallback_strategy(filtered_event)
    
    def _format_events_for_llm(self, events: List[RawEvent]) -> str:
        """格式化事件數據供 LLM 分析"""
        formatted = []
        for i, event in enumerate(events, 1):
            formatted.append(f"""
事件 {i}:
標題: {event.title}
來源: {event.source}
時間: {event.published_time}
內容: {event.content[:500]}...
            """)
        return "\n".join(formatted)
    
    def _format_single_event_for_llm(self, event: AggregatedEvent) -> str:
        """格式化單個聚合事件供 LLM 分析"""
        return f"""
標題: {event.title}
摘要: {event.summary}
分類: {event.category.value}
優先級: {event.priority.value}
來源數量: {len(event.sources)}
創建時間: {event.created_at}
        """
    
    def _format_filtered_event_for_llm(self, filtered_event: FilteredEvent) -> str:
        """格式化已篩選事件供策略決定"""
        event = filtered_event.event
        return f"""
標題: {event.title}
摘要: {event.summary}
分類: {event.category.value}
優先級: {event.priority.value}
緊急度: {filtered_event.urgency_score}
相關度: {filtered_event.relevance_score}
篩選理由: {filtered_event.filter_reason}
        """
    
    def _parse_aggregation_response(self, response: str, raw_events: List[RawEvent]) -> List[AggregatedEvent]:
        """解析 LLM 聚合回應"""
        # 這裡需要實現解析邏輯，將 LLM 的回應轉換為 AggregatedEvent 對象
        # 暫時使用簡化版本
        return self._fallback_aggregation(raw_events)
    
    def _parse_filter_response(self, response: str) -> dict:
        """解析 LLM 篩選回應"""
        # 簡化版本的解析邏輯
        return {
            'should_include': True,
            'reason': '通過基本篩選標準',
            'urgency_score': 5.0,
            'relevance_score': 7.0
        }
    
    def _parse_strategy_response(self, response: str) -> str:
        """解析 LLM 策略回應"""
        # 簡化版本：從回應中提取策略
        response_lower = response.lower()
        if 'flash_only' in response_lower:
            return 'flash_only'
        elif 'article_only' in response_lower:
            return 'article_only'
        elif 'both' in response_lower:
            return 'both'
        else:
            return 'flash_only'  # 預設策略
    
    def _fallback_aggregation(self, raw_events: List[RawEvent]) -> List[AggregatedEvent]:
        """回退聚合策略"""
        aggregated_events = []
        for event in raw_events:
            aggregated_event = AggregatedEvent(
                title=event.title,
                summary=event.content[:200] + "..." if len(event.content) > 200 else event.content,
                sources=[event],
                category=EventCategory.TECHNOLOGY,  # 預設分類
                priority=EventPriority.MEDIUM
            )
            aggregated_events.append(aggregated_event)
        return aggregated_events
    
    def _fallback_filtering(self, aggregated_events: List[AggregatedEvent]) -> List[FilteredEvent]:
        """回退篩選策略"""
        filtered_events = []
        for event in aggregated_events:
            filtered_event = FilteredEvent(
                event=event,
                filter_reason="回退策略：保留所有事件",
                content_strategy="",
                urgency_score=5.0,
                relevance_score=6.0
            )
            filtered_events.append(filtered_event)
        return filtered_events
    
    def _fallback_strategy(self, filtered_event: FilteredEvent) -> str:
        """回退策略決定"""
        if filtered_event.urgency_score > 8:
            return 'both'
        elif filtered_event.urgency_score > 6:
            return 'flash_only'
        else:
            return 'article_only'
```

## 🌐 **API 實施**

### 1. FastAPI 主應用 (`src/ai_editorial_engine/api/main.py`)

```python
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from langserve import add_routes
import uvicorn
import logging
from contextlib import asynccontextmanager

from ..core.config import settings
from ..workflows.filter_workflow import FilterWorkflow
from ..workflows.flash_workflow import FlashWorkflow
from ..workflows.article_workflow import ArticleWorkflow
from .routes import health, editorial
from .middleware.monitoring import MonitoringMiddleware
from .middleware.auth import AuthMiddleware

# 配置日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 全域工作流程實例
filter_workflow = None
flash_workflow = None
article_workflow = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """應用生命週期管理"""
    # 啟動時初始化
    global filter_workflow, flash_workflow, article_workflow
    
    logger.info("Initializing AI Editorial Engine...")
    
    try:
        # 初始化工作流程
        filter_workflow = FilterWorkflow()
        flash_workflow = FlashWorkflow()
        article_workflow = ArticleWorkflow()
        
        logger.info("All workflows initialized successfully")
        
        # 配置 LangSmith 追蹤
        if settings.LANGCHAIN_TRACING_V2:
            import os
            os.environ["LANGCHAIN_TRACING_V2"] = "true"
            os.environ["LANGCHAIN_API_KEY"] = settings.LANGCHAIN_API_KEY
            os.environ["LANGCHAIN_PROJECT"] = settings.LANGCHAIN_PROJECT
            logger.info("LangSmith tracing enabled")
        
        yield
        
    except Exception as e:
        logger.error(f"Failed to initialize application: {e}")
        raise
    finally:
        # 關閉時清理
        logger.info("Shutting down AI Editorial Engine...")
        # 這裡可以添加清理邏輯

# 創建 FastAPI 應用
app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered content filtering and editorial system for Kripto Saat",
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# 添加中間件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生產環境中應該限制來源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(MonitoringMiddleware)
if settings.ENVIRONMENT == "production":
    app.add_middleware(AuthMiddleware)

# 健康檢查路由
app.include_router(health.router, prefix="/health", tags=["health"])

# 自定義編輯路由
app.include_router(editorial.router, prefix="/editorial", tags=["editorial"])

# LangServe 路由
def get_filter_workflow():
    return filter_workflow.workflow

def get_flash_workflow():
    return flash_workflow.workflow

def get_article_workflow():
    return article_workflow.workflow

# 添加 LangServe 路由
add_routes(
    app,
    get_filter_workflow,
    path="/filter",
    enable_feedback_endpoint=True,
    enable_public_trace_link_endpoint=True,
    playground_type="default"
)

add_routes(
    app,
    get_flash_workflow,
    path="/flash",
    enable_feedback_endpoint=True,
    playground_type="default"
)

add_routes(
    app,
    get_article_workflow,
    path="/article",
    enable_feedback_endpoint=True,
    playground_type="default"
)

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全域異常處理"""
    logger.error(f"Global exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": str(exc) if settings.DEBUG else "An error occurred"
        }
    )

@app.get("/")
async def root():
    """根端點"""
    return {
        "message": "AI Editorial Engine is running",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "docs": "/docs"
    }

if __name__ == "__main__":
    uvicorn.run(
        "ai_editorial_engine.api.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
        log_level="info"
    )
```

## 📋 **實施檢查清單**

### Phase 1: 基礎設置 ✅
- [x] 專案目錄結構創建
- [x] 核心配置模組
- [x] 基礎資料模型
- [x] Baserow 整合客戶端
- [ ] 單元測試框架

### Phase 2: 工作流程開發
- [x] Filter Workflow 基礎架構
- [x] AI 代理基礎實現
- [ ] Flash Workflow 實現
- [ ] Article Workflow 實現
- [ ] 工作流程測試

### Phase 3: API 部署
- [x] FastAPI 主應用
- [x] LangServe 整合
- [ ] 健康檢查端點
- [ ] 監控中間件
- [ ] API 文檔完善

### Phase 4: 系統整合
- [ ] WordPress 客戶端
- [ ] StrAPI 客戶端
- [ ] 快取管理
- [ ] 錯誤處理優化

### Phase 5: 監控和優化
- [ ] LangSmith 完整配置
- [ ] 性能監控
- [ ] 品質評估
- [ ] 生產部署準備

## 🚀 **下一步行動**

1. **完成基礎模組**：先實現核心的配置、模型和整合客戶端
2. **開發 AI 代理**：實現更完整的事件聚合、篩選和策略決定邏輯
3. **測試工作流程**：確保 Filter Workflow 能正確處理實際數據
4. **擴展到其他工作流程**：基於 Filter Workflow 的經驗實現 Flash 和 Article Workflows
5. **整合和測試**：端到端測試整個系統

每個階段都應該包含充分的測試和文檔，確保系統的穩定性和可維護性。
