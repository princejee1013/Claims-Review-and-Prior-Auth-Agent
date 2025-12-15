from datetime import date
from typing import Optional, Any
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator, model_validator


def generate_request_id() -> str:
    return f"REQ-{uuid4().hex[:12].upper()}"


def generate_claim_id() -> str:
    return f"CLM-{uuid4().hex[:12].upper()}"


class DiagnosisInput(BaseModel):
    
    code: str = Field(..., min_length=3)
    description: Optional[str] = None
    is_primary: bool = False


class ProcedureInput(BaseModel):
    
    code: str = Field(..., min_length=5, max_length=5)
    description: Optional[str] = None
    modifiers: list[str] = Field(default_factory=list)


class PatientInput(BaseModel):
    
    member_id: str = Field(..., min_length=4)
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None


class ProviderInput(BaseModel):
    
    npi: str = Field(..., min_length=10, max_length=10)
    name: Optional[str] = None
    specialty: Optional[str] = None


class ServiceInput(BaseModel):
    
    service_type: str
    place_of_service: Optional[str] = None
    service_date_from: Optional[date] = None
    service_date_to: Optional[date] = None
    quantity: int = Field(default=1, ge=1)


class PriorAuthRequest(BaseModel):
    
    request_id: str = Field(default_factory=generate_request_id)
    claim_id: str = Field(default_factory=generate_claim_id)
    
    # primary input - at least one must be provided
    clinical_document: Optional[str] = None
    
    # optional structured data - can supplement or replace document
    patient: Optional[PatientInput] = None
    requesting_provider: Optional[ProviderInput] = None
    diagnoses: list[DiagnosisInput] = Field(default_factory=list)
    procedures: list[ProcedureInput] = Field(default_factory=list)
    service: Optional[ServiceInput] = None
    
    # request metadata
    urgency: str = Field(default="routine")
    payer_id: Optional[str] = None
    
    # caller context
    source_system: Optional[str] = None
    correlation_id: Optional[str] = None
    
    @model_validator(mode="after")
    def validate_has_input(self) -> "PriorAuthRequest":
        has_document = bool(self.clinical_document and self.clinical_document.strip())
        has_structured = bool(self.diagnoses or self.procedures)
        
        if not has_document and not has_structured:
            raise ValueError(
                "Request must contain either clinical_document or structured data (diagnoses/procedures)"
            )
        return self
    
    @field_validator("clinical_document")
    @classmethod
    def validate_document_length(cls, v: Optional[str]) -> Optional[str]:
        if v and len(v) > 50000:
            raise ValueError("Clinical document exceeds maximum length of 50000 characters")
        return v
    
    @field_validator("urgency")
    @classmethod
    def validate_urgency(cls, v: str) -> str:
        allowed = {"routine", "urgent", "emergent"}
        v_lower = v.lower().strip()
        if v_lower not in allowed:
            raise ValueError(f"Urgency must be one of: {allowed}")
        return v_lower


class BatchPriorAuthRequest(BaseModel):
    
    batch_id: str = Field(default_factory=lambda: f"BATCH-{uuid4().hex[:8].upper()}")
    requests: list[PriorAuthRequest] = Field(..., min_length=1, max_length=100)
    priority: str = Field(default="normal")
    callback_url: Optional[str] = None
    
    @property
    def request_count(self) -> int:
        return len(self.requests)


class HealthCheckRequest(BaseModel):
    
    include_dependencies: bool = Field(default=False)
    include_metrics: bool = Field(default=False)