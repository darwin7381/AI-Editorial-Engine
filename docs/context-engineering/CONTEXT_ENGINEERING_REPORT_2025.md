# Context Engineering 2025：超越 Prompt Engineering 的新範式

## 📋 摘要

Context Engineering（上下文工程）是 2025 年最新提出的 AI 系統設計概念，旨在通過動態管理和優化大語言模型（LLM）的上下文信息，以最小的 token 成本提供最關鍵的信息結構，從而大幅提升 AI 系統的性能、效率和適應性。

**與 Prompt Engineering 的差異：**
- **Prompt Engineering**：靜態的單次提示優化
- **Context Engineering**：動態的全生命週期上下文管理

---

## 🎯 核心概念與理論基礎

### 1. 四大核心策略（WSCI Framework）

#### 🖊️ **Write（寫入）**
將信息暫存到上下文之外，外部化代理的中間狀態和經驗

**關鍵技術：**
- **Scratchpad（便簽本）**：記錄中間步驟和計劃，防止被截斷
- **Memory（長期記憶）**：通過持久化機制保存代理經驗
- **State Externalization**：將狀態信息存儲在上下文窗口外

**實踐要點：**
```python
# 示例：便簽本模式
scratchpad = {
    "current_step": "分析用戶請求",
    "intermediate_results": [...],
    "next_actions": [...],
    "reasoning_chain": [...]
}
```

#### 🎯 **Select（選擇）**
從寫入的數據中召回最有用的上下文片段

**關鍵技術：**
- **記憶召回**：結合嵌入向量、時間戳、知識圖譜
- **工具選擇**：動態篩選最相關的工具
- **知識檢索**：混合檢索機制召回相關代碼塊

**實踐要點：**
```python
# 示例：動態上下文選擇
def select_relevant_context(query, memory_store, max_tokens=1000):
    # 基於相似度和時間權重選擇最相關的上下文
    relevant_items = memory_store.similarity_search(query, k=10)
    return compress_to_token_limit(relevant_items, max_tokens)
```

#### 🗜️ **Compress（壓縮）**
在不丟失任務必要信息的前提下縮短上下文長度

**關鍵技術：**
- **摘要（Summarization）**：層級摘要壓縮交互歷史
- **修剪（Trimming）**：自動移除無關或過期信息
- **Token 優化**：智能選擇最有價值的信息

**實踐要點：**
```python
# 示例：層級摘要
def hierarchical_summarize(conversation_history):
    # 第一層：句子級摘要
    sentence_summaries = [summarize_sentence(s) for s in sentences]
    # 第二層：段落級摘要
    paragraph_summaries = [summarize_paragraph(p) for p in paragraphs]
    # 第三層：整體摘要
    overall_summary = summarize_conversation(paragraph_summaries)
    return overall_summary
```

#### 🛡️ **Isolate（隔離）**
拆分上下文空間，避免信息衝突

**關鍵技術：**
- **多 Agent 並行協作**：獨立上下文空間
- **工具沙盒**：隔離執行環境
- **狀態字段隔離**：結構化狀態模式

**實踐要點：**
```python
# 示例：上下文隔離
class IsolatedContext:
    def __init__(self, agent_id):
        self.agent_id = agent_id
        self.private_memory = {}
        self.shared_memory = {}
        self.tool_sandbox = ToolSandbox(agent_id)
```

---

## 🌍 不同場景下的實施重點

### 1. **Intent Understanding 節點場景**
- **輸入上下文**：用戶原始請求、對話歷史、用戶偏好
- **處理重點**：深度理解、需求拆解、複雜度評估
- **輸出上下文**：結構化的意圖分析、需求清單、隱含需求
- **交接要求**：為 Strategic Reasoning 提供清晰的需求基礎

### 2. **Strategic Reasoning 節點場景**
- **輸入上下文**：意圖分析結果、可用工具清單、歷史策略記憶
- **處理重點**：策略選擇、工具配置、執行路徑決策
- **輸出上下文**：執行策略、工具選擇、品質標準、檢查點清單
- **交接要求**：為執行節點提供明確的策略指導

