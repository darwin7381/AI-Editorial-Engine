"""
Baserow 整合客戶端 - 參考現有 crawler-system 實現
"""
import os
import logging
import httpx
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional, List
import json
import asyncio

from core.config import settings
from core.exceptions import BaserowError
from models.event import RawEvent, AggregatedEvent, FilteredEvent, ProcessingStatus, EventCategory, EventPriority

logger = logging.getLogger(__name__)


class BaserowClient:
    """Baserow API 客戶端 - 參考 crawler-system 的實現模式"""
    
    def __init__(self):
        """初始化 Baserow 客戶端"""
        self.api_base = settings.BASEROW_API_URL.rstrip('/')
        self.api_token = settings.BASEROW_API_TOKEN
        
        if not self.api_base or not self.api_token:
            logger.warning("Baserow API 配置不完整，使用測試模式")
        
        self.headers = {
            "Authorization": f"Token {self.api_token}",
            "Content-Type": "application/json"
        }
        
        # 表格 ID 配置 - 參考 crawler-system 的模式
        self.table_ids = {
            'raw_crawled_data': settings.TABLE_ID_RAW_CRAWLED_DATA,
            'aggregated_events': settings.TABLE_ID_AGGREGATED_EVENTS,
            'filtered_events': settings.TABLE_ID_FILTERED_EVENTS,
            'writing_queue': settings.TABLE_ID_WRITING_QUEUE,
            'content_pipeline': settings.TABLE_ID_CONTENT_PIPELINE,
        }
        
        self.client = None
        self._client_lock = asyncio.Lock()
        
        logger.info(f"Baserow 客戶端初始化完成，連接到：{self.api_base}")
    
    async def _get_client(self) -> httpx.AsyncClient:
        """獲取 HTTP 客戶端實例"""
        if self.client is None:
            async with self._client_lock:
                if self.client is None:
                    self.client = httpx.AsyncClient(
                        headers=self.headers,
                        timeout=30.0,
                        limits=httpx.Limits(max_keepalive_connections=10, max_connections=20)
                    )
        return self.client
    
    def test_connection(self) -> bool:
        """測試 Baserow 連接 - 參考 crawler-system 實現"""
        try:
            with httpx.Client(timeout=10.0) as client:
                # 嘗試獲取表格資訊
                url = f"{self.api_base}/api/database/tables/{self.table_ids['raw_crawled_data']}/"
                response = client.get(url, headers=self.headers)
                return response.status_code == 200
        except Exception as e:
            logger.error(f"Baserow 連接測試失敗: {e}")
            return False
    
    async def get_scraped_events(self, limit: int = 50) -> List[RawEvent]:
        """獲取已爬取但未處理的原始事件 - Filter Workflow 的第一步"""
        try:
            client = await self._get_client()
            url = f"{self.api_base}/api/database/rows/table/{self.table_ids['raw_crawled_data']}/"
            params = {
                'user_field_names': 'true',
                'filter__status__contains': 'scraped',
                'size': limit,
                'order_by': '-crawl_timestamp'
            }
            
            logger.info(f"從 Baserow 獲取已爬取事件，限制: {limit}")
            response = await client.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            events = []
            
            for row in data.get('results', []):
                try:
                    event = self._parse_raw_event_from_baserow(row)
                    if event:
                        events.append(event)
                except Exception as e:
                    logger.warning(f"解析事件行失敗 {row.get('id', 'unknown')}: {e}")
                    continue
            
            logger.info(f"成功獲取 {len(events)} 個已爬取事件")
            return events
            
        except Exception as e:
            logger.error(f"獲取已爬取事件失敗: {e}")
            raise BaserowError(f"獲取已爬取事件失敗: {e}")
    
    async def get_pending_events(self, limit: int = 50) -> List[RawEvent]:
        """獲取待處理的原始事件 - 使用 user_field_names 參數"""
        try:
            client = await self._get_client()
            url = f"{self.api_base}/api/database/rows/table/{self.table_ids['raw_crawled_data']}/"
            params = {
                'user_field_names': 'true',
                'filter__processing_status__equal': ProcessingStatus.PENDING.value,
                'size': limit,
                'order_by': '-crawled_time'
            }
            
            logger.info(f"從 Baserow 獲取待處理事件，限制: {limit}")
            response = await client.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            events = []
            
            for row in data.get('results', []):
                try:
                    event = self._parse_raw_event_from_baserow(row)
                    if event:
                        events.append(event)
                except Exception as e:
                    logger.warning(f"解析事件行失敗 {row.get('id', 'unknown')}: {e}")
                    continue
            
            logger.info(f"成功從 Baserow 獲取 {len(events)} 個待處理事件")
            return events
            
        except httpx.HTTPError as e:
            logger.error(f"HTTP 錯誤獲取待處理事件: {e}")
            raise BaserowError(f"獲取待處理事件失敗: {e}")
        except Exception as e:
            logger.error(f"意外錯誤獲取待處理事件: {e}")
            raise BaserowError(f"意外錯誤: {e}")
    
    def _parse_raw_event_from_baserow(self, row: Dict[str, Any]) -> Optional[RawEvent]:
        """從 Baserow 行資料解析原始事件"""
        try:
            # 參考 crawler-system 的欄位名稱
            return RawEvent(
                id=row['id'],
                title=row.get('Title', ''),  # 使用正確的欄位名稱
                content=row.get('content', ''),
                source=row.get('source', ''),
                url=row.get('original_url', ''),  # 使用正確的欄位名稱
                published_time=self._parse_datetime(row.get('published_time')),
                crawled_time=self._parse_datetime(row.get('crawl_timestamp')),  # 使用正確的欄位名稱
                content_hash=row.get('content_hash', ''),
                category=self._parse_category(row.get('category')),
                processing_status=ProcessingStatus(row.get('processing_status', ProcessingStatus.PENDING.value)),
                metadata=row.get('metadata', {}) if isinstance(row.get('metadata'), dict) else {}
            )
        except Exception as e:
            logger.error(f"解析原始事件失敗: {e}")
            return None
    
    async def update_processing_status(
        self, 
        event_id: int, 
        status: ProcessingStatus, 
        notes: Optional[str] = None
    ) -> bool:
        """更新事件處理狀態"""
        try:
            client = await self._get_client()
            url = f"{self.api_base}/api/database/rows/table/{self.table_ids['raw_crawled_data']}/{event_id}/"
            params = {'user_field_names': 'true'}
            
            data = {
                'processing_status': status.value,
                'updated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            if notes:
                data['processing_notes'] = notes
            
            response = await client.patch(url, params=params, json=data)
            response.raise_for_status()
            
            logger.info(f"更新事件 {event_id} 狀態為 {status.value}")
            return True
            
        except httpx.HTTPError as e:
            logger.error(f"HTTP 錯誤更新事件 {event_id} 狀態: {e}")
            return False
        except Exception as e:
            logger.error(f"意外錯誤更新事件 {event_id} 狀態: {e}")
            return False
    
    async def create_aggregated_event(self, event: AggregatedEvent) -> Optional[int]:
        """創建聚合事件記錄"""
        try:
            client = await self._get_client()
            url = f"{self.api_base}/api/database/rows/table/{self.table_ids['aggregated_events']}/"
            params = {'user_field_names': 'true'}
            
            data = {
                'title': event.title,
                'summary': event.summary,
                'category': event.category.value,
                'priority': event.priority.value,
                'source_count': len(event.sources),
                'source_ids': json.dumps([s.id for s in event.sources]),  # JSON 字串格式
                'created_at': event.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'updated_at': event.updated_at.strftime('%Y-%m-%d %H:%M:%S'),
                'metadata': json.dumps(event.metadata) if event.metadata else '{}'
            }
            
            response = await client.post(url, params=params, json=data)
            response.raise_for_status()
            
            result = response.json()
            event_id = result['id']
            
            logger.info(f"創建聚合事件，ID: {event_id}")
            return event_id
            
        except httpx.HTTPError as e:
            logger.error(f"HTTP 錯誤創建聚合事件: {e}")
            return None
        except Exception as e:
            logger.error(f"意外錯誤創建聚合事件: {e}")
            return None
    
    async def create_filtered_event(self, filtered_event: FilteredEvent, aggregated_event_id: int) -> Optional[int]:
        """創建篩選事件記錄"""
        try:
            client = await self._get_client()
            url = f"{self.api_base}/api/database/rows/table/{self.table_ids['filtered_events']}/"
            params = {'user_field_names': 'true'}
            
            data = {
                'aggregated_event_id': aggregated_event_id,
                'filter_reason': filtered_event.filter_reason,
                'content_strategy': filtered_event.content_strategy,
                'urgency_score': filtered_event.urgency_score,
                'relevance_score': filtered_event.relevance_score,
                'quality_score': filtered_event.quality_score,
                'created_at': filtered_event.created_at.strftime('%Y-%m-%d %H:%M:%S')
            }
            
            response = await client.post(url, params=params, json=data)
            response.raise_for_status()
            
            result = response.json()
            filtered_event_id = result['id']
            
            logger.info(f"創建篩選事件，ID: {filtered_event_id}")
            return filtered_event_id
            
        except httpx.HTTPError as e:
            logger.error(f"HTTP 錯誤創建篩選事件: {e}")
            return None
        except Exception as e:
            logger.error(f"意外錯誤創建篩選事件: {e}")
            return None
    
    async def get_events_for_editorial(self, content_strategy: str, limit: int = 10) -> List[FilteredEvent]:
        """獲取需要編輯處理的事件"""
        try:
            client = await self._get_client()
            url = f"{self.api_base}/api/database/rows/table/{self.table_ids['filtered_events']}/"
            params = {
                'user_field_names': 'true',
                'filter__content_strategy__equal': content_strategy,
                'size': limit,
                'order_by': '-urgency_score'
            }
            
            response = await client.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            filtered_events = []
            
            for row in data.get('results', []):
                try:
                    # 獲取關聯的聚合事件
                    aggregated_event = await self._get_aggregated_event(row['aggregated_event_id'])
                    if not aggregated_event:
                        continue
                    
                    filtered_event = FilteredEvent(
                        event=aggregated_event,
                        filter_reason=row.get('filter_reason', ''),
                        content_strategy=row.get('content_strategy', ''),
                        urgency_score=float(row.get('urgency_score', 0)),
                        relevance_score=float(row.get('relevance_score', 0)),
                        quality_score=float(row.get('quality_score', 0)),
                        created_at=self._parse_datetime(row.get('created_at'))
                    )
                    filtered_events.append(filtered_event)
                    
                except Exception as e:
                    logger.warning(f"解析篩選事件行失敗 {row.get('id', 'unknown')}: {e}")
                    continue
            
            logger.info(f"獲取 {len(filtered_events)} 個事件進行編輯處理")
            return filtered_events
            
        except httpx.HTTPError as e:
            logger.error(f"HTTP 錯誤獲取編輯事件: {e}")
            raise BaserowError(f"獲取編輯事件失敗: {e}")
        except Exception as e:
            logger.error(f"意外錯誤獲取編輯事件: {e}")
            raise BaserowError(f"意外錯誤: {e}")
    
    async def _get_aggregated_event(self, event_id: int) -> Optional[AggregatedEvent]:
        """獲取聚合事件詳情"""
        try:
            client = await self._get_client()
            url = f"{self.api_base}/api/database/rows/table/{self.table_ids['aggregated_events']}/{event_id}/"
            params = {'user_field_names': 'true'}
            
            response = await client.get(url, params=params)
            response.raise_for_status()
            
            row = response.json()
            
            # 解析來源 ID 列表
            source_ids = []
            if row.get('source_ids'):
                try:
                    source_ids = json.loads(row['source_ids'])
                except (json.JSONDecodeError, TypeError):
                    source_ids = []
            
            # 獲取來源事件（簡化處理）
            sources = []
            
            aggregated_event = AggregatedEvent(
                id=row['id'],
                title=row.get('title', ''),
                summary=row.get('summary', ''),
                sources=sources,  # 簡化處理
                category=EventCategory(row.get('category', EventCategory.OTHER.value)),
                priority=EventPriority(row.get('priority', EventPriority.MEDIUM.value)),
                created_at=self._parse_datetime(row.get('created_at')),
                updated_at=self._parse_datetime(row.get('updated_at')),
                metadata=json.loads(row.get('metadata', '{}')) if row.get('metadata') else {}
            )
            
            return aggregated_event
            
        except Exception as e:
            logger.error(f"獲取聚合事件 {event_id} 失敗: {e}")
            return None
    
    def _parse_datetime(self, dt_str: Optional[str]) -> datetime:
        """解析日期時間字串"""
        if not dt_str:
            return datetime.now()
        
        try:
            # 嘗試不同的日期格式
            formats = [
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%dT%H:%M:%S.%fZ",
                "%Y-%m-%dT%H:%M:%SZ", 
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%d"
            ]
            
            for fmt in formats:
                try:
                    return datetime.strptime(dt_str, fmt)
                except ValueError:
                    continue
            
            # 如果所有格式都失敗，返回當前時間
            logger.warning(f"無法解析日期時間: {dt_str}")
            return datetime.now()
            
        except Exception as e:
            logger.warning(f"解析日期時間錯誤 {dt_str}: {e}")
            return datetime.now()
    
    def _parse_category(self, category_str: Optional[str]) -> Optional[EventCategory]:
        """解析事件分類"""
        if not category_str:
            return None
        
        try:
            return EventCategory(category_str.lower())
        except ValueError:
            logger.warning(f"未知分類: {category_str}")
            return EventCategory.OTHER
    
    async def close(self):
        """關閉客戶端連接"""
        if self.client:
            await self.client.aclose()
            self.client = None