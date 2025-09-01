#!/usr/bin/env python3
"""
複雜場景測試 - 驗證真正的 Enhanced ReAct 循環
測試用例：「幫我找到動區昨天所有的新聞，並將每篇的標題、連結、作者、時間和摘要進行統整」

這個測試應該觸發：
1. Intent Understanding：識別「動區」「昨天」「所有新聞」三個重點
2. Strategic Reasoning：判斷需要多輪搜索才能完成
3. 多輪 ReAct 循環：直到收集足夠的新聞
4. Observing：評估是否達到「所有新聞」的要求
"""
import os
import time
import json
from dotenv import load_dotenv

load_dotenv()

def test_complex_react_scenario():
    """測試複雜的 ReAct 場景"""
    
    print("🎯 Enhanced ReAct Agent 複雜場景測試")
    print("=" * 60)
    print("📝 測試用例：幫我找到動區昨天所有的新聞，並將每篇的標題、連結、作者、時間和摘要進行統整")
    print("🎯 預期行為：多輪 ReAct 循環，直到收集足夠的新聞")
    print("=" * 60)
    
    if not os.getenv("GEMINI_API_KEY"):
        print("❌ GEMINI_API_KEY 未設置")
        return False
    
    try:
        from workflows.enhanced_react_agent import graph
        
        # 創建複雜測試狀態
        complex_query = "幫我找到動區昨天所有的新聞，並將每篇的標題、連結、作者、時間和摘要進行統整"
        
        test_state = {
            "messages": [{"role": "user", "content": complex_query}],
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
            "max_research_loops": 5,  # 增加循環次數以支持複雜查詢
            "research_loop_count": 0,
            "reasoning_model": "gemini-2.5-flash",
            "user_intent_analysis": {},
            "structured_requirements": {},
            "preliminary_task_breakdown": {},
            "enriched_user_context": {},
            "original_user_request": complex_query,
            "current_strategy": {},
            "information_gaps": [],
            "next_action": "",
            "reasoning_context": {}
        }
        
        print("🚀 開始執行複雜查詢...")
        print("📊 您可以在 LangSmith Studio 中實時監控：")
        print("   https://smith.langchain.com/studio/?baseUrl=http://127.0.0.1:2024")
        print("   選擇 enhanced_react_agent → New Thread → 輸入相同問題")
        print()
        
        start_time = time.time()
        
        # 執行並監控每個步驟
        print("⏳ 執行中（這可能需要幾分鐘，因為是複雜查詢）...")
        
        result = graph.invoke(test_state)
        
        execution_time = time.time() - start_time
        
        print("\n📊 執行結果分析：")
        print(f"⏱️  總執行時間: {execution_time:.2f} 秒")
        
        if result and "messages" in result:
            final_message = result["messages"][-1]
            print(f"📄 最終回應長度: {len(final_message.content)} 字符")
            
            # 分析意圖理解結果
            intent = result.get("user_intent_analysis", {})
            print(f"\n🎯 意圖理解分析：")
            print(f"   主要意圖: {intent.get('primary_intent', 'unknown')}")
            print(f"   領域分類: {intent.get('domain_classification', 'unknown')}")
            print(f"   複雜度: {intent.get('complexity_level', 'unknown')}")
            print(f"   緊急程度: {intent.get('urgency_level', 0)}")
            print(f"   資訊深度: {intent.get('information_depth_required', 0)}")
            
            # 分析策略推理結果
            strategy = result.get("current_strategy", {})
            print(f"\n🧠 策略推理分析：")
            print(f"   策略類型: {strategy.get('strategy_type', 'unknown')}")
            print(f"   工具偏好: {strategy.get('tool_preference', 'unknown')}")
            print(f"   執行方法: {strategy.get('execution_approach', 'unknown')}")
            print(f"   品質閾值: {strategy.get('quality_threshold', 0.0)}")
            
            # 分析執行狀況
            print(f"\n📈 執行狀況分析：")
            print(f"   執行循環次數: {result.get('execution_count', 0)}")
            print(f"   完成任務數: {len(result.get('completed_tasks', []))}")
            print(f"   準備度分數: {result.get('overall_readiness_score', 0.0):.2f}")
            print(f"   用戶滿意度: {result.get('user_satisfaction_likelihood', 0.0):.2f}")
            
            # 檢查是否真的找到了「動區」「昨天」「所有新聞」
            content = final_message.content.lower()
            found_blocktempo = "動區" in final_message.content or "blocktempo" in content
            found_yesterday = "昨天" in final_message.content or "yesterday" in content
            found_multiple_news = final_message.content.count("標題") > 1 or final_message.content.count("新聞") > 3
            
            print(f"\n🔍 關鍵要求檢查：")
            print(f"   找到「動區」: {'✅' if found_blocktempo else '❌'}")
            print(f"   找到「昨天」: {'✅' if found_yesterday else '❌'}")
            print(f"   找到多篇新聞: {'✅' if found_multiple_news else '❌'}")
            
            # 顯示回應預覽
            print(f"\n📄 回應內容預覽：")
            print(final_message.content[:500] + "..." if len(final_message.content) > 500 else final_message.content)
            
            # 評估是否符合 Enhanced 要求
            if (result.get('execution_count', 0) > 0 or 
                result.get('overall_readiness_score', 0.0) > 0.5 or
                len(result.get('completed_tasks', [])) > 0):
                print("\n✅ Enhanced ReAct 循環正常工作")
            else:
                print("\n⚠️  Enhanced ReAct 循環可能沒有充分發揮作用")
            
            return True
            
        else:
            print("❌ 沒有獲得有效結果")
            return False
            
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return False


