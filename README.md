# AI Editorial Engine

基於 LangGraph 的 AI 編輯引擎，專為 Kripto Saat 新聞媒體設計。

## 🚀 功能特點

- **Filter Workflow**: 內容篩選和優先級排序
- **Editorial Workflow**: 完整編輯流程（研究、撰寫、審核）
- **ReAct Agent**: 多輪推理和行動的智能代理
- **Multi-Layer Research**: 深度信息收集和驗證
- **LangGraph Studio**: 視覺化開發和調試

## 🏗️ 架構

### 核心組件

1. **LangGraph**: 狀態管理和工作流引擎
2. **ReAct Framework**: 推理-行動循環
3. **Baserow Integration**: 數據存儲和狀態管理
4. **Tavily Search**: 網路搜尋和信息收集

### 工作流

- **Filter Workflow**: 篩選原始內容
- **Editorial Workflow**: 編輯和發布流程

## 🛠️ 技術棧

- **Python 3.12+**: 主要開發語言
- **LangChain/LangGraph**: AI 工作流框架
- **FastAPI**: Web API 框架
- **Baserow**: 數據存儲
- **Docker**: 容器化部署
- **uv**: Python 包管理器

## 📦 安裝

```bash
# 安裝依賴
uv install

# 設置環境變數
cp .env.example .env
# 編輯 .env 文件，添加 API keys

# 啟動開發服務器
uv run langgraph dev --host 127.0.0.1 --port 2024 --no-browser
```

## 🎯 使用方式

### LangGraph Studio

1. 訪問: https://smith.langchain.com/studio/?baseUrl=http://127.0.0.1:2024
2. 選擇工作流：
   - `react_agent_google_standard`: 標準研究代理
   - `react_agent_v2_simple`: 簡化版本
   - `filter_workflow`: 內容篩選
3. 使用 Chat 或 Graph 模式測試

### API 使用

```python
from workflows.react_agent_google_standard import graph
from langchain_core.messages import HumanMessage

state = {
    "messages": [HumanMessage(content="您的問題")],
    "initial_search_query_count": 3,
    "max_research_loops": 2,
    "reasoning_model": "gpt-4o",
}

result = graph.invoke(state)
print(result["messages"][-1].content)
```

## 🔧 配置

### 環境變數

```bash
# LLM API Keys
OPENAI_API_KEY=your_openai_key
ANTHROPIC_API_KEY=your_anthropic_key
TAVILY_API_KEY=your_tavily_key

# Baserow 配置
BASEROW_API_URL=https://base.blocktempo.ai
BASEROW_API_TOKEN=your_baserow_token
```

## 📚 文檔

- [架構文檔](ARCHITECTURE.md)
- [實施指南](IMPLEMENTATION_GUIDE.md)
- [ReAct Agent 分析報告](ReAct_Agent_分析報告.md)

## 🤝 貢獻

1. Fork 專案
2. 創建功能分支
3. 提交更改
4. 創建 Pull Request

## 📄 許可證

MIT License

## 🙏 致謝

基於 Google Gemini LangGraph Quickstart 項目的架構和最佳實踐。