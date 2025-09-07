"""
Utility Functions - 按照 Google 標準實現
參考：https://github.com/google-gemini/gemini-fullstack-langgraph-quickstart
"""
from typing import List, Dict, Any
from langchain_core.messages import BaseMessage

def get_research_topic(messages: List[BaseMessage]) -> str:
    """從消息中提取研究主題"""
    if not messages:
        return "未指定主題"
    
    # 獲取最後一個用戶消息
    for msg in reversed(messages):
        if hasattr(msg, 'content') and msg.content:
            return str(msg.content)
    
    return "未指定主題"

def extract_urls(search_result: str) -> List[str]:
    """從搜尋結果中提取 URL"""
    urls = []
    lines = search_result.split('\n')
    
    for line in lines:
        if '網址:' in line:
            url = line.split('網址:')[-1].strip()
            if url and url != '無網址':
                urls.append(url)
    
    return urls

def format_sources(sources: List[Dict[str, Any]]) -> str:
    """格式化來源信息"""
    if not sources:
        return "無來源信息"
    
    formatted = "參考來源：\n"
    for i, source in enumerate(sources, 1):
        title = source.get('title', '無標題')
        url = source.get('url', '無網址')
        formatted += f"{i}. {title}\n   {url}\n"
    
    return formatted

def assess_results_quality(results: List[str]) -> Dict[str, Any]:
    """評估搜尋結果品質"""
    if not results:
        return {"quality_score": 0.0, "completeness": 0.0, "relevance": 0.0}
    
    # 簡單的品質評估邏輯
    total_length = sum(len(result) for result in results)
    avg_length = total_length / len(results)
    
    # 基於內容長度和數量的簡單評分
    quality_score = min(1.0, avg_length / 1000)  # 假設1000字符為高品質
    completeness = min(1.0, len(results) / 5)    # 假設5個結果為完整
    relevance = 0.8  # 簡化的相關性評分
    
    return {
        "quality_score": quality_score,
        "completeness": completeness,
        "relevance": relevance,
        "total_results": len(results),
        "avg_length": avg_length
    }

def analyze_coverage(results: List[str], requirements: Dict[str, Any]) -> Dict[str, Any]:
    """分析搜尋結果的覆蓋範圍"""
    if not results:
        return {"completeness": 0.0, "coverage_areas": [], "missing_areas": ["所有內容"]}
    
    # 簡化的覆蓋範圍分析
    total_content = " ".join(results).lower()
    
    # 檢查是否包含時間相關信息
    time_keywords = ["昨天", "今天", "最新", "2025", "2024"]
    has_time_info = any(keyword in total_content for keyword in time_keywords)
    
    # 檢查內容豐富度
    content_richness = len(set(total_content.split())) / 100  # 獨特詞彙數
    
    completeness = min(1.0, (0.5 if has_time_info else 0) + min(0.5, content_richness))
    
    return {
        "completeness": completeness,
        "has_time_info": has_time_info,
        "content_richness": content_richness,
        "coverage_areas": ["基本信息", "時間信息"] if has_time_info else ["基本信息"],
        "missing_areas": [] if completeness > 0.8 else ["詳細信息", "多角度分析"]
    }

def identify_knowledge_gaps(results: List[str], requirements: Dict[str, Any]) -> List[str]:
    """識別知識缺口"""
    if not results:
        return ["缺少所有相關信息"]
    
    gaps = []
    total_content = " ".join(results).lower()
    
    # 檢查常見的知識缺口
    if "價格" in str(requirements.get("user_intent", "")).lower() and "價格" not in total_content:
        gaps.append("缺少價格信息")
    
    if "數量" in str(requirements.get("user_intent", "")).lower() and len(results) < 10:
        gaps.append("需要更多相關文章")
    
    if "最新" in str(requirements.get("user_intent", "")).lower():
        time_keywords = ["昨天", "今天", "2025年8月"]
        if not any(keyword in total_content for keyword in time_keywords):
            gaps.append("缺少最新時間信息")
    
    return gaps if gaps else ["信息基本完整"]






