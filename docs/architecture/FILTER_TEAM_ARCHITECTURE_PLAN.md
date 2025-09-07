# Filter Team 架構設計方案

## 📋 **系統概覽**

Filter Team 負責從爬蟲系統收集的大量內容中進行智能過濾和事件聚合，是連接原始資料收集和 AI 編輯處理的關鍵環節。

## 🏗️ **雙 Workflow 架構設計**

### **核心問題解決**
1. **重複報導問題**：多個媒體報導同一事件會觸發重複的編輯工作流
2. **事件聚合需求**：需要將分散的報導聚合成完整的事件描述
3. **即時處理要求**：新資料需要即時檢測和處理
4. **批量決策優化**：內容策略需要綜合考量多個因素


## 用戶原始構想

### 我的構想是這樣：
A. 要創建一個今日事件的 Baserow 表格，用來在初步篩選後進行統整爬蟲到的訊息來源（為何要創建這個東西的原因是因為，通常大部分的媒體會對同一個事件進行報導，如果我們因為 A 媒體跑了報導這個事件的工作流，但 B 媒體又觸發了同一件事的報導，這就會重複）

B. FIlter Team 會進行兩個動作：
I. 從爬蟲表取得資訊，填入今日事件表，並記錄相關的關鍵資訊如「事件發生時間、來源的時間 + 哪些爬蟲到的資料編號都是在講這個事件的」
II.  綜合分析今日事件表，綜合判斷今天可以寫的內容，然後把它加到 Content Pipeline 裡面

C. filter team 的 I 任務有幾個：
- 從爬蟲表中偵測名為 scraped 狀態的消息作為觸發的輸入源頭
- 檢查今日事件表是否有相同事件，先前有列入的話把它加入該事件的資料中（此動作我們要考慮一下是否使用 baserow 就好，還是說我們需要用到 RAG 會比較好，畢竟這種查詢繁瑣且大量）
- 若是沒有的話，則深度挖掘該消息的消息來源，循線找到真正的消息來源以及事件真實發生時間；然後新增一筆資料進入這個今日事件表中
- 修改爬蟲表中的該資料：狀態改為 Filtered、填入被紀錄進的事件編號

## 🔄 **Workflow 1: Real-time Event Processing**

### **職責範圍**
- 監聽 Raw Crawled Data 的 `scraped` 狀態變化
- 執行事件檢測和去重邏輯
- 深度挖掘消息來源和事件時間
- 創建/更新今日事件記錄
- 更新原始資料狀態為 `filtered`

### **核心代理設計**

#### **1. Event Detector Agent**
```python
class EventDetectorAgent(LLMAgent):
    """事件檢測代理 - 從原始資料中識別事件"""
    
    def execute(self, scraped_data):
        # 分析資料內容，提取關鍵事件信息
        # 識別事件類型、主體、時間等核心要素
        # 生成事件特徵向量用於後續比對
        pass
```

#### **2. Event Deduplication Agent**
```python
class EventDeduplicationAgent(LLMAgent):
    """事件去重代理 - 檢查是否為已知事件"""
    
    def execute(self, event_info, existing_events):
        # 與今日事件表進行比對
        # 考慮標題差異性問題
        # 使用語意相似度而非精確匹配
        # 返回匹配結果和相似度分數
        pass
```

#### **3. Source Investigator Agent**
```python
class SourceInvestigatorAgent(LLMAgent):
    """來源調查代理 - 深度挖掘真實消息來源"""
    
    def execute(self, raw_content):
        # 循線追蹤 info_sources
        # 使用 ReAct 框架進行多層搜尋
        # 確定真實事件發生時間
        # 識別權威來源和官方聲明
        pass
```

### **工作流程節點**
```python
class EventProcessingState(TypedDict):
    scraped_data: dict
    event_features: dict
    similar_events: list
    investigation_result: dict
    today_event_id: int
    processing_status: str
```

## 🎯 **Workflow 2: Content Strategy Decision**

### **職責範圍**
- 監聽 Today Events Table 的 `aggregating` 狀態
- 綜合分析今日所有事件
- 決定內容策略和優先級
- 創建 Content Pipeline 記錄
- 觸發 Editorial Workflow