### 3. **執行節點場景**
- **輸入上下文**：執行策略、具體指令、品質要求
- **處理重點**：實際執行、結果收集、品質監控
- **輸出上下文**：執行結果、品質指標、異常報告
- **交接要求**：為觀察節點提供完整的執行記錄

### 4. **觀察節點場景**
- **輸入上下文**：執行結果、原始需求、品質標準
- **處理重點**：結果評估、缺口識別、決策建議
- **輸出上下文**：評估報告、下一步建議、循環決策
- **交接要求**：為下一輪提供優化的上下文

---

## 🔧 LangGraph 對 Context Engineering 的支持

### 1. **內建支持功能**

#### **配置（Config）**
```python
# 不可變的運行時配置
config = {
    "user_id": "user123",
    "api_keys": {...},
    "preferences": {...}
}
```

#### **狀態（State）**
```python
# 動態可變的執行狀態
class WorkflowState(TypedDict):
    messages: List[BaseMessage]
    context_memory: dict
    tool_results: List[dict]
    current_agent: str
```

#### **長期記憶（Long-term Memory）**
```python
# 跨對話的持久化記憶
from langgraph.store import InMemoryStore
store = InMemoryStore()
store.put(namespace="user_preferences", key="style", value="formal")
```

### 2. **進階功能**

#### **持久性與恢復**
- 支持在任意點暫停和恢復執行
- 錯誤恢復機制
- 人工干預工作流

#### **流式處理**
- 按節點順序流式輸出
- Token 級別的實時流
- 進度監控

#### **多 Agent 架構**
- Supervisor 模式
- Swarm 協作模式
- 工具沙盒隔離

---

## 📊 當前實現的不足分析

### 🚫 **我們目前缺少的關鍵要素**

#### 1. **角色身份與工作上下文缺失**
```python
# ❌ 當前的問題
def intent_understanding(state, config, *, store):
    # 沒有明確告訴 LLM 它是誰、在做什麼、接下來誰會接手
    analysis_prompt = f"分析用戶請求：{user_request}"
    
# ✅ 應該改進為
def intent_understanding(state, config, *, store):
    role_context = """
    你是 Enhanced ReAct Workflow 中的「意圖理解專家」。
    
    【你的身份】：專業的任務分析師，專精於理解複雜用戶需求
    【當前工作】：深度分析用戶請求，為後續的策略制定提供基礎
    【工作流位置】：第一個節點，你的分析將傳遞給「策略推理專家」
    【接手者】：策略推理專家會基於你的分析制定執行策略
    【成功標準】：提供清晰、結構化、可操作的意圖分析
    """
```

#### 2. **上下文記憶管理不完整**
```python
# ❌ 當前的問題：沒有有效的記憶管理
# 每次都重新分析，沒有學習和改進

# ✅ 應該改進為
class ContextMemoryManager:
    def __init__(self, store):
        self.store = store
        self.short_term_memory = {}
        self.long_term_memory = store
    
    def remember_analysis_pattern(self, user_request, analysis_result):
        # 記住成功的分析模式
        pattern = {
            "request_type": classify_request_type(user_request),
            "analysis_approach": analysis_result,
            "success_indicators": [...],
            "timestamp": datetime.now()
        }
        self.store.put("analysis_patterns", pattern["request_type"], pattern)
```

#### 3. **動態上下文選擇機制缺失**
```python
# ❌ 當前的問題：靜態的分析方式
analysis_prompt = f"分析用戶請求：{user_request}"

# ✅ 應該改進為
def build_dynamic_context(user_request, store, conversation_history):
    # 從記憶中檢索相似的成功案例
    similar_cases = store.search("analysis_patterns", user_request, limit=3)
    
    # 從對話歷史中提取相關上下文
    relevant_history = extract_relevant_history(conversation_history, user_request)
    
    # 動態構建最優上下文
    context = {
        "role_definition": get_role_context(),
        "similar_success_cases": similar_cases,
        "relevant_history": relevant_history,
        "current_capabilities": get_available_tools(),
        "workflow_state": get_workflow_position()
    }
    return context
```

