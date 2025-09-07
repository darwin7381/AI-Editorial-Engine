# LangGraph 複雜工作流開發規範指南

## 📋 文件目的

本文件提供 LangGraph 複雜工作流開發的標準化流程，確保開發效率和代碼品質，避免隨意開發導致的返工和低效問題。

---

## 🎯 開發階段規劃

### **階段一：需求分析與設計**

#### **1.1 需求澄清**
```markdown
- [ ] 明確工作流的核心目標
- [ ] 識別主要的輸入和輸出
- [ ] 列出所有功能需求
- [ ] 定義品質標準和成功指標
- [ ] 確認約束條件和限制
```

#### **1.2 架構設計**
```markdown
- [ ] 繪製工作流程圖（使用 Mermaid）
- [ ] 識別主要節點和子圖
- [ ] 設計狀態結構
- [ ] 規劃錯誤處理機制
- [ ] 確定測試策略
```

#### **1.3 技術選型**
```markdown
- [ ] 選擇合適的 LLM 模型
- [ ] 確定需要的外部工具/API
- [ ] 評估是否需要子資料夾組織
- [ ] 決定狀態管理策略
- [ ] 選擇測試框架和工具
```

### **階段二：基礎設施搭建**

#### **2.1 專案結構創建**
```bash
# 複雜工作流：創建子資料夾
workflows/
├── your_workflow_name/
│   ├── __init__.py           # 模組導出
│   ├── main_graph.py         # 主圖定義
│   ├── workflow_state.py     # 狀態定義
│   ├── core_nodes.py         # 核心節點
│   ├── subgraphs/           # 子圖（如果需要）
│   │   ├── __init__.py
│   │   └── specialized_flow.py
│   └── utils.py             # 工具函數
└── tests/
    └── test_your_workflow/
        ├── test_nodes.py     # 節點測試
        ├── test_subgraphs.py # 子圖測試
        └── test_integration.py # 集成測試
```

#### **2.2 狀態設計**
```python
# workflow_state.py
from typing_extensions import TypedDict, Annotated
from langgraph.graph import add_messages
import operator

class YourWorkflowState(TypedDict):
    # 基礎字段
    messages: Annotated[list, add_messages]
    
    # 核心業務字段
    primary_data: Annotated[list, operator.add]
    processing_status: str
    
    # 控制字段
    iteration_count: int
    quality_score: float
    
    # 可選字段
    metadata: dict
    error_info: dict
```

#### **2.3 配置更新**
```json
// langgraph.json
{
  "graphs": {
    "your_workflow": "./workflows/your_workflow_name/main_graph.py:workflow_graph"
  }
}
```

### **階段三：核心開發**

#### **3.1 節點開發順序**

**步驟1: 核心節點**
```markdown
- [ ] 實現主要業務邏輯節點
- [ ] 編寫單元測試
- [ ] 驗證基本功能
```

**步驟2: 輔助節點**
```markdown
- [ ] 實現輔助處理節點
- [ ] 實現錯誤處理節點
- [ ] 編寫節點測試
```

**步驟3: 子圖（如果需要）**
```markdown
- [ ] 實現專門化子圖
- [ ] 編寫子圖測試
- [ ] 驗證子圖功能
```

#### **3.2 節點開發模板**
```python
def your_node_name(
    state: YourWorkflowState, 
    config: RunnableConfig, 
    *, 
    store: BaseStore = None
) -> dict:
    """
    節點功能描述
    
    Args:
        state: 當前工作流狀態
        config: 運行配置
        store: 可選的存儲接口
    
    Returns:
        dict: 狀態更新
    """
    try:
        # 1. 輸入驗證
        if not validate_input(state):
            return {"error_info": {"type": "input_error", "message": "Invalid input"}}
        
        # 2. 核心邏輯
        result = process_core_logic(state)
        
        # 3. 輸出驗證
        if not validate_output(result):
            return {"error_info": {"type": "output_error", "message": "Invalid output"}}
        
        # 4. 返回更新
        return {
            "primary_data": [result],
            "processing_status": "completed",
            "metadata": {"node": "your_node_name", "timestamp": datetime.now().isoformat()}
        }
        
    except Exception as e:
        logger.error(f"Node {your_node_name.__name__} failed: {e}")
        return {
            "error_info": {"type": "execution_error", "message": str(e)},
            "processing_status": "failed"
        }
```

### **階段四：測試開發**

