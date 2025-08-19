"""
ReAct Agent V2 - 完全按照 Google 標準實現
參考：https://github.com/google-gemini/gemini-fullstack-langgraph-quickstart

關鍵改進：
1. ✅ 使用 operator.add 狀態聚合機制
2. ✅ config_schema 配置架構
3. ✅ 動態 Send 機制並行處理
4. ✅ 多個專門狀態類
5. ✅ 分離的 prompt 管理
"""
import os
import logging
from typing import List, Dict, Any
from dotenv import load_dotenv

from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic

from langgraph.graph import StateGraph, START, END
from langgraph.types import Send

from agent.state import (
    OverallState,
    QueryGenerationState,
    ReflectionState,
    WebSearchState,
)
from agent.configuration import Configuration
from agent.tools_and_schemas import SearchQueryList, Reflection, tools
from agent.prompts import (
    get_current_date,
    query_writer_instructions,
    web_searcher_instructions,
    reflection_instructions,
    answer_instructions,
)
from agent.utils import (
    get_research_topic,
    assess_results_quality,
    analyze_coverage,
    identify_knowledge_gaps,
)

# 載入環境變數
load_dotenv()
logger = logging.getLogger(__name__)

def get_model(model_name: str = "gpt-4o"):
    """獲取 LLM 模型"""
    if "gpt" in model_name.lower() and os.getenv("OPENAI_API_KEY"):
        return ChatOpenAI(
            model=model_name,
            temperature=0.1
        )
    elif "claude" in model_name.lower() and os.getenv("ANTHROPIC_API_KEY"):
        return ChatAnthropic(
            model=model_name,
            temperature=0.1
        )
    else:
        # 默認使用 OpenAI
        return ChatOpenAI(
            model="gpt-4o",
            temperature=0.1
        )

# 節點函數 - 按照 Google 標準實現
def generate_query(state: OverallState, config: RunnableConfig) -> QueryGenerationState:
    """
    LangGraph 節點：基於用戶問題生成搜尋查詢
    
    使用結構化輸出生成優化的搜尋查詢進行網路研究
    """
    logger.info("🎯 開始生成搜尋查詢")
    
    configurable = Configuration.from_runnable_config(config)
    
    # 初始化狀態字段（如果不存在）
    initial_query_count = state.get("initial_search_query_count", configurable.number_of_initial_queries)
    max_loops = state.get("max_research_loops", configurable.max_research_loops)
    reasoning_model = state.get("reasoning_model", configurable.answer_model)
    research_loop_count = state.get("research_loop_count", 0)
    
    # 初始化 LLM
    llm = get_model(configurable.query_generator_model)
    structured_llm = llm.with_structured_output(SearchQueryList)
    
    # 格式化 prompt
    current_date = get_current_date()
    research_topic = get_research_topic(state["messages"])
    
    formatted_prompt = query_writer_instructions.format(
        current_date=current_date,
        research_topic=research_topic,
        number_queries=initial_query_count,
    )
    
    # 生成搜尋查詢
    try:
        result = structured_llm.invoke(formatted_prompt)
        logger.info(f"✅ 成功生成 {len(result.query)} 個搜尋查詢")
        
        return {"search_query": result.query}
    except Exception as e:
        logger.error(f"❌ 生成查詢失敗: {e}")
        # 回退策略
        fallback_queries = [f"{research_topic} 最新消息", f"{research_topic} 詳細信息", f"{research_topic} 相關報導"]
        return {"search_query": fallback_queries}

def continue_to_web_research(state: OverallState):
    """
    LangGraph 節點：將搜尋查詢發送到網路研究節點
    
    使用 Send 機制為每個搜尋查詢生成並行的網路研究節點
    """
    logger.info(f"🚀 準備並行處理 {len(state['search_query'])} 個搜尋查詢")
    
    return [
        Send("web_research", {"search_query": search_query, "id": int(idx)})
        for idx, search_query in enumerate(state["search_query"])
    ]

def web_research(state: WebSearchState, config: RunnableConfig) -> OverallState:
    """
    LangGraph 節點：執行網路研究
    
    使用搜尋和網頁讀取工具進行網路研究
    """
    query = state["search_query"]
    search_id = state["id"]
    
    logger.info(f"🔍 開始網路研究 (ID: {search_id}): {query}")
    
    try:
        # 使用工具進行搜尋
        from agent.tools_and_schemas import search_web, read_webpage
        
        # 執行搜尋
        search_result = search_web.invoke({"query": query})
        
        # 嘗試讀取前幾個相關網頁
        from agent.utils import extract_urls
        urls = extract_urls(search_result)[:3]  # 限制前3個URL避免過度請求
        
        web_contents = []
        for url in urls:
            try:
                content = read_webpage.invoke({"url": url})
                web_contents.append(content)
            except Exception as e:
                logger.warning(f"⚠️ 無法讀取 {url}: {e}")
        
        # 組合結果
        combined_result = f"搜尋查詢: {query}\n\n{search_result}"
        if web_contents:
            combined_result += f"\n\n網頁內容:\n" + "\n---\n".join(web_contents)
        
        logger.info(f"✅ 完成網路研究 (ID: {search_id})")
        
        return {
            "search_query": [query],
            "web_research_result": [combined_result],
            "sources_gathered": [{"query": query, "id": search_id, "content": combined_result}],
        }
        
    except Exception as e:
        logger.error(f"❌ 網路研究失敗 (ID: {search_id}): {e}")
        return {
            "search_query": [query],
            "web_research_result": [f"搜尋失敗: {str(e)}"],
            "sources_gathered": [],
        }

