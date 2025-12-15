from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from datetime import datetime

from core.state import ClaimState, create_trace_entry, complete_trace_entry, fail_trace_entry
from config.logging_config import DebugLogger


class BaseAgent(ABC):
    
    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        self._logger = DebugLogger(component=agent_name)
    
    @abstractmethod
    def process(self, state: ClaimState) -> ClaimState:
        
        pass
    
    def _start_processing(self, state: ClaimState, input_keys: list[str]) -> tuple:
        
        transaction_id = state.get("transaction_id", "unknown")
        trace_entry = create_trace_entry(
            agent_name=self.agent_name,
            input_keys=input_keys,
        )
        
        self._logger.info(
            f"starting {self.agent_name}",
            transaction_id=transaction_id,
            input_keys=input_keys,
        )
        
        return trace_entry, transaction_id
    
    def _complete_processing(
        self,
        state: ClaimState,
        trace_entry: dict,
        output_keys: list[str],
        tokens_used: int = 0,
    ) -> ClaimState:
        
        completed_entry = complete_trace_entry(
            trace_entry,
            output_keys=output_keys,
            tokens_used=tokens_used,
        )
        
        transaction_id = state.get("transaction_id", "unknown")
        duration_ms = completed_entry.get("duration_ms", 0)
        
        self._logger.info(
            f"{self.agent_name} completed",
            transaction_id=transaction_id,
            duration_ms=duration_ms,
            tokens_used=tokens_used,
        )
        
        state["trace"].append(completed_entry)
        state["total_llm_calls"] += 1
        state["total_tokens_used"] += tokens_used
        state["processing_status"] = "completed"
        
        return state
    
    def _handle_error(
        self,
        state: ClaimState,
        trace_entry: dict,
        error: Exception,
    ) -> ClaimState:
        
        error_message = str(error)
        failed_entry = fail_trace_entry(trace_entry, error_message)
        
        transaction_id = state.get("transaction_id", "unknown")
        
        self._logger.error(
            f"{self.agent_name} failed",
            transaction_id=transaction_id,
            error=error_message,
            error_type=type(error).__name__,
        )
        
        return {
            **state,
            "processing_status": "failed",
            "should_terminate": True,
            "termination_reason": f"Agent {self.agent_name} failed: {error_message}",
            "error_code": f"{self.agent_name.upper()}_ERROR",
            "error_message": error_message,
            "error_agent": self.agent_name,
            "trace": [failed_entry],
        }
    
    def _validate_state(self, state: ClaimState, required_keys: list[str]) -> bool:
        
        for key in required_keys:
            if key not in state or state[key] is None:
                self._logger.warning(
                    f"missing required state key: {key}",
                    agent=self.agent_name,
                )
                return False
        return True
    
    def _log_step(self, message: str, **kwargs):
        
        self._logger.debug(message, **kwargs)
    
    def get_agent_name(self) -> str:
        
        return self.agent_name
