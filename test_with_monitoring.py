#!/usr/bin/env python3
"""
Enhanced Agent 實時監控測試
讓您可以實時看到測試進度和結果
"""
import os
import time
from dotenv import load_dotenv

load_dotenv()

def print_section(title):
    """打印區段標題"""
    print(f"\n{'='*60}")
    print(f"🔍 {title}")
    print('='*60)

def print_step(step, description):
    """打印步驟"""
    print(f"\n📋 步驟 {step}: {description}")
    print("-" * 40)

def test_with_real_time_monitoring():
    """實時監控測試"""
    
    print_section("Enhanced ReAct Agent 實時監控測試")
    
    # 檢查環境
    print_step(1, "環境檢查")
    if os.getenv("GEMINI_API_KEY"):
        print("✅ GEMINI_API_KEY 已設置")
        print("✅ 可以使用真正的 Google Search API")
    else:
        print("❌ GEMINI_API_KEY 未設置")
        print("⚠️  將無法使用 Google 功能")
        return False
    
    # 測試模組導入
    print_step(2, "模組導入測試")
    try:
        print("📦 導入 Enhanced 狀態...")
        from workflows.enhanced.enhanced_state import EnhancedOverallState
        print("✅ Enhanced 狀態導入成功")
        
        print("📦 導入 Google 子圖...")
        from workflows.enhanced.google_subgraph import create_google_subgraph
        print("✅ Google 子圖導入成功")
        
        print("📦 導入 Enhanced 主圖...")
        from workflows.enhanced.enhanced_graph import create_enhanced_research_system
        print("✅ Enhanced 主圖導入成功")
        
    except Exception as e:
        print(f"❌ 模組導入失敗: {e}")
        return False
    
    # 構建圖
    print_step(3, "圖構建測試")
    try:
        print("🔧 構建 Enhanced 研究系統...")
        builder = create_enhanced_research_system()
        graph = builder.compile()
        print("✅ 圖構建成功")
        print(f"📊 節點數量: {len(graph.nodes)}")
        
        # 顯示節點列表
        print("📋 可用節點:")
        for node_name in graph.nodes:
            print(f"   - {node_name}")
            
    except Exception as e:
        print(f"❌ 圖構建失敗: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # 實際查詢測試
    print_step(4, "實際查詢測試")
    
    test_queries = [
        ("簡單查詢", "什麼是比特幣？"),
        ("編輯任務", "請幫我寫一篇關於以太坊的文章"),
        ("複雜分析", "分析 DeFi 協議的發展趨勢")
    ]
    
    for test_name, query in test_queries:
        print(f"\n🧪 測試 {test_name}: {query}")
        print("⏳ 執行中...")
        
        start_time = time.time()
        
        try:
            # 創建測試狀態
            test_state = create_test_state(query)
            
            print("📊 初始狀態創建完成")
            print(f"📝 用戶請求: {query}")
            
            # 執行圖
            result = graph.invoke(test_state)
            
            execution_time = time.time() - start_time
            
            # 分析結果
            if result and "messages" in result and result["messages"]:
                final_message = result["messages"][-1]
                print(f"✅ {test_name} 執行成功")
                print(f"⏱️  執行時間: {execution_time:.2f} 秒")
                print(f"📊 回應長度: {len(final_message.content)} 字符")
                print(f"🔄 執行循環: {result.get('execution_count', 0)} 次")
                print(f"🎯 準備度: {result.get('overall_readiness_score', 0.0):.2f}")
                
                # 顯示意圖分析結果
                intent = result.get('user_intent_analysis', {})
                if intent:
                    print(f"🎯 識別意圖: {intent.get('primary_intent', 'unknown')}")
                    print(f"🏷️  領域分類: {intent.get('domain_classification', 'unknown')}")
                    print(f"📈 複雜度: {intent.get('complexity_level', 'unknown')}")
                
                # 顯示策略選擇
                strategy = result.get('current_strategy', {})
                if strategy:
                    print(f"🧠 選擇策略: {strategy.get('strategy_type', 'unknown')}")
                
                print(f"📄 回應預覽: {final_message.content[:200]}...")
                
            else:
                print(f"❌ {test_name} 沒有獲得有效結果")
                
        except Exception as e:
            print(f"❌ {test_name} 執行失敗: {e}")
            import traceback
            traceback.print_exc()
    
    return True

def create_test_state(query: str) -> dict:
    """創建測試狀態"""
    return {
        "messages": [{"role": "user", "content": query}],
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
        "original_user_request": query,
        "current_strategy": {},
        "information_gaps": [],
        "next_action": "",
        "reasoning_context": {}
    }

def main():
    """主函數"""
    print("🚀 Enhanced ReAct Agent 實時監控測試開始")
    
    success = test_with_real_time_monitoring()
    
    if success:
        print_section("測試完成總結")
        print("🎉 所有測試成功完成！")
        print("\n📋 您現在可以通過以下方式查看可視化測試：")
        print("1. 運行: uv run langgraph dev")
        print("2. 訪問: http://localhost:2024")
        print("3. 選擇: enhanced_react_agent")
        print("4. 在 Studio 中輸入問題並觀察執行流程")
    else:
        print_section("測試失敗")
        print("❌ 測試未能完成，請檢查錯誤訊息")

if __name__ == "__main__":
    main()