#### 4. **工作交接機制不明確**
```python
# ❌ 當前的問題：節點間沒有明確的交接信息
return {"user_intent_analysis": analysis_result}

# ✅ 應該改進為
return {
    "user_intent_analysis": analysis_result,
    "handoff_context": {
        "from_node": "intent_understanding",
        "to_node": "strategic_reasoning",
        "key_findings": [...],
        "recommended_focus": [...],
        "confidence_level": 0.85,
        "suggested_approach": "multi_step_planning"
    }
}
```

#### 5. **上下文壓縮與優化缺失**
```python
# ❌ 當前的問題：沒有上下文長度管理
# 可能導致 token 浪費或信息丟失

# ✅ 應該改進為
class ContextCompressor:
    def compress_for_next_node(self, current_context, next_node_requirements):
        # 根據下一個節點的需求壓縮上下文
        essential_info = extract_essential_for_node(current_context, next_node_requirements)
        compressed_context = hierarchical_summarize(current_context, essential_info)
        return compressed_context
```

---

## 🚀 改進建議與實施計劃

### 1. **立即改進項目**

#### **A. 增加角色上下文系統**
```python
class AgentRoleContext:
    def __init__(self, node_name, workflow_position):
        self.identity = self.get_identity(node_name)
        self.current_task = self.get_current_task(node_name)
        self.workflow_position = workflow_position
        self.handoff_target = self.get_next_node(node_name)
    
    def build_role_prompt(self):
        return f"""
        【身份】：{self.identity}
        【當前任務】：{self.current_task}
        【工作流位置】：{self.workflow_position}
        【接手者】：{self.handoff_target}
        【成功標準】：{self.get_success_criteria()}
        """
```

#### **B. 實施記憶管理系統**
```python
class WorkflowMemoryManager:
    def __init__(self, store):
        self.store = store
        self.pattern_memory = PatternMemory(store)
        self.context_cache = ContextCache(store)
    
    def remember_successful_pattern(self, node_name, input_data, output_data):
        pattern = {
            "node": node_name,
            "input_pattern": extract_pattern(input_data),
            "successful_output": output_data,
            "performance_metrics": {...}
        }
        self.pattern_memory.store(pattern)
```

#### **C. 建立動態上下文選擇**
```python
def select_optimal_context(current_state, node_requirements, memory_manager):
    # 基於當前狀態和節點需求選擇最佳上下文
    relevant_patterns = memory_manager.get_relevant_patterns(current_state)
    context_candidates = generate_context_candidates(current_state, relevant_patterns)
    optimal_context = rank_and_select_context(context_candidates, node_requirements)
    return optimal_context
```

### 2. **Strategic Reasoning 節點改進重點**

基於 Context Engineering 原則，Strategic Reasoning 節點應該：

1. **明確角色定位**：策略制定專家
2. **利用意圖分析結果**：基於前一節點的深度分析
3. **動態策略生成**：根據具體情況制定策略
4. **工具選擇優化**：智能選擇最適合的工具組合
5. **執行計劃制定**：提供清晰的執行路線圖

---

## 📈 預期改進效果

實施 Context Engineering 後，我們的系統將獲得：

1. **🎯 更精確的意圖理解**：通過角色上下文和記憶機制
2. **🧠 更智能的策略制定**：基於歷史成功模式
3. **⚡ 更高效的執行**：通過動態上下文選擇和壓縮
4. **🔄 持續學習能力**：通過模式記憶和優化
5. **🛡️ 更好的錯誤處理**：通過上下文隔離和恢復機制

---

## 🎯 結論

Context Engineering 代表了 AI 系統設計的新範式，它不僅僅是 Prompt Engineering 的升級，更是對整個 AI 工作流的重新思考。通過實施 WSCI（Write-Select-Compress-Isolate）框架，我們可以構建更智能、更高效、更可靠的 AI 系統。

**關鍵要點：**
- Context Engineering 是動態的、全生命週期的上下文管理
- LangGraph 提供了良好的基礎設施支持
- 我們當前的實現需要增加角色上下文、記憶管理和動態選擇機制
- 改進後的系統將具備更強的通用性和適應性

**下一步行動：**
1. 實施角色上下文系統
2. 建立記憶管理機制
3. 改進 Strategic Reasoning 節點
4. 測試和優化整體性能

---

*本報告基於 2025 年最新的 Context Engineering 理論和實踐，為 Enhanced ReAct Workflow 的進一步優化提供指導。*
