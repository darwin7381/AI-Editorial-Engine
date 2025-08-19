"""
內容相關資料模型
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class ContentType(str, Enum):
    """內容類型"""
    FLASH = "flash"
    ARTICLE = "article"


class ContentStatus(str, Enum):
    """內容狀態"""
    PENDING = "pending"
    RESEARCHING = "researching"
    PLANNING = "planning"
    WRITING = "writing"
    REVIEWING = "reviewing"
    APPROVED = "approved"
    PUBLISHED = "published"
    REJECTED = "rejected"
    NEEDS_REVISION = "needs_revision"


class WritingStyle(str, Enum):
    """寫作風格"""
    FLASH_NEWS = "flash_news"  # 簡潔快訊
    DEEP_ANALYSIS = "deep_analysis"  # 深度分析
    MARKET_UPDATE = "market_update"  # 市場更新
    TECHNICAL_REVIEW = "technical_review"  # 技術評論
    REGULATORY_NEWS = "regulatory_news"  # 監管新聞


class QualityMetrics(BaseModel):
    """品質指標"""
    accuracy_score: float = Field(ge=0.0, le=1.0)
    readability_score: float = Field(ge=0.0, le=1.0)
    engagement_score: float = Field(ge=0.0, le=1.0)
    seo_score: float = Field(ge=0.0, le=1.0)
    fact_check_score: float = Field(ge=0.0, le=1.0)
    overall_score: float = Field(ge=0.0, le=1.0)


class GeneratedContent(BaseModel):
    """生成的內容"""
    id: Optional[int] = None
    source_event_id: int
    content_type: ContentType
    writing_style: WritingStyle
    title: str
    content: str
    summary: Optional[str] = None
    excerpt: Optional[str] = None
    cover_image_url: Optional[str] = None
    seo_metadata: Dict[str, Any] = Field(default_factory=dict)
    quality_metrics: QualityMetrics
    status: ContentStatus = ContentStatus.PENDING
    review_notes: List[str] = Field(default_factory=list)
    revision_history: List[Dict[str, Any]] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    published_at: Optional[datetime] = None
    
    class Config:
        use_enum_values = True


class WritingPlan(BaseModel):
    """寫作計畫"""
    event_id: int
    content_type: ContentType
    writing_style: WritingStyle
    target_audience: str
    key_points: List[str]
    narrative_structure: List[str]
    estimated_word_count: int
    research_requirements: List[str]
    source_requirements: List[str]
    seo_keywords: List[str]
    tone_guidelines: str
    deadline: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.now)


class ReviewFeedback(BaseModel):
    """審稿反饋"""
    content_id: int
    reviewer_type: str  # 'fact_checker', 'quality_controller', 'editor'
    overall_rating: float = Field(ge=0.0, le=10.0)
    accuracy_issues: List[str] = Field(default_factory=list)
    style_issues: List[str] = Field(default_factory=list)
    seo_suggestions: List[str] = Field(default_factory=list)
    general_comments: str = ""
    approval_status: str  # 'approved', 'needs_revision', 'rejected'
    revision_required: bool = False
    created_at: datetime = Field(default_factory=datetime.now)


class PublishingTarget(BaseModel):
    """發布目標"""
    platform: str  # 'wordpress', 'strapi'
    content_id: int
    platform_post_id: Optional[int] = None
    publish_status: str  # 'pending', 'published', 'failed'
    publish_url: Optional[str] = None
    publish_time: Optional[datetime] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
