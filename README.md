# 🤖 Kripto Saat AI Editorial Engine

基於 LangChain 生態系統的智能編輯引擎，用於自動化內容過濾、分析和編輯工作流程。

## 📋 **專案概覽**

本專案是 Kripto Saat AI 編輯部系統的核心引擎，負責：

1. **智能內容過濾**：從爬蟲系統獲取的原始內容中篩選出值得報導的事件
2. **多層資訊驗證**：通過 Baserow 資料 + 大量網路搜尋核實，確保 100% 準確性
3. **AI 編輯工作流程**：自動化執行多層資訊蒐集、核實、研究、寫作、審稿等專業媒體流程
4. **內容發布協調**：將編輯完成的內容發布到 WordPress 和 StrAPI 系統

## 🏗️ **技術架構**

### 核心技術棧
- **Python 3.12** + **uv** 套件管理
- **LangGraph**：狀態圖工作流程引擎
- **LangGraph Platform**：企業級部署和狀態持久化
- **LangGraph Studio**：可視化調試和開發工具
- **LangServe**：API 部署和服務化
- **LangSmith**：監控和調試平台
- **FastAPI**：高性能 Web 框架
- **Baserow**：主要資料存儲 (Single Source of Truth)
- **PostgreSQL**：LangGraph Platform 狀態持久化

### 架構設計
```
[Baserow 原始內容] → [Filter Workflow] → [Editorial Workflows] → [WordPress/StrAPI]
        ↓                    ↓                    ↓                    ↓
   事件聚合篩選    多層資訊蒐集核實    專業媒體級編輯流程    發布快取更新
                     ↓
              [網路搜尋驗證] → [多層連結爬取] → [交叉核實] → [100% 準確性]
```

## 📁 **專案結構**

```
ai-editorial-engine/
├── src/ai_editorial_engine/    # 主要源代碼
│   ├── core/                   # 核心模組（配置、日誌、異常）
│   ├── models/                 # 資料模型
│   ├── integrations/           # 外部系統整合
│   ├── agents/                 # AI 代理模組
│   ├── workflows/              # LangGraph 工作流程
│   ├── api/                    # LangServe API
│   ├── monitoring/             # LangSmith 監控
│   └── utils/                  # 工具模組
├── tests/                      # 測試目錄
├── scripts/                    # 部署和維護腳本
├── docs/                       # 文檔
└── docker/                     # Docker 配置
```

## 🔄 **工作流程**

### 1. Filter Workflow（過濾工作流程）
- **事件聚合**：將相似的新聞事件合併
- **內容篩選**：根據新聞價值和相關性篩選
- **優先級排序**：為事件分配處理優先級
- **策略決策**：決定生成快訊、文章或兩者

### 2. Flash Workflow（快訊工作流程）
- **事實核查**：驗證消息來源和真實性
- **快速寫作**：生成簡潔準確的快訊內容
- **品質審核**：確保內容符合媒體標準
- **發布協調**：發布到 StrAPI 並更新快取

### 3. Article Workflow（文章工作流程）
- **深度研究**：收集背景資料和相關信息
- **寫作計畫**：制定文章結構和角度
- **內容創作**：生成深度分析文章
- **封面生成**：創建相關的封面圖片
- **編輯審稿**：多層次品質控制
- **發布協調**：發布到 WordPress 並更新快取

## 🚀 **快速開始**

### 環境準備
```bash
# 1. 確保已安裝 uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# 2. 克隆專案並進入目錄
cd ai-editorial-engine

# 3. 安裝依賴
uv sync

# 4. 配置環境變數
cp .env.example .env
# 編輯 .env 文件，填入必要的 API keys 和配置
```

### 啟動服務

#### 開發模式 (本地)
```bash
# 啟動 PostgreSQL (使用 Docker)
docker-compose up postgres -d

# 開發模式啟動主服務
uv run python -m ai_editorial_engine.api.main

# 或使用 uvicorn
uv run uvicorn ai_editorial_engine.api.main:app --reload --host 0.0.0.0 --port 8000
```

#### 生產模式 (Docker)
```bash
# 啟動完整服務堆疊
docker-compose up -d

# 查看服務狀態
docker-compose ps

# 查看日誌
docker-compose logs -f ai-editorial-engine
```

