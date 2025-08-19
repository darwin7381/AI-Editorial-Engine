"""
配置管理模組
"""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """應用程式設定"""
    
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
    
    # Baserow 配置 - 參考現有 crawler-system 的實現
    BASEROW_API_URL: str = "https://example.com"
    BASEROW_API_TOKEN: str = "test_token"
    
    # Baserow 表格 ID 配置 - 參考 crawler-system 的模式
    TABLE_ID_RAW_CRAWLED_DATA: int = 776  # 原始爬蟲資料
    TABLE_ID_AGGREGATED_EVENTS: int = 780  # 聚合事件
    TABLE_ID_FILTERED_EVENTS: int = 781   # 篩選事件
    TABLE_ID_WRITING_QUEUE: int = 782     # 寫作佇列
    TABLE_ID_CONTENT_PIPELINE: int = 777  # 內容管線
    
    # WordPress 配置
    WORDPRESS_API_URL: str = "https://example.com/wp-json/wp/v2"
    WORDPRESS_USERNAME: str = "test_user"
    WORDPRESS_APP_PASSWORD: str = "test_password"
    
    # StrAPI 配置
    STRAPI_API_URL: str = "https://example.com/api"
    STRAPI_API_TOKEN: str = "test_token"
    
    # LangSmith 配置
    LANGCHAIN_TRACING_V2: bool = True
    LANGCHAIN_API_KEY: Optional[str] = None
    LANGCHAIN_PROJECT: str = "kripto-saat-editorial"
    
    # PostgreSQL 配置 (LangGraph Platform)
    POSTGRES_URL: str = "postgresql://postgres:password@localhost:5432/editorial_engine"
    
    # 工作流程配置
    FILTER_BATCH_SIZE: int = 50
    MAX_PROCESSING_TIME: int = 600  # 10 minutes
    QUALITY_THRESHOLD: float = 0.8
    
    # 多層爬取配置
    MAX_CRAWL_DEPTH: int = 3
    CRAWL_TIMEOUT: int = 30
    ACCURACY_THRESHOLD: float = 0.9
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"


# 全域設定實例
settings = Settings()