#### **4.1 單元測試**
```python
# tests/test_your_workflow/test_nodes.py
import pytest
from workflows.your_workflow_name.core_nodes import your_node_name

class TestYourNodeName:
    def test_basic_functionality(self):
        """測試基本功能"""
        state = {"messages": [...]}
        config = {"configurable": {"user_id": "test"}}
        
        result = your_node_name(state, config)
        
        assert "primary_data" in result
        assert result["processing_status"] == "completed"
    
    def test_error_handling(self):
        """測試錯誤處理"""
        invalid_state = {}
        config = {"configurable": {"user_id": "test"}}
        
        result = your_node_name(invalid_state, config)
        
        assert "error_info" in result
        assert result["processing_status"] == "failed"
    
    def test_edge_cases(self):
        """測試邊界情況"""
        # 測試各種邊界情況
        pass
```

#### **4.2 子圖測試**
```python
# tests/test_your_workflow/test_subgraphs.py
def test_subgraph_integration():
    """測試子圖整合"""
    subgraph = create_your_subgraph()
    test_state = {...}
    
    result = subgraph.invoke(test_state)
    
    # 驗證子圖輸出
    assert validate_subgraph_output(result)
```

#### **4.3 集成測試**
```python
# tests/test_your_workflow/test_integration.py
def test_full_workflow():
    """測試完整工作流"""
    from workflows.your_workflow_name import workflow_graph
    
    test_state = create_test_state()
    config = create_test_config()
    
    # 執行完整工作流
    result = workflow_graph.invoke(test_state, config)
    
    # 驗證最終結果
    assert validate_final_output(result)
    
def test_multi_round_execution():
    """測試多輪執行"""
    # 測試工作流的多輪循環能力
    pass
    
def test_error_recovery():
    """測試錯誤恢復"""
    # 測試工作流在錯誤情況下的恢復能力
    pass
```

### **階段五：語意品質驗證**

#### **5.1 語意測試原則**
```markdown
⚠️ 重要：語意測試必須手動進行，不能依賴程式數值

測試重點：
- [ ] 輸出內容是否符合用戶意圖？
- [ ] 邏輯推理是否正確？
- [ ] 資訊是否完整和準確？
- [ ] 格式是否符合要求？
- [ ] 引用和來源是否正確？
```

#### **5.2 語意測試案例設計**
```python
# 語意測試案例
semantic_test_cases = [
    {
        "name": "基本功能驗證",
        "input": "具體的測試輸入",
        "expected_semantic": "期望的語意結果描述",
        "validation_criteria": [
            "標準1：內容準確性",
            "標準2：完整性",
            "標準3：格式正確性"
        ]
    },
    {
        "name": "複雜場景測試",
        "input": "複雜的測試場景",
        "expected_semantic": "複雜場景的期望結果",
        "validation_criteria": [...]
    }
]
```

#### **5.3 語意測試執行**
```markdown
對於每個測試案例：
1. [ ] 執行工作流
2. [ ] 人工檢查輸出內容
3. [ ] 對比期望的語意結果
4. [ ] 記錄偏差和問題
5. [ ] 調整和優化
6. [ ] 重新測試直到滿意
```

### **階段六：性能優化**

#### **6.1 性能指標**
```markdown
- [ ] 響應時間：單輪執行時間 < 30秒
- [ ] 資源消耗：記憶體使用合理
- [ ] 並行效率：充分利用並行處理
- [ ] 錯誤率：< 5%
- [ ] 重試機制：合理的重試策略
```

#### **6.2 性能測試**
```python
import time
import psutil
import asyncio

def test_performance():
    """性能測試"""
    start_time = time.time()
    start_memory = psutil.virtual_memory().used
    
    # 執行工作流
    result = workflow_graph.invoke(test_state, config)
    
    end_time = time.time()
    end_memory = psutil.virtual_memory().used
    
    # 性能指標
    execution_time = end_time - start_time
    memory_usage = end_memory - start_memory
    
    assert execution_time < 30  # 30秒內完成
    assert memory_usage < 500 * 1024 * 1024  # 500MB 內
    
    print(f"執行時間: {execution_time:.2f}秒")
    print(f"記憶體使用: {memory_usage / 1024 / 1024:.2f}MB")
```

### **階段七：部署準備**

#### **7.1 部署檢查清單**
```markdown
- [ ] 所有測試通過
- [ ] 文檔完整
- [ ] 配置文件正確
- [ ] 錯誤處理完善
- [ ] 日誌記錄充分
- [ ] 性能指標達標
```

