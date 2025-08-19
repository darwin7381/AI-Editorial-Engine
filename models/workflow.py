"""
工作流程相關資料模型
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from enum import Enum
from langchain.schema import BaseMessage


class WorkflowType(str, Enum):
    """工作流程類型"""
    FILTER = "filter"
    FLASH_EDITORIAL = "flash_editorial"
    ARTICLE_EDITORIAL = "article_editorial"


class WorkflowStatus(str, Enum):
    """工作流程狀態"""
    STARTING = "starting"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class AgentType(str, Enum):
    """代理類型"""
    # Filter Workflow Agents
    EVENT_AGGREGATOR = "event_aggregator"
    CONTENT_FILTER = "content_filter"
    PRIORITY_RANKER = "priority_ranker"
    STRATEGY_DECIDER = "strategy_decider"
    
    # Editorial Workflow Agents
    MULTI_LAYER_RESEARCH = "multi_layer_research"
    PLANNING = "planning"
    WRITING = "writing"
    REVIEW = "review"
    IMAGE = "image"
    PUBLISHING = "publishing"


class WorkflowMessage(BaseModel):
    """工作流程訊息"""
    type: str  # 'info', 'warning', 'error', 'success'
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    agent_type: Optional[AgentType] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class WorkflowState(BaseModel):
    """基礎工作流程狀態"""
    workflow_id: str
    workflow_type: WorkflowType
    status: WorkflowStatus
    current_step: str
    progress: float = Field(ge=0.0, le=1.0, default=0.0)
    messages: List[WorkflowMessage] = Field(default_factory=list)
    error_message: Optional[str] = None
    started_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        use_enum_values = True


class FilterWorkflowState(WorkflowState):
    """過濾工作流程狀態"""
    workflow_type: WorkflowType = WorkflowType.FILTER
    
    # 資料狀態
    raw_events: List[Dict[str, Any]] = Field(default_factory=list)
    aggregated_events: List[Dict[str, Any]] = Field(default_factory=list)
    filtered_events: List[Dict[str, Any]] = Field(default_factory=list)
    
    # 處理統計
    total_raw_events: int = 0
    total_aggregated_events: int = 0
    total_filtered_events: int = 0
    events_for_flash: int = 0
    events_for_article: int = 0
    events_for_both: int = 0
    events_skipped: int = 0


class EditorialWorkflowState(WorkflowState):
    """編輯工作流程狀態"""
    
    # 事件資訊
    event_data: Optional[Dict[str, Any]] = None
    content_type: Optional[str] = None
    
    # 研究階段
    research_results: Optional[Dict[str, Any]] = None
    research_depth_reached: int = 0
    accuracy_achieved: float = 0.0
    
    # 計畫階段
    writing_plan: Optional[Dict[str, Any]] = None
    
    # 寫作階段
    generated_content: Optional[Dict[str, Any]] = None
    
    # 審稿階段
    review_feedback: Optional[Dict[str, Any]] = None
    
    # 發布階段
    publishing_results: List[Dict[str, Any]] = Field(default_factory=list)


class FlashEditorialState(EditorialWorkflowState):
    """快訊編輯工作流程狀態"""
    workflow_type: WorkflowType = WorkflowType.FLASH_EDITORIAL
    content_type: str = "flash"


class ArticleEditorialState(EditorialWorkflowState):
    """文章編輯工作流程狀態"""
    workflow_type: WorkflowType = WorkflowType.ARTICLE_EDITORIAL
    content_type: str = "article"
    
    # 文章特有欄位
    cover_image_url: Optional[str] = None
    seo_metadata: Dict[str, Any] = Field(default_factory=dict)


class AgentExecution(BaseModel):
    """代理執行記錄"""
    agent_type: AgentType
    execution_id: str
    workflow_id: str
    started_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    status: str  # 'running', 'completed', 'failed'
    input_data: Dict[str, Any] = Field(default_factory=dict)
    output_data: Dict[str, Any] = Field(default_factory=dict)
    error_message: Optional[str] = None
    execution_time: Optional[float] = None
    token_usage: Optional[int] = None
    
    class Config:
        use_enum_values = True


class WorkflowExecution(BaseModel):
    """工作流程執行記錄"""
    workflow_id: str
    workflow_type: WorkflowType
    started_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    status: WorkflowStatus
    agent_executions: List[AgentExecution] = Field(default_factory=list)
    total_execution_time: Optional[float] = None
    total_token_usage: Optional[int] = None
    final_state: Optional[Dict[str, Any]] = None
    
    class Config:
        use_enum_values = True
