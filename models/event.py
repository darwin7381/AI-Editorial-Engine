"""
事件相關資料模型
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class EventCategory(str, Enum):
    """事件分類"""
    DEFI = "defi"
    NFT = "nft"
    BITCOIN = "bitcoin"
    ETHEREUM = "ethereum"
    ALTCOIN = "altcoin"
    REGULATION = "regulation"
    MARKET = "market"
    TECHNOLOGY = "technology"
    PARTNERSHIP = "partnership"
    SECURITY = "security"
    ADOPTION = "adoption"
    OTHER = "other"


class EventPriority(int, Enum):
    """事件優先級"""
    LOW = 1
    MEDIUM = 5
    HIGH = 8
    URGENT = 10


class ProcessingStatus(str, Enum):
    """處理狀態"""
    SCRAPED = "scraped"  # 新增：爬蟲完成狀態
    PENDING = "pending"
    PROCESSING = "processing"
    FILTERED = "filtered"
    AGGREGATED = "aggregated"
    STRATEGY_DECIDED = "strategy_decided"
    COMPLETED = "completed"
    ERROR = "error"
    SKIPPED = "skipped"


class RawEvent(BaseModel):
    """原始事件資料"""
    id: int
    title: str
    content: str
    source: str
    url: str
    published_time: datetime
    crawled_time: datetime
    content_hash: str
    category: Optional[EventCategory] = None
    processing_status: ProcessingStatus = ProcessingStatus.PENDING
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        use_enum_values = True


class AggregatedEvent(BaseModel):
    """聚合後的事件"""
    id: Optional[int] = None
    title: str
    summary: str
    sources: List[RawEvent]
    category: EventCategory
    priority: EventPriority
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        use_enum_values = True


class FilteredEvent(BaseModel):
    """篩選後的事件"""
    event: AggregatedEvent
    filter_reason: str
    content_strategy: str  # 'flash_only', 'article_only', 'both', 'skip'
    urgency_score: float = Field(ge=0.0, le=10.0)
    relevance_score: float = Field(ge=0.0, le=10.0)
    quality_score: float = Field(ge=0.0, le=10.0)
    created_at: datetime = Field(default_factory=datetime.now)
    
    class Config:
        use_enum_values = True


class ResearchLayer(BaseModel):
    """研究層級資料"""
    layer_number: int
    layer_type: str  # 'basic_data', 'deep_crawl', 'cross_verification', 'iterative'
    sources_found: List[str]
    content_extracted: str
    accuracy_score: float = Field(ge=0.0, le=1.0)
    confidence_level: float = Field(ge=0.0, le=1.0)
    processing_time: float
    next_layer_needed: bool = False
    created_at: datetime = Field(default_factory=datetime.now)


class ResearchResult(BaseModel):
    """多層研究結果"""
    event_id: int
    research_layers: List[ResearchLayer]
    final_accuracy_score: float = Field(ge=0.0, le=1.0)
    total_sources_verified: int
    research_depth_reached: int
    verification_status: str  # 'verified', 'needs_more_research', 'insufficient_sources'
    key_findings: List[str]
    conflicting_information: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