#### **7.2 文檔要求**
```markdown
必須文檔：
- [ ] README.md：工作流簡介和使用方法
- [ ] API_REFERENCE.md：節點和函數說明
- [ ] TESTING_GUIDE.md：測試指南
- [ ] TROUBLESHOOTING.md：故障排除
- [ ] CHANGELOG.md：版本更新記錄
```

---

## 🧪 測試策略詳解

### **測試類型選擇矩陣**

| 測試對象 | 腳本測試 | 手動測試 | 工具 | 頻率 |
|---------|---------|---------|------|------|
| **單一節點邏輯** | ✅ 主要 | ❌ | pytest | 每次修改 |
| **節點錯誤處理** | ✅ 主要 | ❌ | pytest | 每次修改 |
| **子圖功能** | ✅ 基本 | ⚠️ 複雜場景 | pytest + 手動 | 每日 |
| **完整工作流邏輯** | ⚠️ 基本場景 | ✅ 複雜場景 | 腳本 + Studio | 每日 |
| **語意品質** | ❌ | ✅ 必須 | 人工評估 | 每次發布前 |
| **性能指標** | ✅ 主要 | ❌ | 性能測試腳本 | 每週 |
| **用戶體驗** | ❌ | ✅ 必須 | Studio Chat | 每次發布前 |

### **測試執行順序**

#### **開發階段（每次修改後）**
1. **單元測試**：`uv run pytest tests/test_nodes.py -v`
2. **快速集成測試**：`uv run python test_basic_integration.py`
3. **語意抽查**：手動測試1-2個關鍵案例

#### **每日測試（開發完成後）**
1. **完整單元測試**：`uv run pytest tests/ -v`
2. **子圖測試**：`uv run pytest tests/test_subgraphs.py -v`
3. **集成測試**：`uv run pytest tests/test_integration.py -v`
4. **語意測試**：手動測試所有關鍵案例
5. **性能測試**：`uv run python test_performance.py`

#### **發布前測試（完整驗證）**
1. **回歸測試**：所有自動化測試
2. **壓力測試**：高併發和大數據測試
3. **端到端測試**：完整用戶場景
4. **語意深度測試**：詳細的內容品質檢查

---

## 🏗️ 專案組織最佳實踐

### **何時使用子資料夾？**

#### **✅ 需要子資料夾的情況**
- 工作流包含 > 5 個節點
- 有多個專門化的子圖
- 需要復用組件
- 團隊協作開發
- 長期維護的複雜系統

#### **❌ 不需要子資料夾的情況**
- 簡單的線性工作流（< 3 個節點）
- 一次性的測試工作流
- 快速原型驗證

### **子資料夾組織規範**

#### **標準結構**
```
workflows/
├── workflow_name/              # 主工作流資料夾
│   ├── __init__.py            # 必須：模組導出
│   ├── main_graph.py          # 必須：主圖定義
│   ├── workflow_state.py      # 必須：狀態定義
│   ├── core_nodes.py          # 核心節點實現
│   ├── utils.py              # 工具函數
│   ├── config.py             # 配置管理（可選）
│   ├── subgraphs/            # 子圖資料夾（可選）
│   │   ├── __init__.py
│   │   ├── search_flow.py
│   │   └── analysis_flow.py
│   └── prompts/              # Prompt 管理（可選）
│       ├── __init__.py
│       └── node_prompts.py
└── tests/
    └── test_workflow_name/    # 對應的測試資料夾
        ├── __init__.py
        ├── test_nodes.py
        ├── test_subgraphs.py
        ├── test_integration.py
        └── fixtures/          # 測試數據
            └── test_data.json
```

#### **命名規範**
```markdown
- 資料夾名稱：snake_case（如：advanced_search_workflow）
- 文件名稱：snake_case（如：main_graph.py）
- 節點函數：snake_case（如：analyze_content）
- 類名：PascalCase（如：WorkflowState）
- 常數：UPPER_CASE（如：MAX_ITERATIONS）
```

---

## 🔧 開發工具和輔助腳本

### **快速開發腳本**

#### **節點測試腳本**
```python
# scripts/test_node.py
"""快速測試單一節點的腳本"""
import sys
sys.path.append('.')

from workflows.your_workflow.core_nodes import your_node
from langchain_core.messages import HumanMessage

def test_node_quickly():
    test_state = {
        "messages": [HumanMessage(content="測試輸入")],
        # ... 其他必要字段
    }
    
    config = {"configurable": {"user_id": "test_user"}}
    
    print("🧪 快速節點測試")
    print("=" * 50)
    
    try:
        result = your_node(test_state, config)
        print("✅ 節點執行成功")
        print(f"結果預覽: {str(result)[:200]}...")
        
        # 快速語意檢查
        if "error_info" in result:
            print("❌ 發現錯誤:", result["error_info"])
        else:
            print("✅ 無錯誤信息")
            
    except Exception as e:
        print(f"❌ 節點執行失敗: {e}")

if __name__ == "__main__":
    test_node_quickly()
```

