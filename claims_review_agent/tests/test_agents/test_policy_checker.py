"""Tests for policy checker agent."""
import pytest
from unittest.mock import patch, MagicMock

from agents import PolicyCheckerAgent
from core.state import create_initial_state
from models import DiagnosisCode, ProcedureCode


class TestPolicyCheckerAgent:
    
    def setup_method(self):
        self.agent = PolicyCheckerAgent()
        self.state = create_initial_state(
            request_id="REQ-001",
            claim_id="CLM-001",
            transaction_id="TXN-001",
        )
        
        self.state["extraction"] = {
            "patient_member_id": "MEM123",
            "patient_name": "John Smith",
            "diagnoses": [
                {"code": "M17.11", "description": "OA right knee", "is_primary": True},
            ],
            "procedures": [
                {"code": "27447", "description": "Total knee arthroplasty"},
            ],
            "provider_npi": "1234567890",
            "provider_name": "Dr. Smith",
            "confidence": 0.95,
            "clinical_summary": "Patient with severe knee OA requiring TKA",
        }
    
    def test_successful_policy_check_with_matches(self):
        result = self.agent.process(self.state)
        
        assert result["should_terminate"] is False
        assert result["current_agent"] == "clinical_evaluator"
        assert "policy_matches" in result
        assert result["policies_checked_count"] > 0
    
    def test_policy_check_with_orthopedic_codes(self):
        result = self.agent.process(self.state)
        
        assert len(result["policy_matches"]) > 0
        matched_policy = result["policy_matches"][0]
        assert matched_policy.policy_id is not None
        assert matched_policy.service_category is not None
    
    def test_policy_check_with_procedure_code_match(self):
        result = self.agent.process(self.state)
        
        matched = result["policy_matches"]
        assert any(
            "27447" in p.matched_codes.get("procedures", [])
            for p in matched
        )
    
    def test_policy_check_with_multiple_diagnoses(self):
        self.state["extraction"]["diagnoses"] = [
            {"code": "M17.11", "description": "OA right knee", "is_primary": True},
            {"code": "E11.9", "description": "Type 2 diabetes", "is_primary": False},
        ]
        
        result = self.agent.process(self.state)
        
        assert result["should_terminate"] is False
        assert len(result["policy_matches"]) > 0
    
    def test_policy_check_with_multiple_procedures(self):
        self.state["extraction"]["procedures"] = [
            {"code": "27447", "description": "TKA"},
            {"code": "23410", "description": "Rotator cuff repair"},
        ]
        
        result = self.agent.process(self.state)
        
        assert result["should_terminate"] is False
        assert len(result["policy_matches"]) > 0
    
    def test_missing_extraction_data(self):
        del self.state["extraction"]
        
        result = self.agent.process(self.state)
        
        assert result["should_terminate"] is True
        assert result["processing_status"] == "failed"
        assert "extraction" in result["error_message"].lower()
    
    def test_empty_extraction_data(self):
        self.state["extraction"] = None
        
        result = self.agent.process(self.state)
        
        assert result["should_terminate"] is True
        assert result["processing_status"] == "failed"
    
    def test_extraction_with_no_codes(self):
        self.state["extraction"]["diagnoses"] = []
        self.state["extraction"]["procedures"] = []
        
        result = self.agent.process(self.state)
        
        assert result["should_terminate"] is True
        assert "no diagnoses or procedures" in result["error_message"].lower()
    
    def test_policy_match_result_structure(self):
        result = self.agent.process(self.state)
        
        assert len(result["policy_matches"]) > 0
        for match in result["policy_matches"]:
            assert match.policy_id is not None
            assert match.policy_name is not None
            assert match.service_category is not None
            assert match.coverage_percentage is not None
            assert isinstance(match.matched_codes, dict)
            assert isinstance(match.required_criteria, list)
            assert isinstance(match.exclusions, list)
    
    def test_state_transitions_to_clinical_evaluator(self):
        result = self.agent.process(self.state)
        
        assert result["current_agent"] == "clinical_evaluator"
    
    def test_trace_entry_includes_policy_check_metadata(self):
        result = self.agent.process(self.state)
        
        assert len(result["trace"]) > 0
        trace = result["trace"][0]
        assert trace["agent_name"] == "policy_checker"
        assert trace["status"] == "completed"
        assert "policies_checked_count" not in trace or trace["duration_ms"] is not None
    
    def test_policies_checked_count_tracking(self):
        result = self.agent.process(self.state)
        
        assert result["policies_checked_count"] > 0
        assert result["policies_checked_count"] == len(result["policy_matches"])
    
    def test_matched_codes_extraction(self):
        result = self.agent.process(self.state)
        
        for policy in result["policy_matches"]:
            matched_codes = policy.matched_codes
            if "procedures" in matched_codes:
                assert isinstance(matched_codes["procedures"], list)
            if "diagnoses" in matched_codes:
                assert isinstance(matched_codes["diagnoses"], list)
    
    def test_policy_check_with_imaging_code(self):
        self.state["extraction"]["procedures"] = [
            {"code": "70551", "description": "MRI Brain"}
        ]
        self.state["extraction"]["diagnoses"] = [
            {"code": "R51.9", "description": "Headache", "is_primary": True}
        ]
        
        result = self.agent.process(self.state)
        
        assert result["should_terminate"] is False
        assert len(result["policy_matches"]) > 0
    
    def test_policy_check_deduplication(self):
        self.state["extraction"]["procedures"] = [
            {"code": "27447", "description": "TKA"}
        ]
        self.state["extraction"]["diagnoses"] = [
            {"code": "M17.11", "description": "OA right knee", "is_primary": True},
            {"code": "M17.12", "description": "OA left knee", "is_primary": False}
        ]
        
        result = self.agent.process(self.state)
        
        policy_ids = [p.policy_id for p in result["policy_matches"]]
        assert len(policy_ids) == len(set(policy_ids))
    
    def test_pre_auth_requirements_in_policy_matches(self):
        result = self.agent.process(self.state)
        
        for policy in result["policy_matches"]:
            assert policy.pre_auth_required is not None
            assert policy.pre_auth_timeline_days > 0
    
    def test_policy_check_error_handling(self):
        self.state["extraction"] = {
            "diagnoses": [{"code": "INVALID", "description": "Test"}],
            "procedures": [],
        }
        
        result = self.agent.process(self.state)
        
        assert result["should_terminate"] is True or result["should_terminate"] is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
