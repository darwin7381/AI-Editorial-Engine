"""
Configuration Management - 按照 Google 標準實現
參考：https://github.com/google-gemini/gemini-fullstack-langgraph-quickstart
"""
import os
from pydantic import BaseModel, Field
from typing import Any, Optional
from langchain_core.runnables import RunnableConfig

class Configuration(BaseModel):
    """Agent 配置類 - 使用 Pydantic 管理配置"""
    
    query_generator_model: str = Field(
        default="gpt-4o",
        metadata={
            "description": "查詢生成使用的語言模型"
        },
    )
    
    reflection_model: str = Field(
        default="claude-3-5-sonnet-20241022",
        metadata={
            "description": "反思分析使用的語言模型"
        },
    )
    
    answer_model: str = Field(
        default="gpt-4o",
        metadata={
            "description": "最終答案生成使用的語言模型"
        },
    )
    
    number_of_initial_queries: int = Field(
        default=3,
        metadata={"description": "初始搜尋查詢數量"},
    )
    
    max_research_loops: int = Field(
        default=3,
        metadata={"description": "最大研究循環次數"},
    )
    
    max_search_results: int = Field(
        default=10,
        metadata={"description": "每次搜尋的最大結果數量"},
    )

    @classmethod
    def from_runnable_config(
        cls, config: Optional[RunnableConfig] = None
    ) -> "Configuration":
        """從 RunnableConfig 創建配置實例"""
        configurable = (
            config["configurable"] if config and "configurable" in config else {}
        )

        # 從環境變數或配置中獲取原始值
        raw_values: dict[str, Any] = {
            name: os.environ.get(name.upper(), configurable.get(name))
            for name in cls.model_fields.keys()
        }

        # 過濾掉 None 值
        values = {k: v for k, v in raw_values.items() if v is not None}

        return cls(**values)




