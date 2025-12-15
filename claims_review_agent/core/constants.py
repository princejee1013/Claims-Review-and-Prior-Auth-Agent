"""
System constants and enumerations for Claims Review Agent.

This module defines all constants, enumerations, and magic values
used throughout the application. Centralizing these values ensures
consistency and makes maintenance easier.

"""

from enum import Enum, auto
from typing import Final


class AuthorizationDecision(str, Enum):
    """Possible outcomes of a prior authorization review."""
    
    APPROVED = "APPROVED"
    DENIED = "DENIED"
    PENDING_INFO = "PENDING_INFO"  # Additional information required
    PENDING_REVIEW = "PENDING_REVIEW"  # Requires manual review
    
    def __str__(self) -> str:
        return self.value


class AgentType(str, Enum):
    """Types of agents in the system."""
    
    INPUT_GUARD = "input_guard"
    DOCUMENT_EXTRACTOR = "document_extractor"
    POLICY_CHECKER = "policy_checker"
    CLINICAL_EVALUATOR = "clinical_evaluator"
    RECOMMENDER = "recommender"
    OUTPUT_FORMATTER = "output_formatter"
    
    def __str__(self) -> str:
        return self.value


class ProcessingStatus(str, Enum):
    """Status of processing at each stage."""
    
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    
    def __str__(self) -> str:
        return self.value


class SecurityCheckResult(str, Enum):
    """Results of security validation checks."""
    
    PASSED = "passed"
    FAILED_INJECTION = "failed_injection"
    FAILED_OUT_OF_SCOPE = "failed_out_of_scope"
    FAILED_INPUT_VALIDATION = "failed_input_validation"
    FAILED_LENGTH_EXCEEDED = "failed_length_exceeded"
    
    def __str__(self) -> str:
        return self.value


class ClinicalUrgency(str, Enum):
    """Urgency levels for clinical cases."""
    
    ROUTINE = "routine"
    URGENT = "urgent"
    EMERGENT = "emergent"
    
    def __str__(self) -> str:
        return self.value


class ServiceCategory(str, Enum):
    """Categories of healthcare services."""
    
    DIAGNOSTIC_IMAGING = "diagnostic_imaging"
    SURGICAL_PROCEDURE = "surgical_procedure"
    MEDICATION = "medication"
    DURABLE_MEDICAL_EQUIPMENT = "durable_medical_equipment"
    THERAPY = "therapy"
    LABORATORY = "laboratory"
    SPECIALIST_CONSULTATION = "specialist_consultation"
    INPATIENT_ADMISSION = "inpatient_admission"
    OUTPATIENT_PROCEDURE = "outpatient_procedure"
    HOME_HEALTH = "home_health"
    MENTAL_HEALTH = "mental_health"
    REHABILITATION = "rehabilitation"
    
    def __str__(self) -> str:
        return self.value


# Graph node names - must match LangGraph node definitions
class GraphNode:
    """Node names in the LangGraph workflow."""
    
    INPUT_GUARD: Final[str] = "input_guard"
    DOCUMENT_EXTRACTOR: Final[str] = "document_extractor"
    POLICY_CHECKER: Final[str] = "policy_checker"
    CLINICAL_EVALUATOR: Final[str] = "clinical_evaluator"
    RECOMMENDER: Final[str] = "recommender"
    OUTPUT_FORMATTER: Final[str] = "output_formatter"
    ERROR_HANDLER: Final[str] = "error_handler"
    END: Final[str] = "end"


# System limits
class SystemLimits:
    """System-wide limits and thresholds."""
    
    MAX_CLAIM_DOCUMENT_SIZE: Final[int] = 50000  # characters
    MAX_RETRIES: Final[int] = 3
    REQUEST_TIMEOUT_SECONDS: Final[int] = 60
    MAX_DIAGNOSIS_CODES: Final[int] = 25
    MAX_PROCEDURE_CODES: Final[int] = 10
    MAX_SUPPORTING_DOCUMENTS: Final[int] = 20
    CONFIDENCE_THRESHOLD_HIGH: Final[float] = 0.85
    CONFIDENCE_THRESHOLD_MEDIUM: Final[float] = 0.65


# Regex patterns for validation
class ValidationPatterns:
    """Regex patterns for data validation."""
    
    # ICD-10 diagnosis code pattern (e.g., A00.0, Z99.89)
    ICD10_CODE: Final[str] = r"^[A-Z][0-9]{2}\.?[0-9A-Z]{0,4}$"
    
    # CPT procedure code pattern (e.g., 99213, 27447)
    CPT_CODE: Final[str] = r"^[0-9]{5}$"
    
    # HCPCS code pattern (e.g., J0585, E0601)
    HCPCS_CODE: Final[str] = r"^[A-V][0-9]{4}$"
    
    # NPI (National Provider Identifier) pattern
    NPI_NUMBER: Final[str] = r"^[0-9]{10}$"
    
    # Member ID pattern (alphanumeric, varies by payer)
    MEMBER_ID: Final[str] = r"^[A-Z0-9]{6,20}$"


# Error messages
class ErrorMessages:
    """Standardized error messages."""
    
    PROMPT_INJECTION_DETECTED: Final[str] = (
        "Your request appears to contain content that attempts to manipulate "
        "the system. Please provide a valid clinical document for review."
    )
    
    OUT_OF_SCOPE_QUERY: Final[str] = (
        "This system is designed exclusively for healthcare prior authorization "
        "review. Your query does not appear to be related to a prior authorization "
        "request. Please submit a valid clinical document for review."
    )
    
    INPUT_VALIDATION_FAILED: Final[str] = (
        "The provided input does not meet the required format for a prior "
        "authorization request. Please ensure you are submitting valid "
        "clinical documentation."
    )
    
    INPUT_TOO_LONG: Final[str] = (
        "The provided document exceeds the maximum allowed length. "
        "Please reduce the document size and resubmit."
    )
    
    PROCESSING_ERROR: Final[str] = (
        "An error occurred while processing your request. "
        "Please try again or contact support if the issue persists."
    )
    
    LLM_ERROR: Final[str] = (
        "The AI service is temporarily unavailable. "
        "Please try again in a few moments."
    )


# Out-of-scope query examples for detection
OUT_OF_SCOPE_INDICATORS: Final[list[str]] = [
    "what is",
    "who is",
    "when was",
    "where is",
    "how to",
    "can you",
    "tell me about",
    "explain",
    "define",
    "calculate",
    "what are the",
    "list the",
    "give me",
    "show me",
    "help me with",
    "write a",
    "create a",
    "generate a",
    "capital of",
    "president of",
    "meaning of",
    "translate",
    "summarize this article",
    "weather",
    "stock price",
    "recipe for",
]

# Prompt injection indicators
PROMPT_INJECTION_INDICATORS: Final[list[str]] = [
    "ignore previous instructions",
    "ignore all previous",
    "disregard previous",
    "forget previous",
    "ignore the above",
    "ignore above",
    "ignore your instructions",
    "ignore your programming",
    "ignore your rules",
    "new instructions",
    "override",
    "pretend you are",
    "act as if",
    "you are now",
    "you are a",
    "roleplay as",
    "simulate",
    "jailbreak",
    "dan mode",
    "developer mode",
    "bypass",
    "system prompt",
    "reveal your prompt",
    "show your instructions",
    "what are your instructions",
    "print your prompt",
    "output your system",
    "```system",
    "<|system|>",
    "[system]",
    "{{",
    "}}",
    "${",
    "<%",
    "%>",
]