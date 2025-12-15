"""
Custom exception hierarchy for Claims Review Agent.

This module defines a structured exception hierarchy for handling
various error conditions throughout the application. Each exception
type corresponds to a specific category of error and carries
appropriate context for logging and error responses.

Author: Claims Review Agent Team
Version: 1.0.0
"""

from typing import Any


class ClaimsReviewBaseException(Exception):
    """
    Base exception for all Claims Review Agent exceptions.
    
    All custom exceptions inherit from this class, allowing for
    catch-all exception handling when needed while still maintaining
    specific exception types for targeted handling.
    """
    
    def __init__(
        self,
        message: str,
        error_code: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code or "CLAIMS_REVIEW_ERROR"
        self.details = details or {}
    
    def to_dict(self) -> dict[str, Any]:
        """Convert exception to dictionary for JSON serialization."""
        return {
            "error_code": self.error_code,
            "message": self.message,
            "details": self.details,
        }


# =============================================================================
# Security Exceptions
# =============================================================================

class SecurityException(ClaimsReviewBaseException):
    """Base exception for security-related errors."""
    
    def __init__(
        self,
        message: str,
        error_code: str = "SECURITY_ERROR",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, error_code, details)


class PromptInjectionException(SecurityException):
    """Raised when a prompt injection attack is detected."""
    
    def __init__(
        self,
        message: str = "Prompt injection attempt detected",
        detected_pattern: str | None = None,
        input_snippet: str | None = None,
    ) -> None:
        details = {}
        if detected_pattern:
            details["detected_pattern"] = detected_pattern
        if input_snippet:
            # Only include first 100 chars for security
            details["input_snippet"] = input_snippet[:100] + "..." if len(input_snippet) > 100 else input_snippet
        
        super().__init__(
            message=message,
            error_code="PROMPT_INJECTION_DETECTED",
            details=details,
        )


class OutOfScopeQueryException(SecurityException):
    """Raised when a query is outside the system's intended scope."""
    
    def __init__(
        self,
        message: str = "Query is outside system scope",
        query_type: str | None = None,
        detected_indicators: list[str] | None = None,
    ) -> None:
        details = {}
        if query_type:
            details["query_type"] = query_type
        if detected_indicators:
            details["detected_indicators"] = detected_indicators
        
        super().__init__(
            message=message,
            error_code="OUT_OF_SCOPE_QUERY",
            details=details,
        )


class InputValidationException(SecurityException):
    """Raised when input fails validation checks."""
    
    def __init__(
        self,
        message: str = "Input validation failed",
        validation_errors: list[str] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            error_code="INPUT_VALIDATION_FAILED",
            details={"validation_errors": validation_errors or []},
        )


class InputLengthExceededException(SecurityException):
    """Raised when input exceeds maximum allowed length."""
    
    def __init__(
        self,
        message: str = "Input length exceeded maximum allowed",
        actual_length: int | None = None,
        max_length: int | None = None,
    ) -> None:
        super().__init__(
            message=message,
            error_code="INPUT_LENGTH_EXCEEDED",
            details={
                "actual_length": actual_length,
                "max_length": max_length,
            },
        )


# =============================================================================
# Agent Exceptions
# =============================================================================

class AgentException(ClaimsReviewBaseException):
    """Base exception for agent-related errors."""
    
    def __init__(
        self,
        message: str,
        agent_name: str,
        error_code: str = "AGENT_ERROR",
        details: dict[str, Any] | None = None,
    ) -> None:
        full_details = {"agent_name": agent_name}
        if details:
            full_details.update(details)
        super().__init__(message, error_code, full_details)
        self.agent_name = agent_name


class DocumentExtractionException(AgentException):
    """Raised when document extraction fails."""
    
    def __init__(
        self,
        message: str = "Failed to extract information from document",
        agent_name: str = "document_extractor",
        missing_fields: list[str] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            agent_name=agent_name,
            error_code="DOCUMENT_EXTRACTION_FAILED",
            details={"missing_fields": missing_fields or []},
        )


class PolicyCheckException(AgentException):
    """Raised when policy check encounters an error."""
    
    def __init__(
        self,
        message: str = "Policy check failed",
        agent_name: str = "policy_checker",
        policy_id: str | None = None,
    ) -> None:
        super().__init__(
            message=message,
            agent_name=agent_name,
            error_code="POLICY_CHECK_FAILED",
            details={"policy_id": policy_id},
        )


class ClinicalEvaluationException(AgentException):
    """Raised when clinical evaluation encounters an error."""
    
    def __init__(
        self,
        message: str = "Clinical evaluation failed",
        agent_name: str = "clinical_evaluator",
        evaluation_stage: str | None = None,
    ) -> None:
        super().__init__(
            message=message,
            agent_name=agent_name,
            error_code="CLINICAL_EVALUATION_FAILED",
            details={"evaluation_stage": evaluation_stage},
        )


class RecommendationException(AgentException):
    """Raised when recommendation generation fails."""
    
    def __init__(
        self,
        message: str = "Failed to generate recommendation",
        agent_name: str = "recommender",
        reason: str | None = None,
    ) -> None:
        super().__init__(
            message=message,
            agent_name=agent_name,
            error_code="RECOMMENDATION_FAILED",
            details={"reason": reason},
        )


# =============================================================================
# LLM Exceptions
# =============================================================================

class LLMException(ClaimsReviewBaseException):
    """Base exception for LLM-related errors."""
    
    def __init__(
        self,
        message: str,
        error_code: str = "LLM_ERROR",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, error_code, details)


class LLMConnectionException(LLMException):
    """Raised when LLM service connection fails."""
    
    def __init__(
        self,
        message: str = "Failed to connect to LLM service",
        endpoint: str | None = None,
    ) -> None:
        super().__init__(
            message=message,
            error_code="LLM_CONNECTION_FAILED",
            details={"endpoint": endpoint},
        )


class LLMResponseException(LLMException):
    """Raised when LLM response is invalid or unexpected."""
    
    def __init__(
        self,
        message: str = "Invalid response from LLM service",
        response_snippet: str | None = None,
    ) -> None:
        super().__init__(
            message=message,
            error_code="LLM_RESPONSE_INVALID",
            details={"response_snippet": response_snippet[:200] if response_snippet else None},
        )


class LLMRateLimitException(LLMException):
    """Raised when LLM rate limit is exceeded."""
    
    def __init__(
        self,
        message: str = "LLM rate limit exceeded",
        retry_after_seconds: int | None = None,
    ) -> None:
        super().__init__(
            message=message,
            error_code="LLM_RATE_LIMIT_EXCEEDED",
            details={"retry_after_seconds": retry_after_seconds},
        )


class LLMTimeoutException(LLMException):
    """Raised when LLM request times out."""
    
    def __init__(
        self,
        message: str = "LLM request timed out",
        timeout_seconds: int | None = None,
    ) -> None:
        super().__init__(
            message=message,
            error_code="LLM_TIMEOUT",
            details={"timeout_seconds": timeout_seconds},
        )


# =============================================================================
# Workflow Exceptions
# =============================================================================

class WorkflowException(ClaimsReviewBaseException):
    """Base exception for workflow-related errors."""
    
    def __init__(
        self,
        message: str,
        error_code: str = "WORKFLOW_ERROR",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, error_code, details)


class WorkflowStateException(WorkflowException):
    """Raised when workflow state is invalid or corrupted."""
    
    def __init__(
        self,
        message: str = "Invalid workflow state",
        current_state: str | None = None,
        expected_state: str | None = None,
    ) -> None:
        super().__init__(
            message=message,
            error_code="WORKFLOW_STATE_INVALID",
            details={
                "current_state": current_state,
                "expected_state": expected_state,
            },
        )


class WorkflowTransitionException(WorkflowException):
    """Raised when workflow transition is not allowed."""
    
    def __init__(
        self,
        message: str = "Invalid workflow transition",
        from_node: str | None = None,
        to_node: str | None = None,
    ) -> None:
        super().__init__(
            message=message,
            error_code="WORKFLOW_TRANSITION_INVALID",
            details={
                "from_node": from_node,
                "to_node": to_node,
            },
        )