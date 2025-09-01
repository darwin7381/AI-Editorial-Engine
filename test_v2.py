#!/usr/bin/env python3
"""
測試 ReAct Agent V2 - 按照 Google 標準
"""
from langchain_core.messages import HumanMessage
from workflows.react_agent_v2 import app

def test_v2_agent():
    """測試 V2 Agent 的基本功能"""
    print("🧪 測試 ReAct Agent V2")
    
    # 按照 Google 範例的初始狀態格式
    initial_state = {
        "messages": [HumanMessage(content="請幫我找到動區昨天發布的文章，至少要20篇")],
        "initial_search_query_count": 3,
        "max_research_loops": 2,
        "reasoning_model": "gpt-4o",
    }
    
    print("📝 初始狀態:")
    for key, value in initial_state.items():
        if key == "messages":
            print(f"  {key}: [{value[0].content}]")
        else:
            print(f"  {key}: {value}")
    
    print("\n🚀 開始執行 Agent...")
    
    try:
        # 執行第一步：生成查詢
        result = app.invoke(initial_state)
        
        print("✅ Agent 執行完成")
        print(f"📊 最終狀態包含的鍵: {list(result.keys())}")
        
        if "messages" in result:
            final_message = result["messages"][-1]
            print(f"🎯 最終回答: {final_message.content[:200]}...")
            
        if "sources_gathered" in result:
            print(f"📚 收集的來源數量: {len(result['sources_gathered'])}")
            
        return True
        
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_v2_agent()
    if success:
        print("\n🎉 V2 Agent 測試成功！")
    else:
        print("\n💥 V2 Agent 測試失敗！")