### **核心代理設計**

#### **1. Event Analyzer Agent**
```python
class EventAnalyzerAgent(LLMAgent):
    """事件分析代理 - 深度分析事件特性"""
    
    def execute(self, today_events):
        # 分析事件影響力和重要性
        # 評估時效性和新聞價值
        # 考慮受眾興趣和競爭態勢
        pass
```

#### **2. Portfolio Optimizer Agent**
```python
class PortfolioOptimizerAgent(LLMAgent):
    """內容組合優化代理 - 綜合考量所有事件"""
    
    def execute(self, analyzed_events):
        # 考慮內容組合的平衡性
        # 避免同類事件過度集中
        # 優化資源分配和發布時機
        pass
```

#### **3. Strategy Decision Agent**
```python
class StrategyDecisionAgent(LLMAgent):
    """策略決定代理 - 最終決策每個事件的處理方式"""
    
    def execute(self, optimized_portfolio):
        # 為每個事件決定：flash_only, article_only, both, skip
        # 設定處理優先級和時程
        # 創建 Content Pipeline 記錄
        pass
```

## 📊 **Today Events Table 結構設計**

### **核心欄位**
| 欄位名稱 | 類型 | 說明 | 範例 |
|---------|------|------|------|
| event_title | Text | 標準化事件標題 | "Binance 推出新的 ETF 產品" |
| event_time | DateTime | 真實事件發生時間 | "2025-01-15T10:30:00Z" |
| event_category | Single select | 事件分類 | "product_launch" |
| source_data_ids | Long text | 相關爬蟲資料編號(JSON) | "[776:12345, 776:12346, 776:12347]" |
| primary_source | Text | 主要消息來源 | "Binance Official Blog" |
| confidence_score | Number | 事件確信度 (0-100) | 95 |
| impact_score | Number | 影響力評分 (1-10) | 8 |
| urgency_score | Number | 緊急度評分 (1-10) | 7 |

### **狀態管理欄位**
| 欄位名稱 | 類型 | 說明 |
|---------|------|------|
| status | Single select | aggregating, analyzed, pipeline_created, skipped |
| content_strategy | Single select | flash_only, article_only, both, skip |
| assigned_pipeline_id | Text | Content Pipeline 記錄 ID |

### **分析結果欄位**
| 欄位名稱 | 類型 | 說明 |
|---------|------|------|
| event_summary | Long text | 綜合事件描述 |
| key_stakeholders | Text | 關鍵相關方 |
| market_implications | Long text | 市場影響分析 |
| background_context | Long text | 背景脈絡 |

## 🔗 **狀態流轉設計**

### **完整資料流**
```
Raw Crawled Data: pending → scraped → filtered
Today Events: new → aggregating → analyzed → pipeline_created/skipped
Content Pipeline: flash_ready/article_ready/both_ready → processing → published
```

### **觸發機制**
```python
# Workflow 1 觸發
monitor_raw_data_status_change('scraped')

# Workflow 2 觸發  
monitor_today_events_status_change('aggregating')
```

## 🛠️ **技術實現架構**

### **LangGraph 工作流結構**
```python
# Workflow 1: Event Processing
class EventProcessingWorkflow:
    def __init__(self):
        self.workflow = self._create_event_processing_graph()
    
    def _create_event_processing_graph(self):
        workflow = StateGraph(EventProcessingState)
        
        workflow.add_node("detect_event", self._detect_event)
        workflow.add_node("check_duplicates", self._check_duplicates)
        workflow.add_node("aggregate_event", self._aggregate_event)
        workflow.add_node("investigate_source", self._investigate_source)
        workflow.add_node("create_event", self._create_event)
        workflow.add_node("update_status", self._update_status)
        
        # 條件路由
        workflow.add_conditional_edges(
            "check_duplicates",
            self._route_duplicate_check,
            {
                "aggregate": "aggregate_event",
                "investigate": "investigate_source"
            }
        )
        
        return workflow.compile()

# Workflow 2: Strategy Decision  
class StrategyDecisionWorkflow:
    def __init__(self):
        self.workflow = self._create_strategy_graph()
    
    def _create_strategy_graph(self):
        workflow = StateGraph(StrategyState)
        
        workflow.add_node("analyze_events", self._analyze_events)
        workflow.add_node("optimize_portfolio", self._optimize_portfolio)
        workflow.add_node("decide_strategy", self._decide_strategy)
        workflow.add_node("create_pipeline", self._create_pipeline)
        
        return workflow.compile()
```