def reflection(state: OverallState, config: RunnableConfig) -> ReflectionState:
    """
    LangGraph 節點：識別知識缺口並生成後續查詢
    
    分析當前摘要以識別需要進一步研究的領域，並生成潛在的後續查詢
    """
    logger.info("🤔 開始反思分析")
    
    configurable = Configuration.from_runnable_config(config)
    
    # 增加研究循環計數
    current_loop = state.get("research_loop_count", 0) + 1
    reasoning_model = state.get("reasoning_model", configurable.reflection_model)
    
    # 格式化 prompt
    current_date = get_current_date()
    research_topic = get_research_topic(state["messages"])
    summaries = "\n\n---\n\n".join(state.get("web_research_result", []))
    
    formatted_prompt = reflection_instructions.format(
        current_date=current_date,
        research_topic=research_topic,
        summaries=summaries,
    )
    
    # 初始化推理模型
    llm = get_model(reasoning_model)
    structured_llm = llm.with_structured_output(Reflection)
    
    try:
        result = structured_llm.invoke(formatted_prompt)
        
        logger.info(f"📊 反思結果: {'足夠' if result.is_sufficient else '不足夠'}")
        if not result.is_sufficient:
            logger.info(f"🔍 識別到知識缺口: {result.knowledge_gap}")
            logger.info(f"📝 建議後續查詢: {len(result.follow_up_queries)} 個")
        
        return {
            "is_sufficient": result.is_sufficient,
            "knowledge_gap": result.knowledge_gap,
            "follow_up_queries": result.follow_up_queries,
            "research_loop_count": current_loop,
            "number_of_ran_queries": len(state.get("search_query", [])),
        }
        
    except Exception as e:
        logger.error(f"❌ 反思分析失敗: {e}")
        # 回退策略：假設信息足夠
        return {
            "is_sufficient": True,
            "knowledge_gap": "分析失敗，假設信息足夠",
            "follow_up_queries": [],
            "research_loop_count": current_loop,
            "number_of_ran_queries": len(state.get("search_query", [])),
        }

def evaluate_research(state: ReflectionState, config: RunnableConfig):
    """
    LangGraph 路由函數：決定研究流程的下一步
    
    根據配置的最大研究循環次數，控制研究循環，決定是否繼續收集信息或完成摘要
    """
    configurable = Configuration.from_runnable_config(config)
    max_research_loops = (
        state.get("max_research_loops")
        if state.get("max_research_loops") is not None
        else configurable.max_research_loops
    )
    
    current_loop = state["research_loop_count"]
    is_sufficient = state["is_sufficient"]
    
    logger.info(f"🎯 評估研究進度: 循環 {current_loop}/{max_research_loops}, 足夠: {is_sufficient}")
    
    if is_sufficient or current_loop >= max_research_loops:
        logger.info("✅ 研究完成，準備生成最終答案")
        return "finalize_answer"
    else:
        logger.info(f"🔄 繼續研究，執行 {len(state['follow_up_queries'])} 個後續查詢")
        # 關鍵：使用 Send 機制動態生成並行查詢
        return [
            Send(
                "web_research",
                {
                    "search_query": follow_up_query,
                    "id": state["number_of_ran_queries"] + int(idx),
                },
            )
            for idx, follow_up_query in enumerate(state["follow_up_queries"])
        ]

def finalize_answer(state: OverallState, config: RunnableConfig):
    """
    LangGraph 節點：完成研究摘要
    
    準備最終輸出，去重和格式化來源，然後將它們與運行摘要結合
    """
    logger.info("📝 開始生成最終答案")
    
    configurable = Configuration.from_runnable_config(config)
    reasoning_model = state.get("reasoning_model") or configurable.answer_model
    
    # 格式化 prompt
    current_date = get_current_date()
    research_topic = get_research_topic(state["messages"])
    summaries = "\n---\n\n".join(state.get("web_research_result", []))
    
    formatted_prompt = answer_instructions.format(
        current_date=current_date,
        research_topic=research_topic,
        summaries=summaries,
    )
    
    # 初始化推理模型
    llm = get_model(reasoning_model)
    
    try:
        result = llm.invoke(formatted_prompt)
        
        logger.info("✅ 成功生成最終答案")
        
        return {
            "messages": [AIMessage(content=result.content)],
            "sources_gathered": state.get("sources_gathered", []),
        }
        
    except Exception as e:
        logger.error(f"❌ 生成最終答案失敗: {e}")
        return {
            "messages": [AIMessage(content=f"抱歉，生成答案時發生錯誤: {str(e)}")],
            "sources_gathered": state.get("sources_gathered", []),
        }

# 創建 Agent 圖 - 按照 Google 標準
logger.info("🏗️ 開始構建 ReAct Agent V2")

builder = StateGraph(OverallState, config_schema=Configuration)

# 定義節點
builder.add_node("generate_query", generate_query)
builder.add_node("web_research", web_research)
builder.add_node("reflection", reflection)
builder.add_node("finalize_answer", finalize_answer)

# 設置入口點
builder.add_edge(START, "generate_query")

# 添加條件邊以繼續並行分支中的搜尋查詢
builder.add_conditional_edges(
    "generate_query", continue_to_web_research, ["web_research"]
)

# 反思網路研究
builder.add_edge("web_research", "reflection")

# 評估研究
builder.add_conditional_edges(
    "reflection", evaluate_research, ["web_research", "finalize_answer"]
)

# 完成答案
builder.add_edge("finalize_answer", END)

# 編譯圖
app = builder.compile(name="react-agent-v2")

logger.info("✅ ReAct Agent V2 構建完成")

__all__ = ["app"]
