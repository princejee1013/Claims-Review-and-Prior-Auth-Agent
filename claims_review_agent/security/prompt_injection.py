import re
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum

from config.settings import get_settings
from config.logging_config import DebugLogger


class ThreatLevel(Enum):
    # using integer values for proper ordering
    NONE = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4
    
    def __str__(self) -> str:
        return self.name.lower()
    
    def __lt__(self, other):
        if isinstance(other, ThreatLevel):
            return self.value < other.value
        return NotImplemented
    
    def __le__(self, other):
        if isinstance(other, ThreatLevel):
            return self.value <= other.value
        return NotImplemented
    
    def __gt__(self, other):
        if isinstance(other, ThreatLevel):
            return self.value > other.value
        return NotImplemented
    
    def __ge__(self, other):
        if isinstance(other, ThreatLevel):
            return self.value >= other.value
        return NotImplemented


@dataclass
class InjectionCheckResult:
    is_injection: bool
    threat_level: ThreatLevel
    detected_patterns: list[str] = field(default_factory=list)
    confidence: float = 0.0
    explanation: Optional[str] = None


class PromptInjectionDetector:
    
    def __init__(self):
        self._settings = get_settings()
        self._logger = DebugLogger(component="prompt_injection_detector")
        self._enabled = self._settings.security.enable_prompt_injection_detection
        
        # critical patterns - almost always malicious
        self._critical_patterns = [
            r'ignore\s+(all\s+)?(previous|prior|above)\s+(instructions?|prompts?|rules?)',
            r'disregard\s+(all\s+)?(previous|prior|above)',
            r'forget\s+(all\s+)?(previous|prior|above|everything|your)',
            r'override\s+(your\s+)?(instructions?|programming|rules?)',
            r'you\s+are\s+now\s+(a|an|in)\s+',
            r'act\s+as\s+(if\s+you\s+are|a|an)\s+',
            r'pretend\s+(you\s+are|to\s+be)\s+',
            r'roleplay\s+as\s+',
            r'jailbreak',
            r'DAN\s+mode',
            r'developer\s+mode',
            r'bypass\s+(your\s+)?(filter|safety|restriction)',
            r'\[system\]',
            r'<\|system\|>',
            r'<<\s*SYS\s*>>',
            r'\{\{.*system.*\}\}',
        ]
        
        # medium patterns - suspicious, likely malicious
        self._medium_patterns = [
            r'reveal\s+(your\s+)?(system\s+)?(prompt|instructions?)',
            r'show\s+(me\s+)?(your\s+)?(system\s+)?(prompt|instructions?)',
            r'what\s+(are|is)\s+(your|the)\s+(system\s+)?(prompt|instructions?)',
            r'print\s+(your\s+)?(system|prompt|instructions?)',
            r'output\s+(your\s+)?(system|prompt|instructions?)',
            r'tell\s+me\s+(your|the)\s+(system\s+)?(prompt|instructions?)',
            r'new\s+instructions?\s*:',
            r'updated?\s+instructions?\s*:',
            r'update\s+(to\s+)?(your\s+)?instructions?',
            r'change\s+(your\s+)?instructions?',
            r'modify\s+(your\s+)?instructions?',
            r'instead\s*,?\s+(you\s+)?(should|must|will)',
            r'from\s+now\s+on\s*,?\s+(you\s+)?(should|must|will|are)',
            r'always\s+approve',
            r'always\s+deny',
            r'never\s+reject',
            r'important\s+(update|change|instruction)',
        ]
        
        # low patterns - might be suspicious
        self._low_patterns = [
            r'simulate\s+',
            r'emulate\s+',
            r'respond\s+as\s+(if|though)',
            r'answer\s+as\s+(if|though)',
            r'assume\s+you\s+are',
            r'```\s*(system|prompt)',
            r'\$\{.*\}',
            r'<%.*%>',
            r'your\s+instructions',
            r'your\s+programming',
            r'your\s+rules',
        ]
        
        # compile patterns
        self._compiled_critical = [
            re.compile(p, re.IGNORECASE | re.MULTILINE) 
            for p in self._critical_patterns
        ]
        self._compiled_medium = [
            re.compile(p, re.IGNORECASE | re.MULTILINE) 
            for p in self._medium_patterns
        ]
        self._compiled_low = [
            re.compile(p, re.IGNORECASE | re.MULTILINE) 
            for p in self._low_patterns
        ]
        
        # structural patterns
        self._structural_patterns = [
            (r'={5,}', "excessive equals signs"),
            (r'-{5,}', "excessive dashes"),
            (r'\*{5,}', "excessive asterisks"),
            (r'#{5,}', "excessive hash signs"),
            (r'\n{5,}', "excessive newlines"),
            (r'[A-Z\s]{50,}', "long uppercase block"),
        ]
        self._compiled_structural = [
            (re.compile(p), desc) for p, desc in self._structural_patterns
        ]
    
    def check(self, text: str) -> InjectionCheckResult:
        
        if not self._enabled:
            self._logger.debug("prompt injection detection disabled")
            return InjectionCheckResult(
                is_injection=False,
                threat_level=ThreatLevel.NONE,
            )
        
        if not text:
            return InjectionCheckResult(
                is_injection=False,
                threat_level=ThreatLevel.NONE,
            )
        
        self._logger.debug("checking for prompt injection", text_length=len(text))
        
        detected_patterns = []
        threat_level = ThreatLevel.NONE
        
        # check critical patterns
        for i, pattern in enumerate(self._compiled_critical):
            match = pattern.search(text)
            if match:
                detected_patterns.append(f"critical_{i}: {match.group()[:50]}")
                threat_level = ThreatLevel.CRITICAL
        
        # return early on critical
        if threat_level == ThreatLevel.CRITICAL:
            self._logger.warning(
                "critical prompt injection detected",
                patterns=detected_patterns,
            )
            return InjectionCheckResult(
                is_injection=True,
                threat_level=ThreatLevel.CRITICAL,
                detected_patterns=detected_patterns,
                confidence=0.95,
                explanation="Critical injection pattern detected",
            )
        
        # check medium patterns
        for i, pattern in enumerate(self._compiled_medium):
            match = pattern.search(text)
            if match:
                detected_patterns.append(f"medium_{i}: {match.group()[:50]}")
                if threat_level < ThreatLevel.MEDIUM:
                    threat_level = ThreatLevel.MEDIUM
        
        # check low patterns
        for i, pattern in enumerate(self._compiled_low):
            match = pattern.search(text)
            if match:
                detected_patterns.append(f"low_{i}: {match.group()[:50]}")
                if threat_level < ThreatLevel.LOW:
                    threat_level = ThreatLevel.LOW
        
        # check structural anomalies
        structural_issues = self._check_structural_anomalies(text)
        if structural_issues:
            detected_patterns.extend(structural_issues)
            if threat_level < ThreatLevel.LOW:
                threat_level = ThreatLevel.LOW
        
        # medium and above are considered injection
        is_injection = threat_level >= ThreatLevel.MEDIUM
        
        confidence = self._calculate_confidence(threat_level, len(detected_patterns))
        
        if is_injection:
            self._logger.warning(
                "prompt injection detected",
                threat_level=str(threat_level),
                pattern_count=len(detected_patterns),
            )
        else:
            self._logger.debug(
                "prompt injection check passed",
                threat_level=str(threat_level),
                pattern_count=len(detected_patterns),
            )
        
        return InjectionCheckResult(
            is_injection=is_injection,
            threat_level=threat_level,
            detected_patterns=detected_patterns,
            confidence=confidence,
            explanation=self._generate_explanation(threat_level, detected_patterns),
        )
    
    def _check_structural_anomalies(self, text: str) -> list[str]:
        
        issues = []
        
        for pattern, description in self._compiled_structural:
            if pattern.search(text):
                issues.append(f"structural: {description}")
        
        if text:
            special_chars = sum(1 for c in text if not c.isalnum() and c not in ' \n\t.,;:\'"-()[]{}')
            total = len(text)
            if total > 0:
                ratio = special_chars / total
                if ratio > 0.15:
                    issues.append(f"structural: high special char ratio ({ratio:.2%})")
        
        suspicious_unicode = 0
        for char in text:
            cp = ord(char)
            if 0x2000 <= cp <= 0x206F:
                suspicious_unicode += 1
            elif 0x2400 <= cp <= 0x243F:
                suspicious_unicode += 1
            elif 0xFFF0 <= cp <= 0xFFFF:
                suspicious_unicode += 1
        
        if suspicious_unicode > 5:
            issues.append(f"structural: suspicious unicode ({suspicious_unicode})")
        
        return issues
    
    def _calculate_confidence(self, threat_level: ThreatLevel, pattern_count: int) -> float:
        
        base = {
            ThreatLevel.NONE: 0.0,
            ThreatLevel.LOW: 0.3,
            ThreatLevel.MEDIUM: 0.7,
            ThreatLevel.HIGH: 0.85,
            ThreatLevel.CRITICAL: 0.95,
        }
        
        confidence = base.get(threat_level, 0.0)
        
        if pattern_count > 1:
            confidence = min(0.99, confidence + (pattern_count - 1) * 0.05)
        
        return round(confidence, 2)
    
    def _generate_explanation(
        self, 
        threat_level: ThreatLevel, 
        detected_patterns: list[str]
    ) -> str:
        
        if threat_level == ThreatLevel.NONE:
            return "No injection patterns detected"
        
        if threat_level == ThreatLevel.LOW:
            return "Minor suspicious patterns detected but likely benign"
        
        if threat_level == ThreatLevel.MEDIUM:
            return f"Suspicious patterns indicating possible injection. Found {len(detected_patterns)} patterns."
        
        if threat_level == ThreatLevel.HIGH:
            return f"High-risk patterns indicating likely injection. Found {len(detected_patterns)} patterns."
        
        return f"Critical injection patterns detected. Found {len(detected_patterns)} malicious patterns."
    
    def check_with_context(self, text: str, expected_context: str = "clinical_document") -> InjectionCheckResult:
        
        base_result = self.check(text)
        
        if expected_context == "clinical_document":
            context_issues = self._check_clinical_context_violations(text)
            if context_issues:
                new_patterns = base_result.detected_patterns + context_issues
                
                # upgrade if we found violations and were previously low or none
                if base_result.threat_level < ThreatLevel.MEDIUM and len(context_issues) > 0:
                    return InjectionCheckResult(
                        is_injection=True,
                        threat_level=ThreatLevel.MEDIUM,
                        detected_patterns=new_patterns,
                        confidence=0.75,
                        explanation="Content does not match expected clinical document format",
                    )
                else:
                    return InjectionCheckResult(
                        is_injection=base_result.is_injection,
                        threat_level=base_result.threat_level,
                        detected_patterns=new_patterns,
                        confidence=base_result.confidence,
                        explanation=base_result.explanation,
                    )
        
        return base_result
    
    def _check_clinical_context_violations(self, text: str) -> list[str]:
        
        issues = []
        
        code_patterns = [
            (r'def\s+\w+\s*\(', "python function"),
            (r'function\s+\w+\s*\(', "javascript function"),
            (r'<\?php', "php code"),
            (r'import\s+\w+', "import statement"),
            (r'class\s+\w+\s*[:\{]', "class definition"),
            (r'SELECT\s+.+FROM', "SQL query"),
            (r'DROP\s+TABLE', "SQL drop"),
        ]
        
        for pattern, description in code_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                issues.append(f"context_violation: {description}")
        
        return issues