"""Tests for clinical evaluator agent."""
import pytest
from unittest.mock import patch, MagicMock

from agents import ClinicalEvaluatorAgent
from core.state import create_initial_state
from models import PolicyMatchResult


class TestClinicalEvaluatorAgent:
    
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
            "clinical_summary": "Patient with severe OA, conservative treatment failed. Eligible for TKA.",
        }
        
        self.state["policy_matches"] = [
            PolicyMatchResult(
                policy_id="ORTHO-001",
                policy_name="Total Knee Arthroplasty",
                service_category="Orthopedic Surgery",
                coverage_percentage=80.0,
                matched_codes={"procedures": ["27447"], "diagnoses": ["M17.11"]},
                required_criteria=["Conservative treatment failed", "Severe pain"],
                exclusions=[],
                limitations=["One per knee per lifetime"],
                pre_auth_required=True,
                pre_auth_timeline_days=5,
            )
        ]
    
    @patch("agents.clinical_evaluator.LLMService")
    def test_successful_clinical_evaluation(self, mock_llm):
        mock_llm_instance = MagicMock()
        evaluation_result = {
            "is_medically_necessary": True,
            "confidence_score": 0.92,
            "rationale": "Patient meets all medical necessity criteria for TKA",
            "supporting_evidence": [
                "Severe osteoarthritis documented",
                "Failed conservative treatment",
                "Functional impairment present"
            ],
            "clinical_guidelines": ["AAOS Guidelines", "Medicare LCD"],
            "alternatives_considered": ["Physical therapy", "Injection therapy"],
            "contraindications_checked": ["No significant cardiac history", "No uncontrolled diabetes"],
        }
        mock_llm_instance.evaluate_medical_necessity.return_value = evaluation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = ClinicalEvaluatorAgent()
        result = agent.process(self.state)
        
        assert result["should_terminate"] is False
        assert result["current_agent"] == "recommender"
        assert "clinical_evaluation" in result
        assert result["clinical_evaluation"]["is_medically_necessary"] is True
        assert result["clinical_evaluation"]["confidence_score"] == 0.92
    
    @patch("agents.clinical_evaluator.LLMService")
    def test_clinical_evaluation_not_medically_necessary(self, mock_llm):
        mock_llm_instance = MagicMock()
        evaluation_result = {
            "is_medically_necessary": False,
            "confidence_score": 0.78,
            "rationale": "Procedure not indicated based on clinical presentation",
            "supporting_evidence": ["Mild pain", "Good functional status"],
            "clinical_guidelines": ["AAOS Guidelines"],
            "alternatives_considered": ["Conservative management"],
            "contraindications_checked": [],
        }
        mock_llm_instance.evaluate_medical_necessity.return_value = evaluation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = ClinicalEvaluatorAgent()
        result = agent.process(self.state)
        
        assert result["should_terminate"] is False
        assert result["clinical_evaluation"]["is_medically_necessary"] is False
    
    @patch("agents.clinical_evaluator.LLMService")
    def test_clinical_evaluation_high_confidence(self, mock_llm):
        mock_llm_instance = MagicMock()
        evaluation_result = {
            "is_medically_necessary": True,
            "confidence_score": 0.99,
            "rationale": "Clear indication for procedure",
            "supporting_evidence": ["Multiple documented findings"],
            "clinical_guidelines": [],
            "alternatives_considered": [],
            "contraindications_checked": [],
        }
        mock_llm_instance.evaluate_medical_necessity.return_value = evaluation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = ClinicalEvaluatorAgent()
        result = agent.process(self.state)
        
        assert result["clinical_evaluation"]["confidence_score"] == 0.99
    
    @patch("agents.clinical_evaluator.LLMService")
    def test_clinical_evaluation_low_confidence(self, mock_llm):
        mock_llm_instance = MagicMock()
        evaluation_result = {
            "is_medically_necessary": True,
            "confidence_score": 0.55,
            "rationale": "Borderline case, limited evidence",
            "supporting_evidence": [],
            "clinical_guidelines": [],
            "alternatives_considered": [],
            "contraindications_checked": [],
        }
        mock_llm_instance.evaluate_medical_necessity.return_value = evaluation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = ClinicalEvaluatorAgent()
        result = agent.process(self.state)
        
        assert result["clinical_evaluation"]["confidence_score"] == 0.55
    
    @patch("agents.clinical_evaluator.LLMService")
    def test_supporting_evidence_captured(self, mock_llm):
        mock_llm_instance = MagicMock()
        evidence = [
            "X-ray shows severe OA",
            "MRI confirms cartilage loss",
            "Physical exam documents range limitation"
        ]
        evaluation_result = {
            "is_medically_necessary": True,
            "confidence_score": 0.90,
            "rationale": "All criteria met",
            "supporting_evidence": evidence,
            "clinical_guidelines": [],
            "alternatives_considered": [],
            "contraindications_checked": [],
        }
        mock_llm_instance.evaluate_medical_necessity.return_value = evaluation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = ClinicalEvaluatorAgent()
        result = agent.process(self.state)
        
        assert result["clinical_evaluation"]["supporting_evidence"] == evidence
    
    @patch("agents.clinical_evaluator.LLMService")
    def test_clinical_guidelines_referenced(self, mock_llm):
        mock_llm_instance = MagicMock()
        guidelines = ["AAOS TKA Guidelines 2023", "Medicare LCD L33822", "AAHC Appropriateness Criteria"]
        evaluation_result = {
            "is_medically_necessary": True,
            "confidence_score": 0.88,
            "rationale": "Guideline compliant",
            "supporting_evidence": [],
            "clinical_guidelines": guidelines,
            "alternatives_considered": [],
            "contraindications_checked": [],
        }
        mock_llm_instance.evaluate_medical_necessity.return_value = evaluation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = ClinicalEvaluatorAgent()
        result = agent.process(self.state)
        
        assert result["clinical_evaluation"]["guideline_references"] == guidelines
    
    @patch("agents.clinical_evaluator.LLMService")
    def test_alternatives_considered(self, mock_llm):
        mock_llm_instance = MagicMock()
        alternatives = [
            "Conservative management (PT, NSAIDs)",
            "Corticosteroid injections",
            "Viscosupplementation"
        ]
        evaluation_result = {
            "is_medically_necessary": True,
            "confidence_score": 0.85,
            "rationale": "Alternatives exhausted",
            "supporting_evidence": [],
            "clinical_guidelines": [],
            "alternatives_considered": alternatives,
            "contraindications_checked": [],
        }
        mock_llm_instance.evaluate_medical_necessity.return_value = evaluation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = ClinicalEvaluatorAgent()
        result = agent.process(self.state)
        
        assert result["clinical_evaluation"]["alternative_treatments_considered"] == alternatives
    
    @patch("agents.clinical_evaluator.LLMService")
    def test_contraindications_checked(self, mock_llm):
        mock_llm_instance = MagicMock()
        contraindications = [
            "No active infection",
            "No uncontrolled diabetes",
            "Adequate renal function",
            "No severe cardiac disease"
        ]
        evaluation_result = {
            "is_medically_necessary": True,
            "confidence_score": 0.90,
            "rationale": "No contraindications identified",
            "supporting_evidence": [],
            "clinical_guidelines": [],
            "alternatives_considered": [],
            "contraindications_checked": contraindications,
        }
        mock_llm_instance.evaluate_medical_necessity.return_value = evaluation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = ClinicalEvaluatorAgent()
        result = agent.process(self.state)
        
        assert result["clinical_evaluation"]["contraindications_checked"] == contraindications
    
    @patch("agents.clinical_evaluator.LLMService")
    def test_missing_extraction_data(self, mock_llm):
        mock_llm_instance = MagicMock()
        mock_llm.return_value = mock_llm_instance
        del self.state["extraction"]
        
        agent = ClinicalEvaluatorAgent()
        result = agent.process(self.state)
        
        assert result["should_terminate"] is True
        assert result["processing_status"] == "failed"
    
    @patch("agents.clinical_evaluator.LLMService")
    def test_missing_policy_matches(self, mock_llm):
        mock_llm_instance = MagicMock()
        mock_llm.return_value = mock_llm_instance
        del self.state["policy_matches"]
        
        agent = ClinicalEvaluatorAgent()
        result = agent.process(self.state)
        
        assert result["should_terminate"] is True
        assert result["processing_status"] == "failed"
    
    @patch("agents.clinical_evaluator.LLMService")
    def test_empty_policy_matches(self, mock_llm):
        mock_llm_instance = MagicMock()
        mock_llm.return_value = mock_llm_instance
        self.state["policy_matches"] = []
        
        agent = ClinicalEvaluatorAgent()
        result = agent.process(self.state)
        
        assert result["should_terminate"] is True
        assert result["processing_status"] == "failed"
    
    @patch("agents.clinical_evaluator.LLMService")
    def test_missing_diagnoses(self, mock_llm):
        mock_llm_instance = MagicMock()
        mock_llm.return_value = mock_llm_instance
        self.state["extraction"]["diagnoses"] = []
        
        agent = ClinicalEvaluatorAgent()
        result = agent.process(self.state)
        
        assert result["should_terminate"] is True
        assert result["processing_status"] == "failed"
    
    @patch("agents.clinical_evaluator.LLMService")
    def test_missing_procedures(self, mock_llm):
        mock_llm_instance = MagicMock()
        mock_llm.return_value = mock_llm_instance
        self.state["extraction"]["procedures"] = []
        
        agent = ClinicalEvaluatorAgent()
        result = agent.process(self.state)
        
        assert result["should_terminate"] is True
        assert result["processing_status"] == "failed"
    
    @patch("agents.clinical_evaluator.LLMService")
    def test_state_transitions_to_recommender(self, mock_llm):
        mock_llm_instance = MagicMock()
        evaluation_result = {
            "is_medically_necessary": True,
            "confidence_score": 0.90,
            "rationale": "Test rationale",
            "supporting_evidence": [],
            "clinical_guidelines": [],
            "alternatives_considered": [],
            "contraindications_checked": [],
        }
        mock_llm_instance.evaluate_medical_necessity.return_value = evaluation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = ClinicalEvaluatorAgent()
        result = agent.process(self.state)
        
        assert result["current_agent"] == "recommender"
    
    @patch("agents.clinical_evaluator.LLMService")
    def test_trace_entry_completed(self, mock_llm):
        mock_llm_instance = MagicMock()
        evaluation_result = {
            "is_medically_necessary": True,
            "confidence_score": 0.90,
            "rationale": "Test",
            "supporting_evidence": [],
            "clinical_guidelines": [],
            "alternatives_considered": [],
            "contraindications_checked": [],
        }
        mock_llm_instance.evaluate_medical_necessity.return_value = evaluation_result
        mock_llm.return_value = mock_llm_instance
        
        agent = ClinicalEvaluatorAgent()
        result = agent.process(self.state)
        
        assert len(result["trace"]) > 0
        trace = result["trace"][0]
        assert trace["agent_name"] == "clinical_evaluator"
        assert trace["status"] == "completed"
    
    @patch("agents.clinical_evaluator.LLMService")
    def test_evaluation_with_multiple_diagnoses(self, mock_llm):
        mock_llm_instance = MagicMock()
        evaluation_result = {
            "is_medically_necessary": True,
            "confidence_score": 0.85,
            "rationale": "Comorbidities increase necessity",
            "supporting_evidence": ["Multiple documented conditions"],
            "clinical_guidelines": [],
            "alternatives_considered": [],
            "contraindications_checked": [],
        }
        mock_llm_instance.evaluate_medical_necessity.return_value = evaluation_result
        mock_llm.return_value = mock_llm_instance
        
        self.state["extraction"]["diagnoses"] = [
            {"code": "M17.11", "description": "OA right knee", "is_primary": True},
            {"code": "E11.9", "description": "Type 2 diabetes", "is_primary": False},
        ]
        
        agent = ClinicalEvaluatorAgent()
        result = agent.process(self.state)
        
        assert result["should_terminate"] is False
        assert result["clinical_evaluation"]["confidence_score"] == 0.85


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
