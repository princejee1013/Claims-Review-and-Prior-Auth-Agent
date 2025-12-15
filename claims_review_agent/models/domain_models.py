import re
from datetime import date, datetime
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator, model_validator


# frozen=True makes instances immutable after creation
class DiagnosisCode(BaseModel, frozen=True):
    
    code: str = Field(..., min_length=3, max_length=10)
    description: Optional[str] = None
    code_system: str = Field(default="ICD-10-CM")
    is_primary: bool = Field(default=False)
    
    @field_validator("code")
    @classmethod
    def validate_icd10_format(cls, v: str) -> str:
        # ICD-10 codes: letter followed by digits, optional decimal
        v = v.upper().strip()
        pattern = r"^[A-Z][0-9]{2}\.?[0-9A-Z]{0,4}$"
        if not re.match(pattern, v):
            raise ValueError(f"Invalid ICD-10 code format: {v}")
        return v


class ProcedureCode(BaseModel, frozen=True):
    
    code: str = Field(..., min_length=5, max_length=5)
    description: Optional[str] = None
    code_system: str = Field(default="CPT")
    modifiers: list[str] = Field(default_factory=list)
    
    @field_validator("code")
    @classmethod
    def validate_cpt_format(cls, v: str) -> str:
        # CPT codes are exactly 5 digits
        v = v.strip()
        if not re.match(r"^[0-9]{5}$", v):
            raise ValueError(f"Invalid CPT code format: {v}")
        return v


class HCPCSCode(BaseModel, frozen=True):
    
    code: str = Field(..., min_length=5, max_length=5)
    description: Optional[str] = None
    modifiers: list[str] = Field(default_factory=list)
    
    @field_validator("code")
    @classmethod
    def validate_hcpcs_format(cls, v: str) -> str:
        # HCPCS codes: letter followed by 4 digits
        v = v.upper().strip()
        if not re.match(r"^[A-V][0-9]{4}$", v):
            raise ValueError(f"Invalid HCPCS code format: {v}")
        return v


class PatientInfo(BaseModel, frozen=True):
    
    member_id: str = Field(..., min_length=4, max_length=30)
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    plan_id: Optional[str] = None
    group_number: Optional[str] = None
    
    @property
    def age_years(self) -> Optional[int]:
        if not self.date_of_birth:
            return None
        today = date.today()
        age = today.year - self.date_of_birth.year
        # adjust if birthday hasn't occurred this year
        if (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day):
            age -= 1
        return age


class ProviderInfo(BaseModel, frozen=True):
    
    npi: str = Field(..., min_length=10, max_length=10)
    name: Optional[str] = None
    specialty: Optional[str] = None
    tax_id: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    fax: Optional[str] = None
    
    @field_validator("npi")
    @classmethod
    def validate_npi_format(cls, v: str) -> str:
        v = v.strip()
        if not re.match(r"^[0-9]{10}$", v):
            raise ValueError(f"Invalid NPI format: {v}")
        return v


class ServiceInfo(BaseModel, frozen=True):
    
    service_type: str
    place_of_service: Optional[str] = None
    service_date_from: Optional[date] = None
    service_date_to: Optional[date] = None
    quantity: int = Field(default=1, ge=1)
    unit_type: Optional[str] = None  # days, units, visits
    estimated_cost: Optional[float] = None


class ClinicalInfo(BaseModel, frozen=True):
    
    chief_complaint: Optional[str] = None
    history_of_present_illness: Optional[str] = None
    past_medical_history: Optional[str] = None
    current_medications: list[str] = Field(default_factory=list)
    allergies: list[str] = Field(default_factory=list)
    vital_signs: Optional[dict] = None
    lab_results: Optional[dict] = None
    imaging_results: Optional[str] = None
    clinical_notes: Optional[str] = None
    treatment_history: Optional[str] = None
    failed_treatments: list[str] = Field(default_factory=list)


class PolicyCriteria(BaseModel, frozen=True):
    
    criteria_id: str
    description: str
    is_met: bool
    evidence: Optional[str] = None
    source_reference: Optional[str] = None