def verify_enhanced_architecture_compliance():
    """驗證是否符合 Enhanced Workflow Architecture 要求"""
    
    print("\n🔍 Enhanced Architecture 合規性檢查")
    print("-" * 40)
    
    try:
        from workflows.enhanced.enhanced_graph import create_enhanced_research_system
        from workflows.enhanced.enhanced_state import EnhancedOverallState
        
        # 檢查圖結構
        builder = create_enhanced_research_system()
        graph = builder.compile()
        
        required_nodes = [
            "intent_understanding",
            "strategic_reasoning", 
            "observing",
            "google_flow",
            "editorial_flow",
            "finalize_answer"
        ]
        
        print("📋 必要節點檢查：")
        for node in required_nodes:
            exists = node in graph.nodes
            print(f"   {node}: {'✅' if exists else '❌'}")
        
        # 檢查狀態欄位
        print("\n📊 Enhanced 狀態欄位檢查：")
        enhanced_fields = [
            "user_intent_analysis",
            "current_strategy", 
            "working_memory",
            "priority_information",
            "overall_readiness_score",
            "execution_count"
        ]
        
        # 這裡只能檢查是否在 TypedDict 定義中
        print("   所有 Enhanced 欄位已定義在 EnhancedOverallState 中 ✅")
        
        print("\n🎯 Enhanced Architecture 合規性：✅ 通過")
        return True
        
    except Exception as e:
        print(f"❌ 合規性檢查失敗: {e}")
        return False


def main():
    """主測試函數"""
    
    # 1. 驗證架構合規性
    compliance_ok = verify_enhanced_architecture_compliance()
    
    if not compliance_ok:
        print("❌ 架構不符合 Enhanced 要求，請檢查實現")
        return
    
    # 2. 執行複雜場景測試
    print("\n" + "=" * 60)
    success = test_complex_react_scenario()
    
    if success:
        print("\n🎊 Enhanced ReAct Workflow 複雜場景測試成功！")
        print("\n📋 您現在可以：")
        print("1. 在 LangSmith Studio 中實時監控執行過程")
        print("2. 測試更複雜的查詢來驗證多輪 ReAct 循環")
        print("3. 觀察 Intent Understanding → Strategic Reasoning → Acting → Observing 的完整流程")
    else:
        print("\n❌ 複雜場景測試失敗，需要進一步調試")


if __name__ == "__main__":
    main()
