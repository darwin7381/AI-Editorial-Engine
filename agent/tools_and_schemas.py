"""
Tools and Schemas - 按照 Google 標準實現
參考：https://github.com/google-gemini/gemini-fullstack-langgraph-quickstart
"""
from typing import List
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_community.document_loaders import WebBaseLoader
import logging

logger = logging.getLogger(__name__)

# Pydantic 模型用於結構化輸出
class SearchQueryList(BaseModel):
    """搜尋查詢列表"""
    query: List[str] = Field(
        description="用於網路研究的搜尋查詢列表"
    )
    rationale: str = Field(
        description="為什麼這些查詢與研究主題相關的簡要解釋"
    )

class Reflection(BaseModel):
    """反思結果"""
    is_sufficient: bool = Field(
        description="提供的摘要是否足以回答用戶問題"
    )
    knowledge_gap: str = Field(
        description="缺少什麼信息或需要澄清的描述"
    )
    follow_up_queries: List[str] = Field(
        description="解決知識缺口的後續查詢列表"
    )

# 工具定義
@tool
def search_web(query: str) -> str:
    """搜尋網路資訊 - 標準實現無域名限制"""
    try:
        logger.info(f"🔍 執行搜尋: {query}")
        search_tool = TavilySearchResults(max_results=10)
        results = search_tool.invoke(query)
        
        if not results:
            return f"沒有找到關於 '{query}' 的搜尋結果"
        
        formatted_results = f"搜尋結果 '{query}' (共 {len(results)} 個):\n\n"
        for i, result in enumerate(results, 1):
            formatted_results += f"{i}. {result.get('title', '無標題')}\n"
            formatted_results += f"   網址: {result.get('url', '無網址')}\n"
            formatted_results += f"   摘要: {result.get('content', '無內容')}\n\n"
        
        return formatted_results
        
    except Exception as e:
        logger.error(f"搜尋失敗: {e}")
        return f"搜尋失敗: {str(e)}"

@tool
def read_webpage(url: str) -> str:
    """讀取網頁內容 - 標準實現無長度限制"""
    try:
        logger.info(f"📖 讀取網頁: {url}")
        loader = WebBaseLoader(url)
        docs = loader.load()
        
        if not docs:
            return f"無法從 {url} 載入內容"
        
        doc = docs[0]
        content = doc.page_content
        
        result = f"網頁內容 ({url}):\n"
        if hasattr(doc, 'metadata') and doc.metadata:
            if 'title' in doc.metadata:
                result += f"標題: {doc.metadata['title']}\n"
            result += "\n"
        
        result += content
        return result
        
    except Exception as e:
        logger.error(f"讀取網頁失敗: {e}")
        return f"讀取網頁失敗 ({url}): {str(e)}"

# 工具列表
tools = [search_web, read_webpage]