### **Baserow 整合設計**
```python
class TodayEventsClient:
    """今日事件表專用客戶端"""
    
    def create_event(self, event_data):
        """創建新事件記錄"""
        pass
    
    def update_event(self, event_id, additional_sources):
        """更新事件記錄，添加新的資料來源"""
        pass
    
    def search_similar_events(self, keywords, time_window):
        """搜尋相似事件"""
        pass
    
    def get_aggregating_events(self):
        """獲取待分析的事件"""
        pass
```

## 🎯 **關鍵設計決策**

### **1. 混合架構：ChromaDB + Baserow**

#### **核心問題分析**
- **每日 500+ 篇消息量**：純 Baserow 查詢效能不足
- **標題差異性大**：同一事件不同媒體標題差異極大，需要語意匹配
- **查詢複雜度**：繁瑣且大量的相似度檢查

#### **解決方案：RAG 主導，Baserow 輔助**

**ChromaDB 負責**（語意搜尋）：
```python
# 存儲事件的語意向量用於相似度檢查
{
    "document_id": "event_20250115_001",
    "content": "Binance 推出新的比特幣 ETF 產品，允許用戶直接交易...",
    "metadata": {
        "baserow_event_id": 123,  # 對應 Baserow 中的事件 ID
        "event_date": "2025-01-15",
        "category": "product_launch"
    }
}
```

**Baserow 負責**（結構化資料管理）：
```python
# Today Events Table - 完整事件資料
{
    "id": 123,
    "event_title": "Binance 推出比特幣 ETF 產品",
    "source_data_ids": "[776:12345, 776:12346, 776:12347]",  # 相關爬蟲資料
    "event_time": "2025-01-15T10:30:00Z",
    "primary_source": "Binance Official Blog",
    "impact_score": 8,
    "content_strategy": "both",
    "status": "pipeline_created"
}
```

#### **協作流程**
1. **ChromaDB 語意檢查**：新事件 → 向量搜尋 → 相似度 85% 以上認為同一事件
2. **Baserow 資料管理**：獲取完整事件詳情 → 更新來源列表 → 狀態管理
3. **雙向同步**：Baserow 更新時同步更新 ChromaDB 向量

### **2. 事件去重策略（更新）**
- **主要檢查**: ChromaDB 向量相似度搜尋（解決標題差異問題）
- **輔助管理**: Baserow 結構化資料查詢和更新
- **閾值設定**: 相似度 85% 以上認為同一事件

### **3. 深度挖掘策略**
- 利用現有的 Enhanced ReAct Agent
- 整合 Google Subgraph 研究能力
- 實現多層資訊驗證機制

### **4. 批量處理優化**
- Workflow 1: 即時響應，單筆處理（ChromaDB 快速檢查）
- Workflow 2: 批量分析，全局優化（Baserow 綜合管理）

### **5. 技術架構選擇**

#### **向量資料庫技術棧**
```python
# 推薦技術組合
ChromaDB + OpenAI Embeddings + LangChain 整合

# LangGraph 節點實現
class EventSimilarityNode:
    def __init__(self):
        self.vectorstore = Chroma(
            collection_name="today_events",
            embedding_function=OpenAIEmbeddings(),
            persist_directory="./chroma_data"  # 本地持久化
        )
        self.retriever = self.vectorstore.as_retriever(k=5)
```