class PolicyEvaluation(BaseModel, frozen=True):
    
    policy_id: str
    policy_name: str
    policy_version: Optional[str] = None
    is_covered: bool
    coverage_details: Optional[str] = None
    criteria_evaluated: list[PolicyCriteria] = Field(default_factory=list)
    exclusions_checked: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    requires_prior_auth: bool = Field(default=True)
    
    @property
    def criteria_met_count(self) -> int:
        return sum(1 for c in self.criteria_evaluated if c.is_met)
    
    @property
    def criteria_total_count(self) -> int:
        return len(self.criteria_evaluated)


class MedicalNecessityEvaluation(BaseModel, frozen=True):
    
    is_medically_necessary: bool
    confidence_score: float = Field(ge=0.0, le=1.0)
    clinical_rationale: str
    supporting_evidence: list[str] = Field(default_factory=list)
    guideline_references: list[str] = Field(default_factory=list)
    alternative_treatments_considered: list[str] = Field(default_factory=list)
    contraindications_checked: list[str] = Field(default_factory=list)


class AuthorizationDecisionDetails(BaseModel, frozen=True):
    
    decision: str  # APPROVED, DENIED, PENDING_INFO, PENDING_REVIEW
    decision_reason: str
    decision_code: Optional[str] = None
    effective_date: Optional[date] = None
    expiration_date: Optional[date] = None
    authorized_quantity: Optional[int] = None
    authorized_unit: Optional[str] = None
    conditions: list[str] = Field(default_factory=list)
    denial_reasons: list[str] = Field(default_factory=list)
    appeal_instructions: Optional[str] = None
    additional_info_needed: list[str] = Field(default_factory=list)


class AgentTrace(BaseModel):
    
    agent_name: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    status: str = "pending"  # pending, completed, failed, skipped
    input_summary: Optional[dict] = None
    output_summary: Optional[dict] = None
    error_message: Optional[str] = None
    duration_ms: Optional[float] = None
    llm_calls: int = Field(default=0)
    tokens_used: int = Field(default=0)
    
    def complete(self, output_summary: Optional[dict] = None) -> None:
        self.completed_at = datetime.utcnow()
        self.status = "completed"
        self.output_summary = output_summary
        if self.started_at and self.completed_at:
            delta = self.completed_at - self.started_at
            self.duration_ms = delta.total_seconds() * 1000
    
    def fail(self, error_message: str) -> None:
        self.completed_at = datetime.utcnow()
        self.status = "failed"
        self.error_message = error_message
        if self.started_at and self.completed_at:
            delta = self.completed_at - self.started_at
            self.duration_ms = delta.total_seconds() * 1000


class ExtractedClaimData(BaseModel):
    
    patient: Optional[PatientInfo] = None
    requesting_provider: Optional[ProviderInfo] = None
    servicing_provider: Optional[ProviderInfo] = None
    diagnoses: list[DiagnosisCode] = Field(default_factory=list)
    procedures: list[ProcedureCode] = Field(default_factory=list)
    hcpcs_codes: list[HCPCSCode] = Field(default_factory=list)
    service_info: Optional[ServiceInfo] = None
    clinical_info: Optional[ClinicalInfo] = None
    urgency_level: str = Field(default="routine")  # routine, urgent, emergent
    raw_text_length: int = Field(default=0)
    extraction_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    
    @property
    def primary_diagnosis(self) -> Optional[DiagnosisCode]:
        for dx in self.diagnoses:
            if dx.is_primary:
                return dx
        return self.diagnoses[0] if self.diagnoses else None
    
    @property
    def primary_procedure(self) -> Optional[ProcedureCode]:
        return self.procedures[0] if self.procedures else None


class PolicyMatchResult(BaseModel):
    
    policy_id: str
    policy_name: str
    service_category: str
    coverage_percentage: float = Field(ge=0.0, le=100.0)
    matched_codes: dict[str, list[str]] = Field(default_factory=dict)
    required_criteria: list[str] = Field(default_factory=list)
    exclusions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    pre_auth_required: bool = Field(default=True)
    pre_auth_timeline_days: int = Field(default=5, ge=1)


class AuthorizationRecommendation(BaseModel, frozen=True):
    
    decision: str  # APPROVED, DENIED, PENDING_INFO
    confidence_score: float = Field(ge=0.0, le=1.0)
    reasoning: str
    conditions: list[str] = Field(default_factory=list)
    appeal_instructions: str = ""
    required_documentation: list[str] = Field(default_factory=list)