"""
基礎功能測試
"""
import pytest
from core.config import settings
from models.event import RawEvent, EventCategory, ProcessingStatus
from agents.filter_agents import EventAggregatorAgent, ContentFilterAgent, StrategyDeciderAgent
from datetime import datetime


class TestBasicFunctionality:
    """基礎功能測試"""
    
    def test_settings_loading(self):
        """測試設定載入"""
        assert settings.APP_NAME == "AI Editorial Engine"
        assert settings.APP_VERSION == "1.0.0"
        assert settings.API_PORT == 8000
    
    def test_raw_event_creation(self):
        """測試原始事件創建"""
        event = RawEvent(
            id=1,
            title="Test Event",
            content="Test content",
            source="Test Source",
            url="https://test.com",
            published_time=datetime.now(),
            crawled_time=datetime.now(),
            content_hash="test_hash",
            category=EventCategory.BITCOIN,
            processing_status=ProcessingStatus.PENDING
        )
        
        assert event.id == 1
        assert event.title == "Test Event"
        assert event.category == EventCategory.BITCOIN
        assert event.processing_status == ProcessingStatus.PENDING
    
    def test_agent_initialization(self):
        """測試代理初始化"""
        # 測試事件聚合代理
        aggregator = EventAggregatorAgent()
        assert aggregator.agent_name == "EventAggregator"
        assert "gpt" in aggregator.model_name.lower()
        
        # 測試內容篩選代理
        filter_agent = ContentFilterAgent()
        assert filter_agent.agent_name == "ContentFilter"
        
        # 測試策略決定代理
        strategy_agent = StrategyDeciderAgent()
        assert strategy_agent.agent_name == "StrategyDecider"
    
    def test_agent_stats(self):
        """測試代理統計功能"""
        aggregator = EventAggregatorAgent()
        stats = aggregator.get_stats()
        
        assert "agent_name" in stats
        assert "total_executions" in stats
        assert "success_rate" in stats
        assert stats["agent_name"] == "EventAggregator"
        assert stats["total_executions"] == 0  # 新初始化的代理
    
    @pytest.mark.asyncio
    async def test_fallback_mechanisms(self):
        """測試回退機制"""
        aggregator = EventAggregatorAgent()
        
        # 創建測試事件
        test_events = [
            RawEvent(
                id=1,
                title="Test Event 1",
                content="Test content 1",
                source="Test Source",
                url="https://test1.com",
                published_time=datetime.now(),
                crawled_time=datetime.now(),
                content_hash="test_hash_1",
                category=EventCategory.BITCOIN,
                processing_status=ProcessingStatus.PENDING
            ),
            RawEvent(
                id=2,
                title="Test Event 2", 
                content="Test content 2",
                source="Test Source",
                url="https://test2.com",
                published_time=datetime.now(),
                crawled_time=datetime.now(),
                content_hash="test_hash_2",
                category=EventCategory.ETHEREUM,
                processing_status=ProcessingStatus.PENDING
            )
        ]
        
        # 測試回退聚合
        fallback_result = aggregator._fallback_aggregation(test_events)
        assert len(fallback_result) == 2
        assert fallback_result[0].title == "Test Event 1"
        assert fallback_result[1].title == "Test Event 2"


if __name__ == "__main__":
    pytest.main([__file__])
