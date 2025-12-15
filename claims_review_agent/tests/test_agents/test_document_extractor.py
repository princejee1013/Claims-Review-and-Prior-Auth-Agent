"""Tests for document extractor agent."""
import pytest
from unittest.mock import patch, MagicMock, Mock
import json

from agents import DocumentExtractorAgent
from core.state import create_initial_state


def _mock_settings():
    obj = MagicMock()
    obj.azure_openai_api_key = "test-key"
    obj.azure_openai_api_version = "2024-02-15-preview"
    obj.azure_openai_endpoint = "https://test.openai.azure.com/"
    obj.azure_openai_deployment_name = "gpt-4"
    obj.azure_openai_model_name = "gpt-4"
    return obj


class TestDocumentExtractorAgent:
    
    def setup_method(self):
        self.state = create_initial_state(
            request_id="REQ-001",
            claim_id="CLM-001",
            transaction_id="TXN-001",
            clinical_document="""
            Patient: John Smith
            DOB: 01/15/1980
            Member ID: MEM123456
            
            Diagnosis: Primary osteoarthritis of right knee (M17.11)
            Procedure: Total knee arthroplasty (CPT 27447)
            
            Provider: Dr. Sarah Johnson, NPI: 1234567890
            
            Clinical Notes: Patient has severe knee pain with failed conservative treatment.
            """,
        )
    
    @patch("agents.document_extractor.LLMService")
    def test_successful_extraction(self, mock_llm):
        mock_llm_instance = MagicMock()
        extracted = {
            "patient_name": "John Smith",
            "member_id": "MEM123456",
            "diagnoses": [{"code": "M17.11", "description": "Primary osteoarthritis, right knee", "is_primary": True}],
            "procedures": [{"code": "27447", "description": "Total knee arthroplasty"}],
            "provider_name": "Dr. Sarah Johnson",
            "provider_npi": "1234567890",
            "confidence_score": 0.95,
            "urgency_level": "routine",
        }
        mock_llm_instance.extract_structured_data.return_value = extracted
        mock_llm.return_value = mock_llm_instance
        
        agent = DocumentExtractorAgent()
        result = agent.process(self.state)
        
        assert result["extraction"] is not None
        assert result["extraction"]["patient_name"] == "John Smith"
        assert result["extraction"]["patient_member_id"] == "MEM123456"
        assert len(result["extraction"]["diagnoses"]) > 0
        assert len(result["extraction"]["procedures"]) > 0
        assert result["extraction"]["confidence"] == 0.95
    
    @patch("agents.document_extractor.LLMService")
    def test_extraction_with_multiple_diagnoses(self, mock_llm):
        mock_llm_instance = MagicMock()
        extracted = {
            "patient_name": "Jane Doe",
            "member_id": "MEM789",
            "diagnoses": [
                {"code": "M17.11", "description": "OA right knee", "is_primary": True},
                {"code": "E11.9", "description": "Type 2 diabetes", "is_primary": False},
                {"code": "I10", "description": "Essential hypertension", "is_primary": False},
            ],
            "procedures": [{"code": "27447", "description": "TKA"}],
            "provider_name": "Dr. James",
            "provider_npi": "9999999999",
            "confidence_score": 0.88,
            "urgency_level": "routine",
        }
        mock_llm_instance.extract_structured_data.return_value = extracted
        mock_llm.return_value = mock_llm_instance
        
        agent = DocumentExtractorAgent()
        result = agent.process(self.state)
        
        assert len(result["extraction"]["diagnoses"]) == 3
        assert result["extraction"]["diagnoses"][0]["is_primary"] is True
        assert result["extraction"]["diagnoses"][1]["is_primary"] is False
    
    @patch("agents.document_extractor.LLMService")
    def test_extraction_missing_optional_fields(self, mock_llm):
        mock_llm_instance = MagicMock()
        extracted = {
            "diagnoses": [{"code": "M17.11", "description": "OA", "is_primary": True}],
            "procedures": [{"code": "27447", "description": "TKA"}],
            "confidence_score": 0.70,
            "urgency_level": "routine",
        }
        mock_llm_instance.extract_structured_data.return_value = extracted
        mock_llm.return_value = mock_llm_instance
        
        agent = DocumentExtractorAgent()
        result = agent.process(self.state)
        
        assert result["extraction"] is not None
        assert result["extraction"]["patient_member_id"] is None
        assert result["extraction"]["provider_npi"] is None
        assert len(result["extraction"]["diagnoses"]) == 1
    
    @patch("agents.document_extractor.LLMService")
    def test_extraction_with_empty_diagnoses(self, mock_llm):
        mock_llm_instance = MagicMock()
        extracted = {
            "patient_name": "Test Patient",
            "member_id": "MEM999",
            "diagnoses": [],
            "procedures": [{"code": "27447", "description": "TKA"}],
            "confidence_score": 0.80,
            "urgency_level": "routine",
        }
        mock_llm_instance.extract_structured_data.return_value = extracted
        mock_llm.return_value = mock_llm_instance
        
        agent = DocumentExtractorAgent()
        result = agent.process(self.state)
        
        assert result["extraction"]["diagnoses"] == []
        assert len(result["extraction"]["procedures"]) == 1
    
    @patch("agents.document_extractor.LLMService")
    def test_extraction_llm_error(self, mock_llm):
        mock_llm_instance = MagicMock()
        mock_llm_instance.extract_structured_data.return_value = {
            "error": "parsing_failed",
            "raw_response": "Invalid JSON from LLM"
        }
        mock_llm.return_value = mock_llm_instance
        
        agent = DocumentExtractorAgent()
        result = agent.process(self.state)
        
        assert result["should_terminate"] is True
        assert result["processing_status"] == "failed"
        assert "extraction failed" in result["error_message"].lower()
    
    @patch("agents.document_extractor.LLMService")
    def test_missing_clinical_document(self, mock_llm):
        mock_llm.return_value = MagicMock()
        agent = DocumentExtractorAgent()
        
        state = create_initial_state(
            request_id="REQ-002",
            claim_id="CLM-002",
            transaction_id="TXN-002",
        )
        
        result = agent.process(state)
        
        assert result["should_terminate"] is True
        assert result["processing_status"] == "failed"
        assert "missing" in result["error_message"].lower() or "raw_clinical_document" in result["error_message"]
    
    @patch("agents.document_extractor.LLMService")
    def test_state_transitions_to_policy_checker(self, mock_llm):
        mock_llm_instance = MagicMock()
        extracted = {
            "patient_name": "John",
            "member_id": "MEM001",
            "diagnoses": [{"code": "M17.11", "description": "OA", "is_primary": True}],
            "procedures": [{"code": "27447", "description": "TKA"}],
            "confidence_score": 0.85,
            "urgency_level": "routine",
        }
        mock_llm_instance.extract_structured_data.return_value = extracted
        mock_llm.return_value = mock_llm_instance
        
        agent = DocumentExtractorAgent()
        result = agent.process(self.state)
        
        assert result["current_agent"] == "policy_checker"
    
    @patch("agents.document_extractor.LLMService")
    def test_trace_entry_includes_extraction_metadata(self, mock_llm):
        mock_llm_instance = MagicMock()
        extracted = {
            "patient_name": "Test",
            "member_id": "MEM",
            "diagnoses": [{"code": "M17.11", "description": "OA", "is_primary": True}],
            "procedures": [{"code": "27447", "description": "TKA"}],
            "confidence_score": 0.92,
            "urgency_level": "routine",
        }
        mock_llm_instance.extract_structured_data.return_value = extracted
        mock_llm.return_value = mock_llm_instance
        
        agent = DocumentExtractorAgent()
        result = agent.process(self.state)
        
        assert len(result["trace"]) > 0
        trace = result["trace"][0]
        assert trace["agent_name"] == "document_extractor"
        assert trace["status"] == "completed"
        assert trace["duration_ms"] is not None
    
    @patch("agents.document_extractor.LLMService")
    def test_clinical_summary_generation(self, mock_llm):
        mock_llm_instance = MagicMock()
        extracted = {
            "patient_name": "John Smith",
            "member_id": "MEM123",
            "diagnoses": [{"code": "M17.11", "description": "Osteoarthritis right knee", "is_primary": True}],
            "procedures": [{"code": "27447", "description": "Total knee arthroplasty"}],
            "provider_name": "Dr. Sarah Johnson",
            "provider_npi": "1234567890",
            "confidence_score": 0.90,
            "urgency_level": "routine",
        }
        mock_llm_instance.extract_structured_data.return_value = extracted
        mock_llm.return_value = mock_llm_instance
        
        agent = DocumentExtractorAgent()
        result = agent.process(self.state)
        
        summary = result["extraction"]["clinical_summary"]
        assert "John Smith" in summary
        assert "M17.11" in summary
        assert "27447" in summary
        assert "Dr. Sarah Johnson" in summary


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