#### 調試模式 (包含管理界面)
```bash
# 啟動所有服務包含管理界面
docker-compose --profile debug up -d

# 訪問管理界面
# pgAdmin: http://localhost:8082
```

### API 端點
- **Filter API**: `http://localhost:8000/filter/`
- **Flash Editorial**: `http://localhost:8000/editorial/flash/`
- **Article Editorial**: `http://localhost:8000/editorial/article/`
- **API 文檔**: `http://localhost:8000/docs`
- **健康檢查**: `http://localhost:8000/health`

## 📊 **監控和調試**

### LangSmith 整合
- **實時追蹤**：所有工作流程執行狀態
- **性能分析**：Token 使用量、響應時間統計
- **品質監控**：內容品質評分和趨勢分析
- **錯誤診斷**：詳細的錯誤日誌和堆棧追蹤

### 健康檢查
```bash
# 檢查系統狀態
curl http://localhost:8000/health

# 檢查工作流程狀態
curl http://localhost:8000/health/workflows
```

## 🔧 **開發指南**

### 添加新的 AI 代理
1. 在 `src/ai_editorial_engine/agents/` 中創建新的代理類
2. 繼承 `BaseAgent` 類並實現必要方法
3. 在相應的工作流程中整合新代理

### 創建新的工作流程
1. 在 `src/ai_editorial_engine/workflows/` 中創建新的工作流程類
2. 使用 LangGraph 定義狀態和節點
3. 在 API 中添加對應的端點

### 測試
```bash
# 運行所有測試
uv run pytest

# 運行特定測試
uv run pytest tests/unit/test_workflows.py

# 運行整合測試
uv run pytest tests/integration/
```

## 🔗 **系統整合**

### 與現有系統的整合
- **爬蟲系統**：通過 Baserow API 獲取原始內容
- **WordPress**：使用 WP REST API 發布文章
- **StrAPI**：使用 StrAPI V5 API 發布快訊
- **Cloudflare**：發布後自動觸發快取清理

### 資料流轉
```
Crawler → Baserow → Filter → Editorial → Publishing → Cache Update
```

## 📝 **配置說明**

### 環境變數
```env
# LLM 提供商
OPENAI_API_KEY=your_openai_api_key
ANTHROPIC_API_KEY=your_anthropic_api_key

# Baserow 整合
BASEROW_API_URL=https://your-baserow-instance.com
BASEROW_API_TOKEN=your_baserow_token

# WordPress 整合
WORDPRESS_API_URL=https://kriptosaat.com/wp-json/wp/v2
WORDPRESS_USERNAME=your_wp_username
WORDPRESS_APP_PASSWORD=your_wp_app_password

# StrAPI 整合
STRAPI_API_URL=https://your-strapi-instance.com/api
STRAPI_API_TOKEN=your_strapi_token

# LangSmith 監控
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langsmith_api_key
LANGCHAIN_PROJECT=kripto-saat-editorial
```

## 🚀 **部署**

### Docker 部署
```bash
# 構建映像
docker build -t ai-editorial-engine .

# 運行容器
docker run -p 8000:8000 --env-file .env ai-editorial-engine
```

### Docker Compose
```bash
docker-compose up -d
```

## 📈 **性能和擴展**

### 性能指標
- **處理速度**：每分鐘處理 50+ 個事件
- **響應時間**：API 響應時間 < 2 秒
- **準確性**：內容品質評分 > 8.5/10
- **可用性**：系統可用性 > 99.5%

### 擴展策略
- **水平擴展**：支援多實例部署
- **負載均衡**：FastAPI + Nginx/Traefik
- **快取策略**：Redis 快取中間結果
- **監控告警**：基於 LangSmith 的實時監控

## 🤝 **貢獻指南**

1. Fork 專案
2. 創建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交變更 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 開啟 Pull Request

## 📄 **許可證**

此專案採用 MIT 許可證 - 詳見 [LICENSE](LICENSE) 文件

## 🆘 **支援**

如有問題或需要支援，請：
1. 查看 [文檔](docs/)
2. 提交 [Issue](https://github.com/your-repo/ai-editorial-engine/issues)
3. 聯繫開發團隊

---

**Made with ❤️ by Kripto Saat Team**
