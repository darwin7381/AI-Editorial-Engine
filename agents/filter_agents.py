"""
Filter Workflow AI Agents (純執行層)
"""
from typing import List, Dict, Any
import json
import logging
from datetime import datetime

from .base_agent import LLMAgent
from models.event import RawEvent, AggregatedEvent, FilteredEvent, EventCategory, EventPriority
from core.exceptions import AgentError

logger = logging.getLogger(__name__)


class EventAggregatorAgent(LLMAgent):
    """事件聚合代理 - 合併相似的新聞事件"""
    
    def __init__(self):
        super().__init__(
            agent_name="EventAggregator",
            model_name="gpt-4-turbo-preview",
            temperature=0.1
        )
        
        self.system_prompt = """你是一個專業的新聞編輯，負責將相似的加密貨幣新聞事件聚合在一起。

任務：
1. 分析提供的新聞事件列表
2. 識別相似或相關的事件（相同主題、相關人物、相同項目等）
3. 將它們聚合成邏輯群組
4. 為每個群組生成統一的標題和摘要

聚合標準：
- 相同主題或項目的事件應該聚合
- 時間相近且相關的事件可以聚合
- 相同人物或機構的不同動作可以聚合
- 保持事件的核心信息完整性
- 生成吸引人且準確的標題

輸出格式：
請以 JSON 格式回應，包含聚合後的事件群組：
{
  "aggregated_events": [
    {
      "title": "聚合後的標題",
      "summary": "事件摘要",
      "category": "事件分類",
      "priority": "優先級(1-10)",
      "source_event_ids": [1, 2, 3],
      "reasoning": "聚合理由"
    }
  ]
}"""
    
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """執行事件聚合"""
        try:
            raw_events = input_data.get("raw_events", [])
            if not raw_events:
                return {"aggregated_events": [], "token_usage": 0}
            
            # 格式化事件資料供 LLM 分析
            events_text = self._format_events_for_llm(raw_events)
            
            messages = [
                self._format_system_message(self.system_prompt),
                self._format_user_message(f"請聚合以下事件：\n\n{events_text}")
            ]
            
            # 調用 LLM
            llm_response = await self._call_llm(messages)
            
            # 解析 LLM 回應
            aggregated_events = self._parse_aggregation_response(
                llm_response["content"], 
                raw_events
            )
            
            return {
                "aggregated_events": aggregated_events,
                "token_usage": llm_response["token_usage"],
                "processing_summary": f"聚合了 {len(raw_events)} 個原始事件成 {len(aggregated_events)} 個群組"
            }
            
        except Exception as e:
            logger.error(f"Event aggregation failed: {e}")
            # 回退策略：每個原始事件創建一個聚合事件
            fallback_events = self._fallback_aggregation(input_data.get("raw_events", []))
            return {
                "aggregated_events": fallback_events,
                "token_usage": 0,
                "processing_summary": f"使用回退策略處理了 {len(fallback_events)} 個事件",
                "error": str(e)
            }
    
    def _format_events_for_llm(self, events: List[RawEvent]) -> str:
        """格式化事件資料供 LLM 分析"""
        formatted = []
        for i, event in enumerate(events, 1):
            formatted.append(f"""
事件 {i} (ID: {event.id}):
標題: {event.title}
來源: {event.source}
發布時間: {event.published_time}
內容摘要: {event.content[:300]}...
URL: {event.url}
""")
        return "\n".join(formatted)
    
    def _parse_aggregation_response(self, response_content: str, raw_events: List[RawEvent]) -> List[AggregatedEvent]:
        """解析 LLM 聚合回應"""
        try:
            # 嘗試解析 JSON 回應
            response_data = json.loads(response_content)
            aggregated_events = []
            
            for group_data in response_data.get("aggregated_events", []):
                try:
                    # 根據 source_event_ids 找到對應的原始事件
                    source_ids = group_data.get("source_event_ids", [])
                    source_events = [e for e in raw_events if e.id in source_ids]
                    
                    if not source_events:
                        logger.warning(f"No source events found for IDs: {source_ids}")
                        continue
                    
                    # 解析分類和優先級
                    category = self._parse_category(group_data.get("category", "other"))
                    priority = self._parse_priority(group_data.get("priority", 5))
                    
                    aggregated_event = AggregatedEvent(
                        title=group_data.get("title", "未命名事件"),
                        summary=group_data.get("summary", ""),
                        sources=source_events,
                        category=category,
                        priority=priority,
                        metadata={
                            "aggregation_reasoning": group_data.get("reasoning", ""),
                            "llm_generated": True
                        }
                    )
                    
                    aggregated_events.append(aggregated_event)
                    
                except Exception as e:
                    logger.warning(f"Failed to parse aggregated event: {e}")
                    continue
            
            return aggregated_events
            
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON response: {e}")
            return self._fallback_aggregation(raw_events)
        except Exception as e:
            logger.error(f"Error parsing aggregation response: {e}")
            return self._fallback_aggregation(raw_events)
    
    def _parse_category(self, category_str: str) -> EventCategory:
        """解析事件分類"""
        category_mapping = {
            "defi": EventCategory.DEFI,
            "nft": EventCategory.NFT,
            "bitcoin": EventCategory.BITCOIN,
            "ethereum": EventCategory.ETHEREUM,
            "altcoin": EventCategory.ALTCOIN,
            "regulation": EventCategory.REGULATION,
            "market": EventCategory.MARKET,
            "technology": EventCategory.TECHNOLOGY,
            "partnership": EventCategory.PARTNERSHIP,
            "security": EventCategory.SECURITY,
            "adoption": EventCategory.ADOPTION
        }
        
        category_lower = category_str.lower().strip()
        return category_mapping.get(category_lower, EventCategory.OTHER)
    
    def _parse_priority(self, priority_value: Any) -> EventPriority:
        """解析優先級"""
        try:
            priority_int = int(priority_value)
            if priority_int >= 9:
                return EventPriority.URGENT
            elif priority_int >= 7:
                return EventPriority.HIGH
            elif priority_int >= 4:
                return EventPriority.MEDIUM
            else:
                return EventPriority.LOW
        except (ValueError, TypeError):
            return EventPriority.MEDIUM
    
    def _fallback_aggregation(self, raw_events: List[RawEvent]) -> List[AggregatedEvent]:
        """回退聚合策略 - 每個原始事件創建一個聚合事件"""
        aggregated_events = []
        
        for event in raw_events:
            aggregated_event = AggregatedEvent(
                title=event.title,
                summary=event.content[:200] + "..." if len(event.content) > 200 else event.content,
                sources=[event],
                category=event.category or EventCategory.OTHER,
                priority=EventPriority.MEDIUM,
                metadata={
                    "aggregation_reasoning": "回退策略：單一事件聚合",
                    "llm_generated": False
                }
            )
            aggregated_events.append(aggregated_event)
        
        return aggregated_events


