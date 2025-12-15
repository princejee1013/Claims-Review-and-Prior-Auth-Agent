"""Tests for recommender agent."""
import pytest
from unittest.mock import patch, MagicMock

from agents import RecommenderAgent
from core.state import create_initial_state
from models import PolicyMatchResult


class TestRecommenderAgent:
    
    def setup_method(self):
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
            "clinical_summary": "Patient with severe OA, conservative treatment failed.",
        }
        
        self.state["policy_matches"] = [
            PolicyMatchResult(
                policy_id="ORTHO-001",
                policy_name="Total Knee Arthroplasty",
                service_category="Orthopedic Surgery",
                coverage_percentage=80.0,
                matched_codes={"procedures": ["27447"], "diagnoses": ["M17.11"]},
                required_criteria=["Conservative treatment failed"],
                exclusions=[],
                limitations=["One per knee per lifetime"],
                pre_auth_required=True,
                pre_auth_timeline_days=5,
            )
        ]
        
        self.state["clinical_evaluation"] = {
            "is_medically_necessary": True,
            "confidence_score": 0.92,
            "clinical_rationale": "Patient meets all criteria for TKA",
            "supporting_evidence": ["Severe OA", "Failed conservative treatment"],
            "guideline_references": ["AAOS Guidelines"],
            "alternative_treatments_considered": ["PT", "Injections"],
            "contraindications_checked": [],
        }
    
    @patch("agents.recommender.LLMService")
    def test_successful_approval_recommendation(self, mock_llm):
        mock_llm_instance = MagicMock()
        recommendation_result = {
            "decision": "APPROVED",
            "confidence_score": 0.95,
            "reasoning": "Patient meets all medical necessity and policy criteria",
            "conditions": ["Pre-auth confirmation within 5 days", "Facility pre-approval required"],
            "appeal_instructions": "Appeal period: 30 days from denial",
            "required_documentation": ["Pre-op clearance", "Insurance verification"],
        }
        mock_llm_instance.make_recommendation.return_value = recommendation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = RecommenderAgent()
        result = agent.process(self.state)
        
        assert result["should_terminate"] is False
        assert result["current_agent"] == "output_formatter"
        assert "recommendation" in result
        assert result["recommendation"]["decision"] == "APPROVED"
        assert result["recommendation"]["confidence_score"] == 0.95
    
    @patch("agents.recommender.LLMService")
    def test_denial_recommendation(self, mock_llm):
        mock_llm_instance = MagicMock()
        recommendation_result = {
            "decision": "DENIED",
            "confidence_score": 0.88,
            "reasoning": "Not medically necessary - alternative treatment indicated",
            "conditions": [],
            "appeal_instructions": "Submit additional clinical evidence within 30 days",
            "required_documentation": [],
        }
        mock_llm_instance.make_recommendation.return_value = recommendation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = RecommenderAgent()
        result = agent.process(self.state)
        
        assert result["recommendation"]["decision"] == "DENIED"
        assert result["recommendation"]["confidence_score"] == 0.88
    
    @patch("agents.recommender.LLMService")
    def test_pending_info_recommendation(self, mock_llm):
        mock_llm_instance = MagicMock()
        recommendation_result = {
            "decision": "PENDING_INFO",
            "confidence_score": 0.72,
            "reasoning": "Additional clinical documentation required",
            "conditions": ["Require updated imaging", "Specialist consultation needed"],
            "appeal_instructions": "",
            "required_documentation": ["Recent MRI", "Orthopedic consultation note"],
        }
        mock_llm_instance.make_recommendation.return_value = recommendation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = RecommenderAgent()
        result = agent.process(self.state)
        
        assert result["recommendation"]["decision"] == "PENDING_INFO"
        assert len(result["recommendation"]["required_documentation"]) == 2
    
    @patch("agents.recommender.LLMService")
    def test_recommendation_with_high_confidence(self, mock_llm):
        mock_llm_instance = MagicMock()
        recommendation_result = {
            "decision": "APPROVED",
            "confidence_score": 0.99,
            "reasoning": "Clear indication, all criteria met",
            "conditions": [],
            "appeal_instructions": "",
            "required_documentation": [],
        }
        mock_llm_instance.make_recommendation.return_value = recommendation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = RecommenderAgent()
        result = agent.process(self.state)
        
        assert result["recommendation"]["confidence_score"] == 0.99
    
    @patch("agents.recommender.LLMService")
    def test_recommendation_with_low_confidence(self, mock_llm):
        mock_llm_instance = MagicMock()
        recommendation_result = {
            "decision": "PENDING_INFO",
            "confidence_score": 0.55,
            "reasoning": "Borderline case, unclear indication",
            "conditions": ["Require specialist opinion"],
            "appeal_instructions": "",
            "required_documentation": ["Specialist consultation"],
        }
        mock_llm_instance.make_recommendation.return_value = recommendation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = RecommenderAgent()
        result = agent.process(self.state)
        
        assert result["recommendation"]["confidence_score"] == 0.55
    
    @patch("agents.recommender.LLMService")
    def test_recommendation_with_multiple_conditions(self, mock_llm):
        mock_llm_instance = MagicMock()
        conditions = [
            "Pre-auth required within 5 days",
            "Facility must be in-network",
            "Surgeon must be board-certified",
            "Post-op rehab follow-up required"
        ]
        recommendation_result = {
            "decision": "APPROVED",
            "confidence_score": 0.90,
            "reasoning": "Approved with standard conditions",
            "conditions": conditions,
            "appeal_instructions": "",
            "required_documentation": [],
        }
        mock_llm_instance.make_recommendation.return_value = recommendation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = RecommenderAgent()
        result = agent.process(self.state)
        
        assert len(result["recommendation"]["conditions"]) == 4
        assert "Pre-auth required" in result["recommendation"]["conditions"][0]
    
    @patch("agents.recommender.LLMService")
    def test_recommendation_with_required_documentation(self, mock_llm):
        mock_llm_instance = MagicMock()
        docs = [
            "Pre-operative clearance from PCP",
            "Recent imaging (MRI or X-ray)",
            "Physical therapy evaluation",
            "Insurance verification letter"
        ]
        recommendation_result = {
            "decision": "PENDING_INFO",
            "confidence_score": 0.75,
            "reasoning": "Approved pending documentation",
            "conditions": ["Submit documentation within 10 days"],
            "appeal_instructions": "",
            "required_documentation": docs,
        }
        mock_llm_instance.make_recommendation.return_value = recommendation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = RecommenderAgent()
        result = agent.process(self.state)
        
        assert len(result["recommendation"]["required_documentation"]) == 4
    
    @patch("agents.recommender.LLMService")
    def test_recommendation_with_appeal_instructions(self, mock_llm):
        mock_llm_instance = MagicMock()
        appeal_text = "If denied, you may appeal within 30 days by submitting additional clinical evidence to appeals@insurer.com"
        recommendation_result = {
            "decision": "DENIED",
            "confidence_score": 0.82,
            "reasoning": "Experimental procedure not covered",
            "conditions": [],
            "appeal_instructions": appeal_text,
            "required_documentation": [],
        }
        mock_llm_instance.make_recommendation.return_value = recommendation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = RecommenderAgent()
        result = agent.process(self.state)
        
        assert result["recommendation"]["appeal_instructions"] == appeal_text
    
    @patch("agents.recommender.LLMService")
    def test_missing_extraction_data(self, mock_llm):
        mock_llm_instance = MagicMock()
        mock_llm.return_value = mock_llm_instance
        del self.state["extraction"]
        
        agent = RecommenderAgent()
        result = agent.process(self.state)
        
        assert result["should_terminate"] is True
        assert result["processing_status"] == "failed"
    
    @patch("agents.recommender.LLMService")
    def test_missing_policy_matches(self, mock_llm):
        mock_llm_instance = MagicMock()
        mock_llm.return_value = mock_llm_instance
        del self.state["policy_matches"]
        
        agent = RecommenderAgent()
        result = agent.process(self.state)
        
        assert result["should_terminate"] is True
        assert result["processing_status"] == "failed"
    
    @patch("agents.recommender.LLMService")
    def test_missing_clinical_evaluation(self, mock_llm):
        mock_llm_instance = MagicMock()
        mock_llm.return_value = mock_llm_instance
        del self.state["clinical_evaluation"]
        
        agent = RecommenderAgent()
        result = agent.process(self.state)
        
        assert result["should_terminate"] is True
        assert result["processing_status"] == "failed"
    
    @patch("agents.recommender.LLMService")
    def test_state_transitions_to_output_formatter(self, mock_llm):
        mock_llm_instance = MagicMock()
        recommendation_result = {
            "decision": "APPROVED",
            "confidence_score": 0.90,
            "reasoning": "Test",
            "conditions": [],
            "appeal_instructions": "",
            "required_documentation": [],
        }
        mock_llm_instance.make_recommendation.return_value = recommendation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = RecommenderAgent()
        result = agent.process(self.state)
        
        assert result["current_agent"] == "output_formatter"
    
    @patch("agents.recommender.LLMService")
    def test_trace_entry_completed(self, mock_llm):
        mock_llm_instance = MagicMock()
        recommendation_result = {
            "decision": "APPROVED",
            "confidence_score": 0.90,
            "reasoning": "Test",
            "conditions": [],
            "appeal_instructions": "",
            "required_documentation": [],
        }
        mock_llm_instance.make_recommendation.return_value = recommendation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = RecommenderAgent()
        result = agent.process(self.state)
        
        assert len(result["trace"]) > 0
        trace = result["trace"][0]
        assert trace["agent_name"] == "recommender"
        assert trace["status"] == "completed"
    
    @patch("agents.recommender.LLMService")
    def test_recommendation_with_multiple_policies(self, mock_llm):
        mock_llm_instance = MagicMock()
        recommendation_result = {
            "decision": "APPROVED",
            "confidence_score": 0.88,
            "reasoning": "Covered under multiple applicable policies",
            "conditions": ["Use preferred facility"],
            "appeal_instructions": "",
            "required_documentation": [],
        }
        mock_llm_instance.make_recommendation.return_value = recommendation_result
        mock_llm.return_value = mock_llm_instance
        
        self.state["policy_matches"] = [
            PolicyMatchResult(
                policy_id="ORTHO-001",
                policy_name="Total Knee Arthroplasty",
                service_category="Orthopedic Surgery",
                coverage_percentage=80.0,
                matched_codes={"procedures": ["27447"]},
                required_criteria=[],
                exclusions=[],
                limitations=[],
                pre_auth_required=True,
                pre_auth_timeline_days=5,
            ),
            PolicyMatchResult(
                policy_id="SURGICAL-001",
                policy_name="Surgical Procedures",
                service_category="General Surgery",
                coverage_percentage=70.0,
                matched_codes={"procedures": ["27447"]},
                required_criteria=[],
                exclusions=[],
                limitations=[],
                pre_auth_required=True,
                pre_auth_timeline_days=10,
            ),
        ]
        
        agent = RecommenderAgent()
        result = agent.process(self.state)
        
        assert result["should_terminate"] is False
        assert result["recommendation"]["decision"] == "APPROVED"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
