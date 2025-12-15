from datetime import datetime
from typing import TypedDict, Optional, Any, Annotated
from operator import add

from langgraph.graph.message import add_messages


class SecurityCheckState(TypedDict, total=False):
    passed: bool
    check_type: str
    failure_reason: Optional[str]
    detected_patterns: list[str]


class ExtractionState(TypedDict, total=False):
    patient_member_id: Optional[str]
    patient_name: Optional[str]
    patient_dob: Optional[str]
    provider_npi: Optional[str]
    provider_name: Optional[str]
    diagnoses: list[dict]
    procedures: list[dict]
    clinical_summary: Optional[str]
    urgency: str
    confidence: float
    raw_extraction: Optional[dict]


class PolicyState(TypedDict, total=False):
    policy_id: str
    policy_name: str
    is_covered: bool
    requires_prior_auth: bool
    criteria_results: list[dict]
    exclusions: list[str]
    limitations: list[str]
    coverage_notes: Optional[str]


class ClinicalState(TypedDict, total=False):
    is_medically_necessary: bool
    confidence: float
    rationale: str
    evidence: list[str]
    guidelines_used: list[str]
    alternatives_considered: list[str]
    risk_factors: list[str]


class DecisionState(TypedDict, total=False):
    decision: str
    decision_code: str
    primary_reason: str
    supporting_reasons: list[str]
    conditions: list[str]
    additional_info_needed: list[str]
    effective_date: Optional[str]
    expiration_date: Optional[str]


class AgentTraceEntry(TypedDict):
    agent_name: str
    started_at: str
    completed_at: Optional[str]
    status: str
    duration_ms: Optional[float]
    tokens_used: int
    error: Optional[str]
    input_keys: list[str]
    output_keys: list[str]


class ClaimState(TypedDict, total=False):
    
    # request identifiers
    request_id: str
    claim_id: str
    transaction_id: str
    
    # timestamps
    received_at: str
    
    # raw input
    raw_clinical_document: Optional[str]
    raw_structured_input: Optional[dict]
    
    # processing control
    current_agent: str
    processing_status: str  # pending, in_progress, completed, failed, rejected
    should_terminate: bool
    termination_reason: Optional[str]
    
    # security gate results
    security: SecurityCheckState
    
    # extraction results
    extraction: ExtractionState
    
    # policy evaluation results
    policy: PolicyState
    policy_matches: list[dict]  # List of matching policy dicts from policy_checker
    policies_checked_count: int  # Number of policies checked
    
    # clinical evaluation results
    clinical: ClinicalState
    clinical_evaluation: dict  # Medical necessity evaluation from clinical_evaluator
    
    # final decision and recommendation
    decision: DecisionState
    recommendation: dict  # Final recommendation from recommender agent
    
    # traceability - uses Annotated with add for append behavior
    trace: Annotated[list[AgentTraceEntry], add]
    
    # error handling
    error_code: Optional[str]
    error_message: Optional[str]
    error_agent: Optional[str]
    
    # llm interaction tracking
    total_tokens_used: int
    total_llm_calls: int
    
    # messages for potential conversational flow
    messages: Annotated[list, add_messages]


def create_initial_state(
    request_id: str,
    claim_id: str,
    transaction_id: str,
    clinical_document: Optional[str] = None,
    structured_input: Optional[dict] = None,
) -> ClaimState:
    
    return ClaimState(
        request_id=request_id,
        claim_id=claim_id,
        transaction_id=transaction_id,
        received_at=datetime.utcnow().isoformat(),
        raw_clinical_document=clinical_document,
        raw_structured_input=structured_input,
        current_agent="input_guard",
        processing_status="pending",
        should_terminate=False,
        termination_reason=None,
        security={},
        extraction={},
        policy={},
        policy_matches=[],  # Initialize empty list for policy matches
        policies_checked_count=0,  # Initialize policy count
        clinical={},
        clinical_evaluation={},  # Initialize empty dict for clinical evaluation
        decision={},
        recommendation={},  # Initialize empty dict for recommendation
        trace=[],
        error_code=None,
        error_message=None,
        error_agent=None,
        total_tokens_used=0,
        total_llm_calls=0,
        messages=[],
    )


def create_trace_entry(
    agent_name: str,
    input_keys: Optional[list[str]] = None,
) -> AgentTraceEntry:
    
    return AgentTraceEntry(
        agent_name=agent_name,
        started_at=datetime.utcnow().isoformat(),
        completed_at=None,
        status="in_progress",
        duration_ms=None,
        tokens_used=0,
        error=None,
        input_keys=input_keys or [],
        output_keys=[],
    )


def complete_trace_entry(
    entry: AgentTraceEntry,
    output_keys: Optional[list[str]] = None,
    tokens_used: int = 0,
) -> AgentTraceEntry:
    
    started = datetime.fromisoformat(entry["started_at"])
    completed = datetime.utcnow()
    duration = (completed - started).total_seconds() * 1000
    
    return AgentTraceEntry(
        agent_name=entry["agent_name"],
        started_at=entry["started_at"],
        completed_at=completed.isoformat(),
        status="completed",
        duration_ms=round(duration, 2),
        tokens_used=tokens_used,
        error=None,
        input_keys=entry["input_keys"],
        output_keys=output_keys or [],
    )


def fail_trace_entry(
    entry: AgentTraceEntry,
    error_message: str,
) -> AgentTraceEntry:
    
    started = datetime.fromisoformat(entry["started_at"])
    completed = datetime.utcnow()
    duration = (completed - started).total_seconds() * 1000
    
    return AgentTraceEntry(
        agent_name=entry["agent_name"],
        started_at=entry["started_at"],
        completed_at=completed.isoformat(),
        status="failed",
        duration_ms=round(duration, 2),
        tokens_used=entry["tokens_used"],
        error=error_message,
        input_keys=entry["input_keys"],
        output_keys=[],
    )


class StateTransitionValidator:
    
    VALID_TRANSITIONS = {
        "input_guard": ["document_extractor", "error_handler", "end"],
        "document_extractor": ["policy_checker", "error_handler"],
        "policy_checker": ["clinical_evaluator", "recommender", "error_handler"],
        "clinical_evaluator": ["recommender", "error_handler"],
        "recommender": ["output_formatter", "error_handler"],
        "output_formatter": ["end"],
        "error_handler": ["end"],
    }
    
    @classmethod
    def is_valid_transition(cls, from_node: str, to_node: str) -> bool:
        if from_node not in cls.VALID_TRANSITIONS:
            return False
        return to_node in cls.VALID_TRANSITIONS[from_node]
    
    @classmethod
    def get_valid_next_nodes(cls, current_node: str) -> list[str]:
        return cls.VALID_TRANSITIONS.get(current_node, [])