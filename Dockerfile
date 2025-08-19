# 使用官方 Python 3.12 鏡像
FROM python:3.12-slim

# 設置工作目錄
WORKDIR /app

# 安裝系統依賴
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 安裝 uv (快速 Python 套件管理器)
RUN pip install uv

# 複製 pyproject.toml 和 uv.lock 先安裝依賴
COPY pyproject.toml uv.lock ./

# 使用 uv 安裝依賴
RUN uv sync --frozen

# 複製專案檔案
COPY . .

# 安裝專案本身和 LangGraph CLI
RUN uv pip install -e . && \
    uv pip install "langgraph-cli[inmem]"

# 暴露 LangGraph 服務端口
EXPOSE 2024

# 設置環境變數
ENV PYTHONPATH=/app
ENV LANGCHAIN_TRACING_V2=true

# 啟動 LangGraph 服務器
CMD ["/bin/bash", "-c", ". .venv/bin/activate && langgraph dev --host 0.0.0.0 --port 2024"]
