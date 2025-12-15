import pytest
from datetime import date
from pydantic import ValidationError

from models.domain_models import DiagnosisCode, ProcedureCode, PatientInfo, ProviderInfo
from models.request_models import PriorAuthRequest, DiagnosisInput, ProcedureInput
from core.state import create_initial_state, create_trace_entry, complete_trace_entry


class TestDiagnosisCode:
    
    def test_valid_icd10_simple(self):
        dx = DiagnosisCode(code="E11.9", description="Type 2 diabetes")
        assert dx.code == "E11.9"
    
    def test_valid_icd10_no_decimal(self):
        dx = DiagnosisCode(code="J069")
        assert dx.code == "J069"
    
    def test_valid_icd10_long_code(self):
        dx = DiagnosisCode(code="S72.001A")
        assert dx.code == "S72.001A"
    
    def test_invalid_icd10_number_first(self):
        with pytest.raises(ValidationError):
            DiagnosisCode(code="123.45")
    
    def test_invalid_icd10_too_short(self):
        with pytest.raises(ValidationError):
            DiagnosisCode(code="A1")
    
    def test_code_uppercase_conversion(self):
        dx = DiagnosisCode(code="e11.9")
        assert dx.code == "E11.9"


class TestProcedureCode:
    
    def test_valid_cpt(self):
        proc = ProcedureCode(code="99213", description="Office visit")
        assert proc.code == "99213"
    
    def test_valid_cpt_surgery(self):
        proc = ProcedureCode(code="27447")
        assert proc.code == "27447"
    
    def test_invalid_cpt_letters(self):
        with pytest.raises(ValidationError):
            ProcedureCode(code="9921A")
    
    def test_invalid_cpt_too_short(self):
        with pytest.raises(ValidationError):
            ProcedureCode(code="9921")
    
    def test_invalid_cpt_too_long(self):
        with pytest.raises(ValidationError):
            ProcedureCode(code="992133")


class TestPatientInfo:
    
    def test_basic_patient(self):
        patient = PatientInfo(
            member_id="ABC123456789",
            first_name="John",
            last_name="Doe",
        )
        assert patient.member_id == "ABC123456789"
    
    def test_age_calculation(self):
        patient = PatientInfo(
            member_id="TEST123",
            date_of_birth=date(1980, 1, 15),
        )
        # age depends on current date but should be reasonable
        assert patient.age_years is not None
        assert 40 <= patient.age_years <= 50
    
    def test_age_none_without_dob(self):
        patient = PatientInfo(member_id="TEST123")
        assert patient.age_years is None


class TestProviderInfo:
    
    def test_valid_npi(self):
        provider = ProviderInfo(npi="1234567890", name="Dr. Smith")
        assert provider.npi == "1234567890"
    
    def test_invalid_npi_short(self):
        with pytest.raises(ValidationError):
            ProviderInfo(npi="123456789")
    
    def test_invalid_npi_letters(self):
        with pytest.raises(ValidationError):
            ProviderInfo(npi="123456789A")


class TestPriorAuthRequest:
    
    def test_valid_with_document(self):
        request = PriorAuthRequest(
            clinical_document="Patient presents with knee pain..."
        )
        assert request.clinical_document is not None
        assert request.request_id.startswith("REQ-")
    
    def test_valid_with_structured_data(self):
        request = PriorAuthRequest(
            diagnoses=[DiagnosisInput(code="M17.11", description="Primary OA right knee")],
            procedures=[ProcedureInput(code="27447", description="TKA")],
        )
        assert len(request.diagnoses) == 1
    
    def test_invalid_no_input(self):
        with pytest.raises(ValidationError):
            PriorAuthRequest()
    
    def test_invalid_empty_document(self):
        with pytest.raises(ValidationError):
            PriorAuthRequest(clinical_document="   ")
    
    def test_urgency_validation(self):
        request = PriorAuthRequest(
            clinical_document="test document",
            urgency="URGENT",
        )
        assert request.urgency == "urgent"
    
    def test_invalid_urgency(self):
        with pytest.raises(ValidationError):
            PriorAuthRequest(
                clinical_document="test document",
                urgency="immediate",
            )


class TestClaimState:
    
    def test_initial_state_creation(self):
        state = create_initial_state(
            request_id="REQ-123",
            claim_id="CLM-456",
            transaction_id="TXN-789",
            clinical_document="Patient presents with...",
        )
        assert state["request_id"] == "REQ-123"
        assert state["processing_status"] == "pending"
        assert state["should_terminate"] is False
        assert len(state["trace"]) == 0
    
    def test_trace_entry_lifecycle(self):
        entry = create_trace_entry("document_extractor", input_keys=["raw_clinical_document"])
        assert entry["status"] == "in_progress"
        assert entry["agent_name"] == "document_extractor"
        
        completed = complete_trace_entry(entry, output_keys=["extraction"], tokens_used=150)
        assert completed["status"] == "completed"
        assert completed["tokens_used"] == 150
        assert completed["duration_ms"] is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])