from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Any

from config.settings import get_settings
from config.logging_config import DebugLogger, TransactionLogger
from core.state import (
    ClaimState,
    SecurityCheckState,
    create_trace_entry,
    complete_trace_entry,
    fail_trace_entry,
)
from core.constants import SecurityCheckResult as SecurityCheckResultEnum, ErrorMessages
from models.response_models import SecurityCheckResponse

from security.input_validator import InputValidator, ValidationResult
from security.prompt_injection import PromptInjectionDetector, InjectionCheckResult, ThreatLevel
from security.scope_validator import ScopeValidator, ScopeCheckResult


@dataclass
class GuardResult:
    passed: bool
    sanitized_input: Optional[str] = None
    failure_reason: Optional[str] = None
    failure_code: Optional[str] = None
    check_details: Optional[dict] = None
    user_message: Optional[str] = None


class InputGuard:
    
    def __init__(self):
        self._settings = get_settings()
        self._logger = DebugLogger(component="input_guard")
        self._transaction_logger = TransactionLogger()
        
        self._input_validator = InputValidator()
        self._injection_detector = PromptInjectionDetector()
        self._scope_validator = ScopeValidator()
    
    def check(self, text: str, transaction_id: str) -> GuardResult:
        
        self._logger.info("starting security checks", transaction_id=transaction_id)
        
        check_start = datetime.utcnow()
        
        # step 1: input validation
        validation_result = self._input_validator.validate(text)
        if not validation_result.is_valid:
            self._log_security_failure(
                transaction_id=transaction_id,
                check_type="input_validation",
                reason=validation_result.error_message,
            )
            return GuardResult(
                passed=False,
                failure_reason=validation_result.error_message,
                failure_code=validation_result.error_code,
                check_details={"validation": validation_result.details},
                user_message=ErrorMessages.INPUT_VALIDATION_FAILED,
            )
        
        sanitized = validation_result.sanitized_input
        
        # step 2: prompt injection detection
        injection_result = self._injection_detector.check_with_context(
            sanitized, 
            expected_context="clinical_document"
        )
        if injection_result.is_injection:
            self._log_security_failure(
                transaction_id=transaction_id,
                check_type="prompt_injection",
                reason=injection_result.explanation,
                threat_level=injection_result.threat_level.value,
            )
            return GuardResult(
                passed=False,
                failure_reason=injection_result.explanation,
                failure_code="PROMPT_INJECTION_DETECTED",
                check_details={
                    "threat_level": injection_result.threat_level.value,
                    "patterns_found": len(injection_result.detected_patterns),
                    "confidence": injection_result.confidence,
                },
                user_message=ErrorMessages.PROMPT_INJECTION_DETECTED,
            )
        
        # step 3: scope validation
        scope_result = self._scope_validator.check(sanitized)
        if not scope_result.is_in_scope:
            self._log_security_failure(
                transaction_id=transaction_id,
                check_type="scope_validation",
                reason=scope_result.explanation,
                detected_type=scope_result.detected_type,
            )
            return GuardResult(
                passed=False,
                failure_reason=scope_result.explanation,
                failure_code="OUT_OF_SCOPE",
                check_details={
                    "detected_type": scope_result.detected_type,
                    "confidence": scope_result.confidence,
                },
                user_message=scope_result.explanation,
            )
        
        # all checks passed
        duration_ms = (datetime.utcnow() - check_start).total_seconds() * 1000
        
        self._logger.info(
            "security checks passed",
            transaction_id=transaction_id,
            duration_ms=round(duration_ms, 2),
            healthcare_terms_found=len(scope_result.healthcare_indicators_found),
        )
        
        return GuardResult(
            passed=True,
            sanitized_input=sanitized,
            check_details={
                "validation_passed": True,
                "injection_check": {
                    "passed": True,
                    "threat_level": injection_result.threat_level.value,
                },
                "scope_check": {
                    "passed": True,
                    "healthcare_terms": len(scope_result.healthcare_indicators_found),
                    "confidence": scope_result.confidence,
                },
                "duration_ms": round(duration_ms, 2),
            },
        )
    
    def _log_security_failure(
        self,
        transaction_id: str,
        check_type: str,
        reason: str,
        **kwargs
    ):
        
        self._logger.warning(
            "security check failed",
            transaction_id=transaction_id,
            check_type=check_type,
            reason=reason,
            **kwargs,
        )
        
        self._transaction_logger.log_transaction_failed(
            transaction_id=transaction_id,
            transaction_type="security_check",
            error_type=check_type,
            error_message=reason,
            details=kwargs,
        )
    
    def process_state(self, state: ClaimState) -> ClaimState:
        
        transaction_id = state.get("transaction_id", "unknown")
        request_id = state.get("request_id", "unknown")
        
        trace_entry = create_trace_entry(
            agent_name="input_guard",
            input_keys=["raw_clinical_document", "raw_structured_input"],
        )
        
        # get input text
        clinical_doc = state.get("raw_clinical_document")
        structured_input = state.get("raw_structured_input")
        
        # determine what to check
        if clinical_doc:
            check_text = clinical_doc
        elif structured_input:
            check_text = str(structured_input)
        else:
            # no input to check
            failed_entry = fail_trace_entry(trace_entry, "No input provided")
            return {
                **state,
                "security": SecurityCheckState(
                    passed=False,
                    check_type="input_validation",
                    failure_reason="No clinical document or structured input provided",
                    detected_patterns=[],
                ),
                "processing_status": "rejected",
                "should_terminate": True,
                "termination_reason": "No input provided",
                "trace": [failed_entry],
            }
        
        # run security checks
        result = self.check(check_text, transaction_id)
        
        if not result.passed:
            failed_entry = fail_trace_entry(trace_entry, result.failure_reason)
            return {
                **state,
                "security": SecurityCheckState(
                    passed=False,
                    check_type=result.failure_code,
                    failure_reason=result.failure_reason,
                    detected_patterns=result.check_details.get("patterns_found", []) if result.check_details else [],
                ),
                "processing_status": "rejected",
                "should_terminate": True,
                "termination_reason": result.user_message,
                "error_code": result.failure_code,
                "error_message": result.user_message,
                "trace": [failed_entry],
            }
        
        # passed all checks
        completed_entry = complete_trace_entry(
            trace_entry,
            output_keys=["security"],
        )
        
        # update state with sanitized input if applicable
        updates = {
            **state,
            "security": SecurityCheckState(
                passed=True,
                check_type="all_passed",
                failure_reason=None,
                detected_patterns=[],
            ),
            "current_agent": "document_extractor",
            "trace": [completed_entry],
        }
        
        if result.sanitized_input and clinical_doc:
            updates["raw_clinical_document"] = result.sanitized_input
        
        return updates
    
    def to_response(self, result: GuardResult) -> SecurityCheckResponse:
        
        return SecurityCheckResponse(
            passed=result.passed,
            check_type=result.failure_code if not result.passed else "all_passed",
            message="Security checks passed" if result.passed else result.user_message,
            blocked_reason=result.failure_reason if not result.passed else None,
        )