#### **工作流測試腳本**
```python
# scripts/test_workflow.py
"""快速測試完整工作流的腳本"""
def test_workflow_quickly():
    from workflows.your_workflow import workflow_graph
    
    test_cases = [
        "簡單測試案例",
        "中等複雜度測試案例", 
        "複雜測試案例"
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n🧪 測試案例 {i}: {test_case}")
        print("=" * 60)
        
        test_state = create_test_state(test_case)
        config = {"configurable": {"user_id": f"test_{i}"}}
        
        try:
            result = workflow_graph.invoke(test_state, config)
            print("✅ 工作流執行成功")
            
            # 語意檢查提示
            print("\n👁️ 語意檢查要點:")
            print("- 結果是否符合預期？")
            print("- 邏輯是否正確？")
            print("- 格式是否規範？")
            print(f"\n結果預覽:\n{result.get('messages', [])[-1].content[:300]}...")
            
        except Exception as e:
            print(f"❌ 工作流執行失敗: {e}")
```

### **調試工具**

#### **狀態監控**
```python
def debug_state_changes(state_before, state_after, node_name):
    """監控狀態變化"""
    print(f"\n🔍 {node_name} 狀態變化:")
    
    for key in state_after:
        if key not in state_before:
            print(f"  新增: {key} = {state_after[key]}")
        elif state_before[key] != state_after[key]:
            print(f"  修改: {key}")
            print(f"    前: {state_before[key]}")
            print(f"    後: {state_after[key]}")
```

#### **性能監控**
```python
import time
from functools import wraps

def monitor_performance(func):
    """性能監控裝飾器"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        
        print(f"⏱️ {func.__name__} 執行時間: {end_time - start_time:.2f}秒")
        return result
    return wrapper
```

---

## 📊 品質檢查清單

### **代碼品質**
```markdown
- [ ] 所有函數都有類型註解
- [ ] 所有函數都有文檔字符串
- [ ] 錯誤處理完善
- [ ] 日誌記錄充分
- [ ] 代碼符合 PEP 8 標準
- [ ] 沒有硬編碼的值
- [ ] 配置外部化
```

### **功能品質**
```markdown
- [ ] 所有預期功能都實現
- [ ] 邊界情況處理正確
- [ ] 錯誤恢復機制有效
- [ ] 性能指標達標
- [ ] 內存洩漏檢查通過
- [ ] 併發安全性驗證
```

### **語意品質**
```markdown
- [ ] 輸出內容準確無誤
- [ ] 邏輯推理合理
- [ ] 格式規範統一
- [ ] 引用來源可靠
- [ ] 用戶需求完全滿足
- [ ] 無誤導性信息
```

---

## 🚀 發布流程

### **發布前檢查**
```markdown
- [ ] 所有測試通過（自動化 + 手動）
- [ ] 語意品質驗證完成
- [ ] 性能指標達標
- [ ] 文檔更新完整
- [ ] 配置檢查完成
- [ ] 向後兼容性確認
```

### **發布步驟**
```markdown
1. [ ] 更新版本號
2. [ ] 更新 CHANGELOG.md
3. [ ] 提交代碼到版本控制
4. [ ] 創建發布標籤
5. [ ] 部署到測試環境
6. [ ] 最終驗證測試
7. [ ] 部署到生產環境
8. [ ] 監控系統狀態
```

---

## 📚 參考資源

### **LangGraph 官方資源**
- [LangGraph 文檔](https://langchain-ai.github.io/langgraph/)
- [測試最佳實踐](https://langchain-ai.github.io/langgraph/how-tos/testing/)
- [子圖使用指南](https://langchain-ai.github.io/langgraph/how-tos/subgraph/)

### **專案內參考**
- `docs/enhanced-workflow/` - Enhanced ReAct 實現參考
- `docs/google-integration/` - Google 子圖整合參考
- `docs/context-engineering/` - Context Engineering 指南

---

*本指南旨在標準化 LangGraph 工作流開發流程，提高開發效率和代碼品質。*

*版本：v1.0*  
*創建日期：2025年9月*
