"""Tests for base agent."""
import pytest
from unittest.mock import MagicMock

from agents import BaseAgent
from core.state import create_initial_state


class ConcreteAgent(BaseAgent):
    
    def process(self, state):
        trace_entry, transaction_id = self._start_processing(
            state,
            input_keys=["test_input"],
        )
        
        try:
            state = self._complete_processing(
                state,
                trace_entry,
                output_keys=["test_output"],
                tokens_used=50,
            )
            return state
        except Exception as e:
            return self._handle_error(state, trace_entry, e)


class TestBaseAgent:
    
    def setup_method(self):
        self.agent = ConcreteAgent("test_agent")
        self.state = create_initial_state(
            request_id="REQ-001",
            claim_id="CLM-001",
            transaction_id="TXN-001",
            clinical_document="Test document",
        )
    
    def test_agent_initialization(self):
        assert self.agent.agent_name == "test_agent"
        assert self.agent.get_agent_name() == "test_agent"
    
    def test_process_execution(self):
        result = self.agent.process(self.state)
        
        assert result is not None
        assert result["processing_status"] is not None
        assert len(result["trace"]) > 0
    
    def test_trace_entry_creation(self):
        result = self.agent.process(self.state)
        
        trace = result["trace"][0]
        assert trace["agent_name"] == "test_agent"
        assert "started_at" in trace
        assert "completed_at" in trace
        assert trace["status"] == "completed"
    
    def test_token_tracking(self):
        result = self.agent.process(self.state)
        
        assert result["total_tokens_used"] >= 50
        assert result["total_llm_calls"] >= 1
    
    def test_state_validation_passes(self):
        assert self.agent._validate_state(
            self.state,
            ["request_id", "claim_id"],
        ) is True
    
    def test_state_validation_fails(self):
        assert self.agent._validate_state(
            self.state,
            ["nonexistent_key"],
        ) is False
    
    def test_error_handling(self):
        trace_entry = {
            "agent_name": "test_agent",
            "started_at": "2024-01-01T00:00:00",
            "status": "in_progress",
            "tokens_used": 0,
            "input_keys": [],
            "output_keys": [],
            "completed_at": None,
            "duration_ms": None,
            "error": None,
        }
        
        error = Exception("Test error")
        result = self.agent._handle_error(self.state, trace_entry, error)
        
        assert result["should_terminate"] is True
        assert result["processing_status"] == "failed"
        assert "Test error" in result["error_message"]
        assert result["error_agent"] == "test_agent"
    
    def test_transaction_tracking(self):
        result = self.agent.process(self.state)
        
        assert result["transaction_id"] == "TXN-001"
        assert result["request_id"] == "REQ-001"
        assert result["claim_id"] == "CLM-001"
    
    def test_logging_integration(self):
        result = self.agent.process(self.state)
        
        assert result is not None
        assert len(result["trace"]) > 0
        
        trace = result["trace"][0]
        assert trace["duration_ms"] is not None
        assert trace["duration_ms"] >= 0


class TestBaseAgentAbstractness:
    
    def test_cannot_instantiate_abstract_base_agent(self):
        with pytest.raises(TypeError):
            BaseAgent("abstract_agent")
    
    def test_concrete_agent_must_implement_process(self):
        
        class IncompleteAgent(BaseAgent):
            pass
        
        with pytest.raises(TypeError):
            IncompleteAgent("incomplete")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
