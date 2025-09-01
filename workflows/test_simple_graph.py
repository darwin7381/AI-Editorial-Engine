"""
最簡單的測試圖 - 用於驗證 LangGraph Studio
"""
from langgraph.graph import StateGraph, START, END
from typing_extensions import TypedDict
from langchain_core.messages import AIMessage

class SimpleState(TypedDict):
    message: str

def simple_node(state: SimpleState) -> SimpleState:
    return {"message": f"處理完成: {state['message']}"}

# 創建最簡單的圖
builder = StateGraph(SimpleState)
builder.add_node("process", simple_node)
builder.add_edge(START, "process")
builder.add_edge("process", END)

# 編譯圖（不使用任何 checkpointer）
graph = builder.compile()
