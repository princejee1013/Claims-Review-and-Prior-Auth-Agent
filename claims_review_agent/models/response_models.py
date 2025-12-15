from datetime import datetime
from typing import Optional, Any

from pydantic import BaseModel, Field, computed_field


class SecurityCheckResponse(BaseModel):
    
    passed: bool
    check_type: str
    message: Optional[str] = None
    blocked_reason: Optional[str] = None


class ExtractionSummary(BaseModel):
    
    patient_identified: bool = False
    provider_identified: bool = False
    diagnosis_count: int = 0
    procedure_count: int = 0
    clinical_notes_found: bool = False
    confidence_score: float = 0.0


class PolicyCheckSummary(BaseModel):
    
    policy_id: str
    policy_name: str
    is_covered: bool
    requires_prior_auth: bool
    criteria_met: int = 0
    criteria_total: int = 0
    exclusions_found: list[str] = Field(default_factory=list)
    
    @computed_field
    @property
    def criteria_met_percentage(self) -> float:
        if self.criteria_total == 0:
            return 0.0
        return round((self.criteria_met / self.criteria_total) * 100, 1)


class ClinicalEvaluationSummary(BaseModel):
    
    is_medically_necessary: bool
    confidence_score: float
    rationale_summary: str
    guidelines_referenced: list[str] = Field(default_factory=list)
    alternatives_considered: int = 0


class DecisionSummary(BaseModel):
    
    decision: str
    decision_code: Optional[str] = None
    primary_reason: str
    supporting_reasons: list[str] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    additional_info_needed: list[str] = Field(default_factory=list)


class AgentTraceSummary(BaseModel):
    
    agent_name: str
    status: str
    duration_ms: Optional[float] = None
    tokens_used: int = 0
    error: Optional[str] = None


class ProcessingMetrics(BaseModel):
    
    total_duration_ms: float
    llm_calls_total: int
    tokens_used_total: int
    agents_executed: int
    agents_succeeded: int
    agents_failed: int


class DecisionResults(BaseModel):
    """Detailed decision results from the workflow."""
    
    request_id: str
    claim_id: str
    status: str
    decision: str
    confidence_score: float
    reasoning: str
    conditions: list[str] = Field(default_factory=list)
    required_documentation: list[str] = Field(default_factory=list)
    received_at: datetime
    completed_at: datetime
    processing_metrics: Optional[dict[str, Any]] = None


class ProcessingDetails(BaseModel):
    """Detailed processing information."""
    
    decision: str
    confidence_score: float
    reasoning: str
    conditions: list[str] = Field(default_factory=list)
    required_documentation: list[str] = Field(default_factory=list)


class PriorAuthResponse(BaseModel):
    """Complete prior authorization response with all processing details."""
    
    request_id: str
    claim_id: str
    status: str = "completed"
    
    # Decision info (for UI display)
    decision: str  # APPROVED, DENIED, PENDING_INFO
    confidence_score: float = 0.0
    reasoning: str = "Processing completed"
    conditions: list[str] = Field(default_factory=list)
    required_documentation: list[str] = Field(default_factory=list)
    
    # Timestamps
    received_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    # Processing details
    processing_metrics: Optional[dict[str, Any]] = None
    
    # Detailed output structure (for API consumers)
    processing_details: Optional[ProcessingDetails] = None
    detailed_output: Optional[dict[str, Any]] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    
    # Decision results structure (comprehensive)
    decision_results: Optional[DecisionResults] = None
    detailed_output: Optional[dict[str, Any]] = None
    
    # Error handling
    error_code: Optional[str] = None
    error_message: Optional[str] = None


class BatchPriorAuthResponse(BaseModel):
    
    batch_id: str
    status: str
    total_requests: int
    completed_count: int
    failed_count: int
    results: list[PriorAuthResponse] = Field(default_factory=list)
    started_at: datetime
    completed_at: Optional[datetime] = None


class HealthCheckResponse(BaseModel):
    
    status: str  # healthy, degraded, unhealthy
    version: str
    environment: str
    timestamp: datetime
    dependencies: dict[str, str] = Field(default_factory=dict)
    metrics: Optional[dict[str, Any]] = None


class ErrorResponse(BaseModel):
    
    error_code: str
    message: str
    request_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    details: Optional[dict[str, Any]] = None
    trace_id: Optional[str] = None
    
    @classmethod
    def from_exception(
        cls,
        error_code: str,
        message: str,
        request_id: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
    ) -> "ErrorResponse":
        return cls(
            error_code=error_code,
            message=message,
            request_id=request_id,
            details=details,
        )