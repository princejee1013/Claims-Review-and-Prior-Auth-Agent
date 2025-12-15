import re
from dataclasses import dataclass
from typing import Optional

from config.settings import get_settings
from config.logging_config import DebugLogger
from core.constants import SystemLimits


@dataclass
class ValidationResult:
    is_valid: bool
    sanitized_input: Optional[str] = None
    error_message: Optional[str] = None
    error_code: Optional[str] = None
    details: Optional[dict] = None


class InputValidator:
    
    def __init__(self):
        self._settings = get_settings()
        self._logger = DebugLogger(component="input_validator")
        self._max_length = self._settings.security.max_input_length
        
        # lowered minimum to allow short but valid queries
        self._min_content_length = 10
        
        # forbidden patterns
        self._forbidden_patterns = [
            r'\x00',
            r'[\x01-\x08\x0b\x0c\x0e-\x1f]',
            r'<script[^>]*>',
            r'javascript:',
            r'data:text/html',
            r'<!--.*?-->',
        ]
        
        self._compiled_forbidden = [
            re.compile(pattern, re.IGNORECASE | re.DOTALL) 
            for pattern in self._forbidden_patterns
        ]
    
    def validate(self, input_text: str) -> ValidationResult:
        
        self._logger.debug(
            "starting input validation",
            input_length=len(input_text) if input_text else 0
        )
        
        if input_text is None:
            return ValidationResult(
                is_valid=False,
                error_message="Input cannot be empty",
                error_code="EMPTY_INPUT",
            )
        
        if not isinstance(input_text, str):
            return ValidationResult(
                is_valid=False,
                error_message="Input must be a string",
                error_code="INVALID_TYPE",
            )
        
        stripped = input_text.strip()
        if not stripped:
            return ValidationResult(
                is_valid=False,
                error_message="Input cannot be empty or whitespace only",
                error_code="EMPTY_INPUT",
            )
        
        if len(stripped) > self._max_length:
            self._logger.warning(
                "input exceeds maximum length",
                actual_length=len(stripped),
                max_length=self._max_length,
            )
            return ValidationResult(
                is_valid=False,
                error_message=f"Input exceeds maximum length of {self._max_length}",
                error_code="LENGTH_EXCEEDED",
                details={"actual_length": len(stripped), "max_length": self._max_length},
            )
        
        if len(stripped) < self._min_content_length:
            return ValidationResult(
                is_valid=False,
                error_message="Input is too short",
                error_code="INPUT_TOO_SHORT",
                details={"actual_length": len(stripped), "min_length": self._min_content_length},
            )
        
        forbidden = self._check_forbidden_patterns(stripped)
        if forbidden is not None:
            return forbidden
        
        sanitized = self._sanitize(stripped)
        
        if self._appears_binary(sanitized):
            return ValidationResult(
                is_valid=False,
                error_message="Input appears to contain binary content",
                error_code="BINARY_CONTENT",
            )
        
        self._logger.debug(
            "input validation passed",
            original_length=len(input_text),
            sanitized_length=len(sanitized),
        )
        
        return ValidationResult(
            is_valid=True,
            sanitized_input=sanitized,
        )
    
    def _check_forbidden_patterns(self, text: str) -> Optional[ValidationResult]:
        
        for i, pattern in enumerate(self._compiled_forbidden):
            if pattern.search(text):
                self._logger.warning("forbidden pattern detected", pattern_index=i)
                return ValidationResult(
                    is_valid=False,
                    error_message="Input contains forbidden content",
                    error_code="FORBIDDEN_CONTENT",
                )
        return None
    
    def _sanitize(self, text: str) -> str:
        
        sanitized = text
        
        # remove zero-width characters
        zero_width = ['\u200b', '\u200c', '\u200d', '\ufeff', '\u00ad']
        for char in zero_width:
            sanitized = sanitized.replace(char, '')
        
        # normalize whitespace (compress multiple spaces/newlines)
        sanitized = re.sub(r'\s+', ' ', sanitized)
        sanitized = sanitized.strip()
        
        return sanitized
    
    def _appears_binary(self, text: str) -> bool:
        """
        Check if text appears to contain binary content
        """
        if not text:
            return False
        
        # count non-text characters
        non_text_chars = 0
        for char in text:
            code = ord(char)
            # allow common whitespace and printable ASCII
            if code < 9 or (code > 13 and code < 32) or code > 126:
                # allow some unicode ranges for medical terms
                if not (0x00C0 <= code <= 0x017F):  # Latin Extended-A and B
                    non_text_chars += 1
        
        # if more than 5% are non-text, consider it binary
        ratio = non_text_chars / len(text) if text else 0
        return ratio > 0.05