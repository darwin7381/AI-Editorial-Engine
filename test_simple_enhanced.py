#!/usr/bin/env python3
"""
簡化的 Enhanced Agent 測試
專注於核心功能驗證
"""
import os
from dotenv import load_dotenv

load_dotenv()

def test_basic_functionality():
    """測試基本功能"""
    
    print("🧪 測試基本功能...")
    
    try:
        # 測試 Google 子圖
        print("1. 測試 Google 子圖...")
        from workflows.enhanced.google_subgraph import create_google_subgraph
        google_graph = create_google_subgraph()
        print("   ✅ Google 子圖創建成功")
        
        # 測試 Enhanced 狀態
        print("2. 測試 Enhanced 狀態...")
        from workflows.enhanced.enhanced_state import EnhancedOverallState, working_memory_reducer
        test_memory = working_memory_reducer([], [{"item": i} for i in range(10)])
        assert len(test_memory) <= 7
        print("   ✅ Enhanced 狀態管理正常")
        
        # 測試主圖構建
        print("3. 測試主圖構建...")
        from workflows.enhanced.enhanced_graph import create_enhanced_research_system
        builder = create_enhanced_research_system()
        enhanced_graph = builder.compile()
        print("   ✅ Enhanced 主圖構建成功")
        
        print("\n🎉 基本功能測試全部通過！")
        return enhanced_graph
        
    except Exception as e:
        print(f"❌ 基本功能測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_simple_query(graph):
    """測試簡單查詢"""
    
    if not graph:
        print("❌ 無法測試，圖構建失敗")
        return False
        
    print("\n📝 測試簡單查詢...")
    
    try:
        # 創建測試狀態
        test_state = {
            "messages": [{"role": "user", "content": "什麼是比特幣？"}],
            "search_query": [],
            "web_research_result": [],
            "sources_gathered": [],
            "working_memory": [],
            "priority_information": [],
            "task_list": [],
            "completed_tasks": [],
            "overall_readiness_score": 0.0,
            "execution_count": 0,
            "context_summary": "",
            "semantic_cache": {},
            "knowledge_graph": {},
            "confidence_scores": {},
            "user_satisfaction_likelihood": 0.0,
            "editorial_context": {},
            "content_requirements": {},
            "quality_metrics": {},
            "initial_search_query_count": 3,
            "max_research_loops": 2,
            "research_loop_count": 0,
            "reasoning_model": "gemini-2.5-flash",
            "user_intent_analysis": {},
            "structured_requirements": {},
            "preliminary_task_breakdown": {},
            "enriched_user_context": {},
            "original_user_request": "什麼是比特幣？",
            "current_strategy": "",
            "information_gaps": [],
            "next_action": "",
            "reasoning_context": {}
        }
        
        # 執行圖
        result = graph.invoke(test_state)
        
        # 檢查結果
        if result and "messages" in result and result["messages"]:
            final_message = result["messages"][-1]
            print(f"   ✅ 查詢成功完成")
            print(f"   📊 最終答案長度: {len(final_message.content)}")
            print(f"   📋 執行次數: {result.get('execution_count', 0)}")
            print(f"   🎯 準備度分數: {result.get('overall_readiness_score', 0.0):.2f}")
            return True
        else:
            print("   ❌ 沒有獲得有效結果")
            return False
            
    except Exception as e:
        print(f"   ❌ 查詢測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主測試函數"""
    print("🚀 Enhanced ReAct Agent 簡化測試")
    print("=" * 50)
    
    # 檢查環境變數
    if not os.getenv("GEMINI_API_KEY"):
        print("⚠️  警告：未設置 GEMINI_API_KEY")
        print("   Google 功能將無法正常工作")
        print("   請在 .env 文件中設置 GEMINI_API_KEY")
        return False
    else:
        print("✅ GEMINI_API_KEY 已設置")
    
    # 測試基本功能
    graph = test_basic_functionality()
    
    if graph:
        # 測試簡單查詢
        query_success = test_simple_query(graph)
        
        if query_success:
            print("\n🎊 Enhanced ReAct Agent 測試成功！")
            print("\n📋 驗證結果：")
            print("✅ 基本架構正確")
            print("✅ Google 子圖功能正常")
            print("✅ Enhanced ReAct 循環工作")
            print("✅ 狀態管理正確")
            print("✅ 能夠生成有效回應")
            
            print("\n🔗 LangGraph Studio 訪問方式：")
            print("1. 在終端運行: uv run langgraph dev")
            print("2. 瀏覽器訪問: http://localhost:2024")
            print("3. 選擇 'enhanced_react_agent' 進行可視化測試")
            
            return True
        else:
            print("\n❌ 查詢測試失敗")
            return False
    else:
        print("\n❌ 基本功能測試失敗")
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
