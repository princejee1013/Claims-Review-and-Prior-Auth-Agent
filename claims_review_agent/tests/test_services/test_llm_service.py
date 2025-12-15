"""Tests for LLM service."""
import json
import pytest
from unittest.mock import patch, MagicMock

from services.llm_service import LLMService, LLMResponse


def _mock_settings():
    obj = MagicMock()
    obj.azure_openai_api_key = "test-key"
    obj.azure_openai_api_version = "2024-02-15-preview"
    obj.azure_openai_endpoint = "https://test.openai.azure.com/"
    obj.azure_openai_deployment_name = "gpt-4"
    obj.azure_openai_model_name = "gpt-4"
    return obj


class TestLLMResponse:
    
    def test_response_creation(self):
        response = LLMResponse(
            content="Test response",
            tokens_used=100,
            model="gpt-4",
            finish_reason="stop",
        )
        assert response.content == "Test response"
        assert response.tokens_used == 100
        assert response.model == "gpt-4"
    
    def test_response_to_dict(self):
        response = LLMResponse(
            content="Test",
            tokens_used=50,
            model="gpt-4",
        )
        data = response.to_dict()
        assert data["content"] == "Test"
        assert data["tokens_used"] == 50
        assert "created_at" in data


class TestLLMService:
    
    @patch("services.llm_service.get_settings")
    @patch("services.llm_service.AzureOpenAI")
    def test_service_initialization(self, mock_azure, mock_get_settings):
        mock_get_settings.return_value = _mock_settings()
        mock_azure.return_value = MagicMock()
        service = LLMService()
        assert service._model_name is not None
        assert service._deployment_name is not None
    
    @patch("services.llm_service.get_settings")
    @patch("services.llm_service.AzureOpenAI")
    def test_llm_call_success(self, mock_azure, mock_get_settings):
        mock_get_settings.return_value = _mock_settings()
        mock_client = MagicMock()
        mock_azure.return_value = mock_client
        
        mock_response = MagicMock()
        mock_response.choices[0].message.content = "Test response"
        mock_response.choices[0].finish_reason = "stop"
        mock_response.usage.total_tokens = 100
        mock_client.chat.completions.create.return_value = mock_response
        
        service = LLMService()
        result = service.call([{"role": "user", "content": "Test"}])
        
        assert result.content == "Test response"
        assert result.tokens_used == 100
        assert result.finish_reason == "stop"
    
    @patch("services.llm_service.get_settings")
    @patch("services.llm_service.AzureOpenAI")
    def test_extract_structured_data(self, mock_azure, mock_get_settings):
        mock_get_settings.return_value = _mock_settings()
        mock_client = MagicMock()
        mock_azure.return_value = mock_client
        
        extracted_data = {
            "patient_name": "John Doe",
            "member_id": "MEM123",
            "diagnoses": [{"code": "M17.11", "description": "Osteoarthritis"}],
            "procedures": [{"code": "27447", "description": "TKA"}],
            "confidence_score": 0.95,
        }
        
        mock_response = MagicMock()
        mock_response.choices[0].message.content = json.dumps(extracted_data)
        mock_response.choices[0].finish_reason = "stop"
        mock_response.usage.total_tokens = 500
        mock_client.chat.completions.create.return_value = mock_response
        
        service = LLMService()
        result = service.extract_structured_data("Sample clinical document")
        
        assert result["patient_name"] == "John Doe"
        assert result["member_id"] == "MEM123"
    
    @patch("services.llm_service.get_settings")
    @patch("services.llm_service.AzureOpenAI")
    def test_evaluate_medical_necessity(self, mock_azure, mock_get_settings):
        mock_get_settings.return_value = _mock_settings()
        mock_client = MagicMock()
        mock_azure.return_value = mock_client
        
        evaluation = {
            "is_medically_necessary": True,
            "confidence_score": 0.88,
            "rationale": "Meets criteria",
            "met_criteria": ["Failed conservative treatment"],
        }
        
        mock_response = MagicMock()
        mock_response.choices[0].message.content = json.dumps(evaluation)
        mock_response.choices[0].finish_reason = "stop"
        mock_response.usage.total_tokens = 400
        mock_client.chat.completions.create.return_value = mock_response
        
        service = LLMService()
        result = service.evaluate_medical_necessity(
            clinical_summary="Patient with osteoarthritis",
            diagnosis_codes=["M17.11"],
            procedure_code="27447",
            required_criteria=["Failed conservative treatment"],
        )
        
        assert result["is_medically_necessary"] is True
        assert result["confidence_score"] == 0.88
    
    @patch("services.llm_service.get_settings")
    @patch("services.llm_service.AzureOpenAI")
    def test_make_recommendation(self, mock_azure, mock_get_settings):
        mock_get_settings.return_value = _mock_settings()
        mock_client = MagicMock()
        mock_azure.return_value = mock_client
        
        recommendation = {
            "recommendation": "APPROVED",
            "confidence": 0.92,
            "reasoning": "Meets criteria",
            "conditions": ["Pre-authorization valid for 30 days"],
        }
        
        mock_response = MagicMock()
        mock_response.choices[0].message.content = json.dumps(recommendation)
        mock_response.choices[0].finish_reason = "stop"
        mock_response.usage.total_tokens = 300
        mock_client.chat.completions.create.return_value = mock_response
        
        service = LLMService()
        result = service.make_recommendation(
            clinical_summary="Test",
            policy_coverage=True,
            criteria_met=["Failed conservative treatment"],
            criteria_not_met=[],
            medical_necessity_score=0.88,
        )
        
        assert result["recommendation"] == "APPROVED"
        assert result["confidence"] == 0.92
    
    @patch("services.llm_service.get_settings")
    @patch("services.llm_service.AzureOpenAI")
    def test_summarize_clinical_document(self, mock_azure, mock_get_settings):
        mock_get_settings.return_value = _mock_settings()
        mock_client = MagicMock()
        mock_azure.return_value = mock_client
        
        summary = "Patient presents with severe knee pain due to osteoarthritis."
        
        mock_response = MagicMock()
        mock_response.choices[0].message.content = summary
        mock_response.choices[0].finish_reason = "stop"
        mock_response.usage.total_tokens = 50
        mock_client.chat.completions.create.return_value = mock_response
        
        service = LLMService()
        result = service.summarize_clinical_document("Long clinical document...")
        
        assert result == summary
    
    @patch("services.llm_service.get_settings")
    @patch("services.llm_service.AzureOpenAI")
    def test_get_service_stats(self, mock_azure, mock_get_settings):
        mock_get_settings.return_value = _mock_settings()
        mock_azure.return_value = MagicMock()
        service = LLMService()
        stats = service.get_service_stats()
        
        assert "model" in stats
        assert "deployment" in stats
        assert "temperature" in stats
        assert "max_tokens" in stats


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