class ContentFilterAgent(LLMAgent):
    """內容篩選代理 - 評估新聞價值和報導優先級"""
    
    def __init__(self):
        super().__init__(
            agent_name="ContentFilter",
            model_name="gpt-4-turbo-preview",
            temperature=0.1
        )
        
        self.system_prompt = """你是 Kripto Saat 的資深編輯，負責篩選值得報導的加密貨幣新聞。

篩選標準：
1. 新聞價值：是否對讀者有實際價值和意義
2. 時效性：是否是最新發展或重要更新
3. 相關性：是否與加密貨幣/區塊鏈生態系統相關
4. 影響力：是否會對市場、技術或行業產生影響
5. 獨特性：是否提供獨特的角度或新信息
6. 可信度：來源是否可靠，信息是否經過驗證

評分標準：
- 優先級：1-10（10為最高）
- 緊急度：1-10（10為最緊急）
- 相關度：1-10（10為最相關）
- 品質分數：1-10（10為最高品質）

輸出格式：
請以 JSON 格式回應每個事件的篩選結果：
{
  "filtered_events": [
    {
      "event_id": 事件ID,
      "should_include": true/false,
      "urgency_score": 1-10,
      "relevance_score": 1-10,
      "quality_score": 1-10,
      "filter_reason": "篩選理由說明",
      "key_points": ["關鍵要點1", "關鍵要點2"]
    }
  ]
}"""
    
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """執行內容篩選"""
        try:
            aggregated_events = input_data.get("aggregated_events", [])
            if not aggregated_events:
                return {"filtered_events": [], "token_usage": 0}
            
            # 格式化事件資料
            events_text = self._format_aggregated_events_for_llm(aggregated_events)
            
            messages = [
                self._format_system_message(self.system_prompt),
                self._format_user_message(f"請篩選以下聚合事件：\n\n{events_text}")
            ]
            
            # 調用 LLM
            llm_response = await self._call_llm(messages)
            
            # 解析篩選結果
            filtered_events = self._parse_filter_response(
                llm_response["content"],
                aggregated_events
            )
            
            return {
                "filtered_events": filtered_events,
                "token_usage": llm_response["token_usage"],
                "processing_summary": f"篩選了 {len(aggregated_events)} 個事件，保留 {len(filtered_events)} 個"
            }
            
        except Exception as e:
            logger.error(f"Content filtering failed: {e}")
            # 回退策略：保留所有事件但設定較低分數
            fallback_events = self._fallback_filtering(input_data.get("aggregated_events", []))
            return {
                "filtered_events": fallback_events,
                "token_usage": 0,
                "processing_summary": f"使用回退策略處理了 {len(fallback_events)} 個事件",
                "error": str(e)
            }
    
    def _format_aggregated_events_for_llm(self, events: List[AggregatedEvent]) -> str:
        """格式化聚合事件供 LLM 分析"""
        formatted = []
        for i, event in enumerate(events, 1):
            formatted.append(f"""
事件 {i} (內部ID: {i}):
標題: {event.title}
摘要: {event.summary}
分類: {event.category.value}
優先級: {event.priority.value}
來源數量: {len(event.sources)}
創建時間: {event.created_at}
""")
        return "\n".join(formatted)
    
    def _parse_filter_response(self, response_content: str, aggregated_events: List[AggregatedEvent]) -> List[FilteredEvent]:
        """解析篩選回應"""
        try:
            response_data = json.loads(response_content)
            filtered_events = []
            
            for filter_result in response_data.get("filtered_events", []):
                try:
                    event_id = filter_result.get("event_id", 0)
                    should_include = filter_result.get("should_include", True)
                    
                    if not should_include:
                        continue
                    
                    # 找到對應的聚合事件（使用列表索引，因為內部ID是從1開始）
                    if 1 <= event_id <= len(aggregated_events):
                        event = aggregated_events[event_id - 1]
                        
                        filtered_event = FilteredEvent(
                            event=event,
                            filter_reason=filter_result.get("filter_reason", "通過基本篩選標準"),
                            content_strategy="",  # 將在後續步驟決定
                            urgency_score=float(filter_result.get("urgency_score", 5.0)),
                            relevance_score=float(filter_result.get("relevance_score", 7.0)),
                            quality_score=float(filter_result.get("quality_score", 6.0))
                        )
                        
                        filtered_events.append(filtered_event)
                    
                except Exception as e:
                    logger.warning(f"Failed to parse filter result: {e}")
                    continue
            
            return filtered_events
            
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON response: {e}")
            return self._fallback_filtering(aggregated_events)
        except Exception as e:
            logger.error(f"Error parsing filter response: {e}")
            return self._fallback_filtering(aggregated_events)
    
    def _fallback_filtering(self, aggregated_events: List[AggregatedEvent]) -> List[FilteredEvent]:
        """回退篩選策略 - 保留所有事件但設定較低分數"""
        filtered_events = []
        
        for event in aggregated_events:
            filtered_event = FilteredEvent(
                event=event,
                filter_reason="回退策略：保留所有事件",
                content_strategy="",
                urgency_score=5.0,
                relevance_score=6.0,
                quality_score=5.0
            )
            filtered_events.append(filtered_event)
        
        return filtered_events