#### **事件檢測流程**
```python
def check_event_duplication(new_scraped_data):
    # 1. ChromaDB：語意相似度檢查
    similar_events = chromadb.similarity_search_with_score(
        query=new_event_text,
        threshold=0.85
    )
    
    if similar_events:
        # 2. Baserow：獲取並更新完整事件資料
        event_id = similar_events[0].metadata["baserow_event_id"]
        baserow.update_event_sources(event_id, scraped_data.id)
    else:
        # 3. 創建新事件：Baserow + ChromaDB 同步
        new_event_id = baserow.create_today_event(event_data)
        chromadb.add_event_vector(new_event_id, event_content)
```

### **6. 資料同步策略**
- **寫入同步**：Baserow 更新時自動更新 ChromaDB 向量
- **一致性保證**：使用事務機制確保兩邊資料一致
- **錯誤恢復**：ChromaDB 失效時可回退到 Baserow 關鍵字查詢

### **7. 生產環境部署考量**

#### **ChromaDB 部署風險分析**
**❌ 本地部署風險**：
- **版本更新風險**：專案更新可能影響 ChromaDB 資料完整性
- **資料耦合問題**：向量資料庫與應用程式過度耦合
- **備份複雜性**：需要同時備份應用程式和向量資料

**✅ 獨立部署優勢**：
- **資料安全性**：向量資料庫獨立運行，不受應用更新影響
- **維運分離**：資料庫維運與應用部署分離管理
- **擴展彈性**：可獨立擴展向量資料庫資源
- **備份簡化**：獨立的備份和恢復策略

#### **建議部署架構**
```
主應用 (AI Editorial Engine) → Railway/其他雲端平台
    ↓ API 調用
ChromaDB 服務 → Railway 獨立實例
    ↓ 資料同步
Baserow → 現有 Railway 實例
```

#### **獨立 ChromaDB 服務設計**
```python
# 獨立的 ChromaDB 服務 API
class ChromaDBService:
    """獨立的向量資料庫服務"""
    
    def search_similar_events(self, event_text, threshold=0.85):
        """搜尋相似事件 API"""
        pass
    
    def add_event_vector(self, event_id, content, metadata):
        """添加事件向量 API"""
        pass
    
    def update_event_vector(self, event_id, new_content):
        """更新事件向量 API"""
        pass
    
    def health_check(self):
        """健康檢查 API"""
        pass
```

#### **主應用整合方式**
```python
# ai-editorial-engine 中的整合
class EventVectorClient:
    def __init__(self):
        self.chromadb_api_url = os.getenv("CHROMADB_SERVICE_URL")
        # 通過 HTTP API 調用獨立的 ChromaDB 服務
    
    def search_similar_events(self, event_text):
        response = requests.post(
            f"{self.chromadb_api_url}/search",
            json={"query": event_text, "threshold": 0.85}
        )
        return response.json()
```

## 📈 **擴展性考量**

### **效能優化**
- ChromaDB 獨立擴展，不受主應用限制
- 事件檢測使用快取機制
- 批量處理使用並行執行
- Baserow 查詢優化索引

### **準確性保證**
- 多層驗證機制
- 人工審核介面預留
- 錯誤處理和回滾機制
- ChromaDB 與 Baserow 雙重備份

### **維運安全性**
- **獨立部署**：ChromaDB 服務獨立於主應用
- **版本隔離**：主應用更新不影響向量資料
- **災難恢復**：獨立的備份和恢復機制
- **監控分離**：獨立的健康檢查和告警

## 🚀 **實施建議**

### **Phase 1: 基礎架構**
- 創建 Today Events Table（Baserow）
- 實現 Workflow 1 基礎功能（不含 RAG）
- 建立 Baserow 查詢邏輯

### **Phase 2: RAG 整合**
- 部署獨立 ChromaDB 服務
- 實現向量相似度檢查
- 整合雙資料庫同步機制

### **Phase 3: 智能優化**
- 實現 Workflow 2 策略決策
- 整合 Enhanced ReAct Agent
- 優化去重和聚合算法

### **Phase 4: 生產優化**
- 完善監控和告警機制
- 實現災難恢復方案
- 性能調優和擴展配置

---

**版本**: v1.0  
**創建日期**: 2025年1月  
**作者**: AI Architecture Team
