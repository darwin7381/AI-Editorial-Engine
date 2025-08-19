"""
基礎 AI 代理類別
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
import logging
import time
from datetime import datetime

from core.config import settings
from core.exceptions import AgentError

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """基礎 AI 代理"""
    
    def __init__(self, agent_name: str, model_name: str = "gpt-4-turbo-preview"):
        self.agent_name = agent_name
        self.model_name = model_name
        self.execution_history = []
        self.total_token_usage = 0
        self.total_execution_time = 0.0
        
        logger.info(f"Initialized {self.agent_name} with model {self.model_name}")
    
    @abstractmethod
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """執行代理任務"""
        pass
    
    async def _execute_with_tracking(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """帶追蹤的執行包裝器"""
        execution_id = f"{self.agent_name}_{int(time.time())}"
        start_time = time.time()
        
        try:
            logger.info(f"Starting execution of {self.agent_name} (ID: {execution_id})")
            
            # 執行實際任務
            result = await self.execute(input_data)
            
            execution_time = time.time() - start_time
            self.total_execution_time += execution_time
            
            # 記錄執行歷史
            execution_record = {
                "execution_id": execution_id,
                "started_at": datetime.fromtimestamp(start_time),
                "completed_at": datetime.now(),
                "execution_time": execution_time,
                "status": "completed",
                "input_size": len(str(input_data)),
                "output_size": len(str(result)),
                "token_usage": result.get("token_usage", 0)
            }
            
            self.execution_history.append(execution_record)
            self.total_token_usage += execution_record["token_usage"]
            
            logger.info(
                f"Completed {self.agent_name} execution in {execution_time:.2f}s "
                f"(tokens: {execution_record['token_usage']})"
            )
            
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            
            execution_record = {
                "execution_id": execution_id,
                "started_at": datetime.fromtimestamp(start_time),
                "completed_at": datetime.now(),
                "execution_time": execution_time,
                "status": "failed",
                "error_message": str(e),
                "input_size": len(str(input_data)),
                "output_size": 0,
                "token_usage": 0
            }
            
            self.execution_history.append(execution_record)
            
            logger.error(f"Failed {self.agent_name} execution: {e}")
            raise AgentError(f"{self.agent_name} execution failed: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """獲取代理統計資訊"""
        successful_executions = [e for e in self.execution_history if e["status"] == "completed"]
        failed_executions = [e for e in self.execution_history if e["status"] == "failed"]
        
        avg_execution_time = 0.0
        if successful_executions:
            avg_execution_time = sum(e["execution_time"] for e in successful_executions) / len(successful_executions)
        
        return {
            "agent_name": self.agent_name,
            "model_name": self.model_name,
            "total_executions": len(self.execution_history),
            "successful_executions": len(successful_executions),
            "failed_executions": len(failed_executions),
            "success_rate": len(successful_executions) / len(self.execution_history) if self.execution_history else 0,
            "total_execution_time": self.total_execution_time,
            "average_execution_time": avg_execution_time,
            "total_token_usage": self.total_token_usage
        }
    
    def reset_stats(self):
        """重置統計資訊"""
        self.execution_history = []
        self.total_token_usage = 0
        self.total_execution_time = 0.0
        logger.info(f"Reset stats for {self.agent_name}")


class LLMAgent(BaseAgent):
    """基於 LLM 的代理"""
    
    def __init__(self, agent_name: str, model_name: str = "gpt-4-turbo-preview", temperature: float = 0.1):
        super().__init__(agent_name, model_name)
        self.temperature = temperature
        self.llm = None
        self._initialize_llm()
    
    def _initialize_llm(self):
        """初始化 LLM"""
        try:
            if "gpt" in self.model_name.lower():
                from langchain_openai import ChatOpenAI
                self.llm = ChatOpenAI(
                    model=self.model_name,
                    temperature=self.temperature,
                    api_key=settings.OPENAI_API_KEY
                )
            elif "claude" in self.model_name.lower():
                from langchain_anthropic import ChatAnthropic
                self.llm = ChatAnthropic(
                    model=self.model_name,
                    temperature=self.temperature,
                    api_key=settings.ANTHROPIC_API_KEY
                )
            else:
                raise AgentError(f"Unsupported model: {self.model_name}")
                
            logger.info(f"Initialized LLM for {self.agent_name}")
            
        except ImportError as e:
            logger.error(f"Failed to import LLM library: {e}")
            raise AgentError(f"LLM library not available: {e}")
        except Exception as e:
            logger.error(f"Failed to initialize LLM: {e}")
            raise AgentError(f"LLM initialization failed: {e}")
    
    async def _call_llm(self, messages, **kwargs) -> Dict[str, Any]:
        """調用 LLM 並追蹤 token 使用量"""
        try:
            if not self.llm:
                raise AgentError("LLM not initialized")
            
            response = await self.llm.ainvoke(messages, **kwargs)
            
            # 嘗試獲取 token 使用量
            token_usage = 0
            if hasattr(response, 'response_metadata'):
                usage_info = response.response_metadata.get('token_usage', {})
                token_usage = usage_info.get('total_tokens', 0)
            
            return {
                "content": response.content,
                "token_usage": token_usage,
                "model": self.model_name
            }
            
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            raise AgentError(f"LLM call failed: {e}")
    
    def _format_system_message(self, content: str) -> Dict[str, str]:
        """格式化系統訊息"""
        return {"role": "system", "content": content}
    
    def _format_user_message(self, content: str) -> Dict[str, str]:
        """格式化用戶訊息"""
        return {"role": "user", "content": content}