class StrategyDeciderAgent(LLMAgent):
    """策略決定代理 - 決定每個事件的內容策略"""
    
    def __init__(self):
        super().__init__(
            agent_name="StrategyDecider",
            model_name="gpt-4-turbo-preview",
            temperature=0.1
        )
        
        self.system_prompt = """你是內容策略專家，需要為每個新聞事件決定最適合的處理方式。

策略選項：
1. "flash_only" - 僅發布快訊
   - 適用：突發新聞、簡單更新、市場動態
   - 特點：快速、簡潔、即時性強
   
2. "article_only" - 僅發布深度文章
   - 適用：複雜話題、技術分析、深度報導
   - 特點：詳細分析、背景介紹、專業觀點
   
3. "both" - 同時發布快訊和文章
   - 適用：重大新聞、市場重要事件
   - 特點：即時更新 + 深度分析
   
4. "skip" - 跳過不處理
   - 適用：價值不足、重複內容、不相關事件

決策因素：
- 事件重要性和複雜性
- 是否需要深度分析和背景說明
- 時效性要求（是否需要立即發布）
- 目標受眾的興趣程度
- 內容的獨特性和新聞價值

輸出格式：
請以 JSON 格式回應每個事件的策略決定：
{
  "strategy_decisions": [
    {
      "event_index": 事件索引,
      "content_strategy": "策略選擇",
      "reasoning": "決策理由",
      "priority_level": "high/medium/low"
    }
  ]
}"""
    
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """執行策略決定"""
        try:
            filtered_events = input_data.get("filtered_events", [])
            if not filtered_events:
                return {"strategy_decisions": [], "token_usage": 0}
            
            # 格式化事件資料
            events_text = self._format_filtered_events_for_llm(filtered_events)
            
            messages = [
                self._format_system_message(self.system_prompt),
                self._format_user_message(f"請為以下事件決定內容策略：\n\n{events_text}")
            ]
            
            # 調用 LLM
            llm_response = await self._call_llm(messages)
            
            # 解析策略決定並更新 filtered_events
            updated_events = self._parse_strategy_response(
                llm_response["content"],
                filtered_events
            )
            
            # 統計策略分布
            strategy_stats = self._calculate_strategy_stats(updated_events)
            
            return {
                "filtered_events": updated_events,
                "strategy_statistics": strategy_stats,
                "token_usage": llm_response["token_usage"],
                "processing_summary": f"為 {len(updated_events)} 個事件決定了內容策略"
            }
            
        except Exception as e:
            logger.error(f"Strategy decision failed: {e}")
            # 回退策略：根據評分自動決定
            fallback_events = self._fallback_strategy(input_data.get("filtered_events", []))
            strategy_stats = self._calculate_strategy_stats(fallback_events)
            
            return {
                "filtered_events": fallback_events,
                "strategy_statistics": strategy_stats,
                "token_usage": 0,
                "processing_summary": f"使用回退策略處理了 {len(fallback_events)} 個事件",
                "error": str(e)
            }
    
    def _format_filtered_events_for_llm(self, events: List[FilteredEvent]) -> str:
        """格式化已篩選事件供策略決定"""
        formatted = []
        for i, filtered_event in enumerate(events, 1):
            event = filtered_event.event
            formatted.append(f"""
事件 {i}:
標題: {event.title}
摘要: {event.summary}
分類: {event.category.value}
優先級: {event.priority.value}
緊急度評分: {filtered_event.urgency_score}/10
相關度評分: {filtered_event.relevance_score}/10
品質評分: {filtered_event.quality_score}/10
篩選理由: {filtered_event.filter_reason}
""")
        return "\n".join(formatted)
    
    def _parse_strategy_response(self, response_content: str, filtered_events: List[FilteredEvent]) -> List[FilteredEvent]:
        """解析策略回應並更新事件"""
        try:
            response_data = json.loads(response_content)
            updated_events = []
            
            for decision in response_data.get("strategy_decisions", []):
                try:
                    event_index = decision.get("event_index", 0)
                    strategy = decision.get("content_strategy", "flash_only")
                    
                    # 驗證策略選項
                    if strategy not in ["flash_only", "article_only", "both", "skip"]:
                        logger.warning(f"Invalid strategy: {strategy}, defaulting to flash_only")
                        strategy = "flash_only"
                    
                    # 跳過標記為 skip 的事件
                    if strategy == "skip":
                        continue
                    
                    # 找到對應的事件
                    if 1 <= event_index <= len(filtered_events):
                        event = filtered_events[event_index - 1]
                        event.content_strategy = strategy
                        
                        # 更新元數據
                        if not event.event.metadata:
                            event.event.metadata = {}
                        event.event.metadata.update({
                            "strategy_reasoning": decision.get("reasoning", ""),
                            "priority_level": decision.get("priority_level", "medium")
                        })
                        
                        updated_events.append(event)
                    
                except Exception as e:
                    logger.warning(f"Failed to parse strategy decision: {e}")
                    continue
            
            return updated_events
            
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON response: {e}")
            return self._fallback_strategy(filtered_events)
        except Exception as e:
            logger.error(f"Error parsing strategy response: {e}")
            return self._fallback_strategy(filtered_events)
    
    def _fallback_strategy(self, filtered_events: List[FilteredEvent]) -> List[FilteredEvent]:
        """回退策略決定 - 根據評分自動決定"""
        for event in filtered_events:
            urgency = event.urgency_score
            quality = event.quality_score
            
            # 根據評分決定策略
            if urgency >= 8 and quality >= 7:
                strategy = "both"
            elif urgency >= 7:
                strategy = "flash_only"
            elif quality >= 7:
                strategy = "article_only"
            else:
                strategy = "flash_only"
            
            event.content_strategy = strategy
            
            if not event.event.metadata:
                event.event.metadata = {}
            event.event.metadata.update({
                "strategy_reasoning": f"回退策略：基於緊急度({urgency})和品質({quality})自動決定",
                "priority_level": "high" if urgency >= 8 else "medium" if urgency >= 6 else "low"
            })
        
        return filtered_events
    
    def _calculate_strategy_stats(self, events: List[FilteredEvent]) -> Dict[str, int]:
        """計算策略分布統計"""
        stats = {
            "flash_only": 0,
            "article_only": 0,
            "both": 0,
            "total": len(events)
        }
        
        for event in events:
            strategy = event.content_strategy
            if strategy in stats:
                stats[strategy] += 1
        
        return stats
