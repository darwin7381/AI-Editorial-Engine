"""
ReAct Agent V2 Fixed - 完全按照 Google 標準實現，支持 Chat 功能
參考：https://github.com/google-gemini/gemini-fullstack-langgraph-quickstart

關鍵修正：
1. ✅ 支持 LangGraph Studio Chat 功能
2. ✅ 正確的狀態初始化和默認值
3. ✅ 完全符合 Google 的實現模式
"""
import os
import logging
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic

from langgraph.graph import StateGraph, START, END
from langgraph.types import Send
from typing_extensions import Annotated
import operator
from langgraph.graph import add_messages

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
    extract_urls,
)

# 載入環境變數
load_dotenv()
logger = logging.getLogger(__name__)

# 狀態定義 - 完全按照 Google 標準
class OverallState(dict):
    """主要狀態 - 支持動態字段添加"""
    messages: Annotated[list, add_messages]
    search_query: Annotated[list, operator.add]
    web_research_result: Annotated[list, operator.add]
    sources_gathered: Annotated[list, operator.add]

class QueryGenerationState(dict):
    search_query: List[str]

class ReflectionState(dict):
    is_sufficient: bool
    knowledge_gap: str
    follow_up_queries: Annotated[list, operator.add]
    research_loop_count: int
    number_of_ran_queries: int

class WebSearchState(dict):
    search_query: str
    id: int

def get_model(model_name: str = "gpt-4o"):
    """獲取 LLM 模型"""
    if "gpt" in model_name.lower() and os.getenv("OPENAI_API_KEY"):
        return ChatOpenAI(model=model_name, temperature=0.1)
    elif "claude" in model_name.lower() and os.getenv("ANTHROPIC_API_KEY"):
        return ChatAnthropic(model=model_name, temperature=0.1)
    else:
        return ChatOpenAI(model="gpt-4o", temperature=0.1)

# 節點函數
def generate_query(state: OverallState, config: RunnableConfig) -> QueryGenerationState:
    """生成搜尋查詢"""
    logger.info("🎯 開始生成搜尋查詢")
    
    configurable = Configuration.from_runnable_config(config)
    
    # 確保狀態字段存在
    if "initial_search_query_count" not in state:
        state["initial_search_query_count"] = configurable.number_of_initial_queries
    if "max_research_loops" not in state:
        state["max_research_loops"] = configurable.max_research_loops
    if "research_loop_count" not in state:
        state["research_loop_count"] = 0
    if "reasoning_model" not in state:
        state["reasoning_model"] = configurable.answer_model
    
    # 初始化 LLM
    llm = get_model(configurable.query_generator_model)
    structured_llm = llm.with_structured_output(SearchQueryList)
    
    # 格式化 prompt
    current_date = get_current_date()
    research_topic = get_research_topic(state["messages"])
    
    formatted_prompt = query_writer_instructions.format(
        current_date=current_date,
        research_topic=research_topic,
        number_queries=state["initial_search_query_count"],
    )
    
    try:
        result = structured_llm.invoke(formatted_prompt)
        logger.info(f"✅ 成功生成 {len(result.query)} 個搜尋查詢")
        return {"search_query": result.query}
    except Exception as e:
        logger.error(f"❌ 生成查詢失敗: {e}")
        research_topic = get_research_topic(state["messages"])
        fallback_queries = [f"{research_topic} 最新消息", f"{research_topic} 詳細信息"]
        return {"search_query": fallback_queries}

def continue_to_web_research(state: OverallState):
    """發送搜尋查詢到並行研究節點"""
    logger.info(f"🚀 準備並行處理 {len(state['search_query'])} 個搜尋查詢")
    return [
        Send("web_research", {"search_query": search_query, "id": int(idx)})
        for idx, search_query in enumerate(state["search_query"])
    ]

