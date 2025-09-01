#!/usr/bin/env python3
"""
測試修正後的意圖理解功能
"""
from workflows.enhanced.intent_understanding import (
    extract_core_questions,
    identify_information_types,
    define_quality_criteria,
    define_scope_boundaries,
    identify_constraints
)

def test_intent_understanding():
    """測試意圖理解的具體功能"""
    
    test_query = "幫我找到動區昨天所有的新聞，並將每篇的標題、連結、作者、時間和摘要進行統整"
    
    print("🧪 測試意圖理解功能")
    print("=" * 50)
    print(f"📝 測試查詢: {test_query}")
    print()
    
    # 測試核心問題提取
    core_questions = extract_core_questions(test_query)
    print("🎯 核心問題提取:")
    for i, question in enumerate(core_questions, 1):
        print(f"   {i}. {question}")
    
    # 測試資訊類型識別
    info_types = identify_information_types(test_query)
    print("\n📊 所需資訊類型:")
    for info_type in info_types:
        print(f"   - {info_type}")
    
    # 測試品質標準
    quality_criteria = define_quality_criteria(test_query)
    print("\n✅ 品質標準:")
    for criterion in quality_criteria:
        print(f"   - {criterion}")
    
    # 測試範圍邊界
    scope_boundaries = define_scope_boundaries(test_query)
    print("\n🎯 範圍邊界:")
    for boundary in scope_boundaries:
        print(f"   - {boundary}")
    
    # 測試限制條件
    constraints = identify_constraints(test_query)
    print("\n⚠️  限制條件:")
    for constraint in constraints:
        print(f"   - {constraint}")
    
    print("\n" + "=" * 50)
    print("📋 意圖理解分析結果:")
    
    # 檢查是否正確識別了關鍵要素
    key_elements = {
        "動區": any("blocktempo" in q.lower() for q in core_questions),
        "昨天": any("昨天" in q for q in core_questions),
        "所有新聞": any("完整" in q or "所有" in q for q in core_questions),
        "詳細資訊": "article_titles" in info_types and "article_urls" in info_types
    }
    
    for element, found in key_elements.items():
        status = "✅" if found else "❌"
        print(f"   {element}: {status}")
    
    all_correct = all(key_elements.values())
    print(f"\n🎯 整體評估: {'✅ 完全正確' if all_correct else '❌ 需要改進'}")
    
    return all_correct

if __name__ == "__main__":
    test_intent_understanding()