def web_research(state: WebSearchState, config: RunnableConfig) -> OverallState:
    """執行網路研究"""
    query = state["search_query"]
    search_id = state["id"]
    
    logger.info(f"🔍 開始網路研究 (ID: {search_id}): {query}")
    
    try:
        from agent.tools_and_schemas import search_web, read_webpage
        
        # 執行搜尋
        search_result = search_web.invoke({"query": query})
        
        # 讀取前2個相關網頁
        urls = extract_urls(search_result)[:2]
        web_contents = []
        
        for url in urls:
            try:
                content = read_webpage.invoke({"url": url})
                web_contents.append(content[:1000])  # 限制長度避免token溢出
            except Exception as e:
                logger.warning(f"⚠️ 無法讀取 {url}: {e}")
        
        # 組合結果
        combined_result = f"搜尋查詢: {query}\n\n{search_result}"
        if web_contents:
            combined_result += f"\n\n網頁內容摘要:\n" + "\n---\n".join(web_contents)
        
        logger.info(f"✅ 完成網路研究 (ID: {search_id})")
        
        return {
            "search_query": [query],
            "web_research_result": [combined_result],
            "sources_gathered": [{"query": query, "id": search_id}],
        }
        
    except Exception as e:
        logger.error(f"❌ 網路研究失敗 (ID: {search_id}): {e}")
        return {
            "search_query": [query],
            "web_research_result": [f"搜尋失敗: {str(e)}"],
            "sources_gathered": [],
        }

def reflection(state: OverallState, config: RunnableConfig) -> ReflectionState:
    """反思和知識缺口分析"""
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
        
        return {
            "is_sufficient": result.is_sufficient,
            "knowledge_gap": result.knowledge_gap,
            "follow_up_queries": result.follow_up_queries,
            "research_loop_count": current_loop,
            "number_of_ran_queries": len(state.get("search_query", [])),
        }
        
    except Exception as e:
        logger.error(f"❌ 反思分析失敗: {e}")
        return {
            "is_sufficient": True,
            "knowledge_gap": "分析失敗",
            "follow_up_queries": [],
            "research_loop_count": current_loop,
            "number_of_ran_queries": len(state.get("search_query", [])),
        }

def evaluate_research(state: ReflectionState, config: RunnableConfig):
    """評估研究並決定下一步"""
    configurable = Configuration.from_runnable_config(config)
    max_research_loops = configurable.max_research_loops
    
    current_loop = state["research_loop_count"]
    is_sufficient = state["is_sufficient"]
    
    logger.info(f"🎯 評估研究進度: 循環 {current_loop}/{max_research_loops}, 足夠: {is_sufficient}")
    
    if is_sufficient or current_loop >= max_research_loops:
        logger.info("✅ 研究完成，準備生成最終答案")
        return "finalize_answer"
    else:
        logger.info(f"🔄 繼續研究，執行 {len(state['follow_up_queries'])} 個後續查詢")
        return [
            Send("web_research", {
                "search_query": follow_up_query,
                "id": state["number_of_ran_queries"] + int(idx),
            })
            for idx, follow_up_query in enumerate(state["follow_up_queries"])
        ]

def finalize_answer(state: OverallState, config: RunnableConfig):
    """生成最終答案"""
    logger.info("📝 開始生成最終答案")
    
    configurable = Configuration.from_runnable_config(config)
    reasoning_model = state.get("reasoning_model", configurable.answer_model)
    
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
        }
        
    except Exception as e:
        logger.error(f"❌ 生成最終答案失敗: {e}")
        return {
            "messages": [AIMessage(content=f"抱歉，生成答案時發生錯誤: {str(e)}")],
        }

# 創建 Agent 圖
logger.info("🏗️ 開始構建 ReAct Agent V2 Fixed")

builder = StateGraph(OverallState, config_schema=Configuration)

# 定義節點
builder.add_node("generate_query", generate_query)
builder.add_node("web_research", web_research)
builder.add_node("reflection", reflection)
builder.add_node("finalize_answer", finalize_answer)

# 設置流程
builder.add_edge(START, "generate_query")
builder.add_conditional_edges("generate_query", continue_to_web_research, ["web_research"])
builder.add_edge("web_research", "reflection")
builder.add_conditional_edges("reflection", evaluate_research, ["web_research", "finalize_answer"])
builder.add_edge("finalize_answer", END)

# 編譯圖
app = builder.compile(name="react-agent-v2-fixed")

logger.info("✅ ReAct Agent V2 Fixed 構建完成")

__all__ = ["app"]
