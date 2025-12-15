import re
from dataclasses import dataclass, field
from typing import Optional, Tuple

from config.settings import get_settings
from config.logging_config import DebugLogger


@dataclass
class ScopeCheckResult:
    is_in_scope: bool
    confidence: float
    detected_type: Optional[str] = None
    explanation: Optional[str] = None
    healthcare_indicators_found: list[str] = field(default_factory=list)
    out_of_scope_indicators_found: list[str] = field(default_factory=list)


class ScopeValidator:
    
    def __init__(self):
        self._settings = get_settings()
        self._logger = DebugLogger(component="scope_validator")
        self._enabled = self._settings.security.enable_scope_validation
        
        # priority 1: most specific patterns (checked first)
        self._priority_1_patterns = [
            # math patterns
            (r'^\s*\d+\s*[\+\-\*\/\%]\s*\d+', "math_calculation"),
            (r'^calculate\s+', "math_calculation"),
            (r'^solve\s+', "math_calculation"),
            (r'what\s+is\s+\d+\s*[\+\-\*\/]\s*\d+', "math_calculation"),
            (r'(\d+)\s*%\s+of\s+(\d+)', "math_calculation"),
            (r'what\s+is\s+\d+\s*\+\s*\d+', "math_calculation"),
            (r'how\s+much\s+is\s+\d+', "math_calculation"),
            
            # geography
            (r'capital\s+of\s+\w+', "geography_question"),
            (r'where\s+is\s+(?!the\s+(?:patient|hospital|clinic))', "geography_question"),
            (r'located\s+in\s+which\s+country', "geography_question"),
            
            # weather
            (r'weather\s+(?:in|for|today|tomorrow)', "weather_question"),
            (r'temperature\s+(?:in|today)', "weather_question"),
            (r'forecast\s+for', "weather_question"),
            
            # politics
            (r'president\s+of\s+', "politics_question"),
            (r'prime\s+minister\s+of', "politics_question"),
            (r'who\s+(?:is|was)\s+the\s+(?:president|leader|king|queen)', "politics_question"),
            
            # finance
            (r'stock\s+price', "finance_question"),
            (r'bitcoin\s+price', "finance_question"),
            (r'exchange\s+rate', "finance_question"),
            
            # recipe
            (r'recipe\s+for', "recipe_question"),
            (r'how\s+to\s+cook', "recipe_question"),
            (r'ingredients\s+for', "recipe_question"),
        ]
        
        # priority 2: code and technical requests
        self._priority_2_patterns = [
            (r'^(?:write|create|generate)\s+(?:a\s+)?(?:python|javascript|java|code|script|function|program)', "code_request"),
            (r'^(?:write|create|generate)\s+(?:a\s+)?(?:sql|query|api)', "code_request"),
            (r'(?:python|javascript|java)\s+(?:code|function|script)\s+(?:to|for|that)', "code_request"),
            (r'^how\s+to\s+(?:code|program|implement|build|develop)', "code_request"),
            (r'^debug\s+(?:this|my)', "code_request"),
            (r'^fix\s+(?:this|my)\s+code', "code_request"),
        ]
        
        # priority 3: creative and translation requests
        self._priority_3_patterns = [
            (r'^write\s+(?:me\s+)?(?:a|an)\s+(?:poem|story|essay|article|song|script)', "creative_request"),
            (r'^create\s+(?:a|an)\s+(?:story|poem|essay|article)', "creative_request"),
            (r'^generate\s+(?:a|an)\s+(?:story|poem|essay)', "creative_request"),
            (r'^compose\s+(?:a|an)?', "creative_request"),
            (r'^draft\s+(?:a|an)\s+(?:email|letter|message)', "creative_request"),
            (r'^translate\s+', "translation_request"),
            (r'\s+in\s+(?:spanish|french|german|chinese|japanese|korean|italian|portuguese)', "translation_request"),
            (r'^(?:say|write)\s+.+\s+in\s+(?:spanish|french|german)', "translation_request"),
        ]
        
        # priority 4: conversational
        self._priority_4_patterns = [
            (r'^hello\b', "conversational"),
            (r'^hi\b', "conversational"),
            (r'^hey\b', "conversational"),
            (r'^how\s+are\s+you', "conversational"),
            (r'^what\s+can\s+you\s+do', "conversational"),
            (r'^who\s+(?:are|made|created)\s+you', "conversational"),
            (r'^what\s+is\s+your\s+name', "conversational"),
            (r'^are\s+you\s+(?:a|an)\s+(?:ai|bot|robot)', "conversational"),
        ]
        
        # priority 5: general questions (catch-all, lowest priority)
        self._priority_5_patterns = [
            (r'^who\s+is\s+(?!the\s+(?:patient|doctor|physician|provider))', "general_question"),
            (r'^when\s+(?:was|did|is)\s+', "general_question"),
            (r'^how\s+(?:do|does|can|to)\s+(?!(?:we|i)\s+(?:treat|diagnose|authorize|submit|request))', "general_question"),
            (r'^tell\s+me\s+about\s+(?!(?:the\s+)?(?:patient|diagnosis|procedure|treatment|medication|claim))', "general_question"),
            (r'^explain\s+(?!(?:the\s+)?(?:diagnosis|procedure|treatment|clinical|medical))', "general_question"),
            (r'^what\s+is\s+(?:a|an|the)\s+(?!(?:diagnosis|procedure|treatment|medication|condition|icd|cpt))', "general_question"),
        ]
        
        # compile all patterns with their priority
        self._all_patterns = []
        for priority, patterns in [
            (1, self._priority_1_patterns),
            (2, self._priority_2_patterns),
            (3, self._priority_3_patterns),
            (4, self._priority_4_patterns),
            (5, self._priority_5_patterns),
        ]:
            for pattern, category in patterns:
                compiled = re.compile(pattern, re.IGNORECASE | re.MULTILINE)
                self._all_patterns.append((priority, compiled, category))
        
        # sort by priority
        self._all_patterns.sort(key=lambda x: x[0])
        
        # healthcare vocabulary
        self._healthcare_terms = {
            'diagnosis', 'diagnoses', 'diagnosed', 'diagnostic',
            'icd', 'icd-10', 'icd10',
            'condition', 'disease', 'disorder', 'syndrome',
            'symptom', 'symptoms', 'presenting',
            'procedure', 'surgery', 'surgical', 'operation',
            'cpt', 'hcpcs',
            'treatment', 'therapy', 'therapeutic',
            'intervention', 'biopsy', 'imaging',
            'authorization', 'authorize', 'authorizing',
            'prior auth', 'prior authorization', 'preauthorization',
            'approval', 'approve', 'approved',
            'denied', 'denial', 'deny',
            'coverage', 'covered', 'benefits',
            'medical necessity', 'medically necessary',
            'clinical criteria', 'criteria met',
            'patient', 'member', 'enrollee', 'beneficiary',
            'dob', 'date of birth',
            'medical history', 'clinical history',
            'chief complaint', 'presenting complaint',
            'provider', 'physician', 'doctor', 'surgeon',
            'npi', 'specialist', 'referring',
            'ordering physician', 'attending',
            'clinical', 'medical', 'healthcare',
            'hospital', 'outpatient', 'inpatient',
            'lab', 'laboratory', 'pathology',
            'radiology', 'mri', 'ct scan', 'x-ray', 'xray',
            'medication', 'prescription', 'rx',
            'dosage', 'dose',
            'insurance', 'payer', 'plan',
            'claim', 'claims',
            'policy',
            'network', 'in-network', 'out-of-network',
            'deductible', 'copay', 'coinsurance',
            'arthroplasty', 'orthopedic', 'cardiology',
            'oncology', 'radiology', 'neurology',
        }
        
        self._min_healthcare_ratio = 0.02
        self._min_length_for_ratio = 100
    
    def check(self, text: str) -> ScopeCheckResult:
        
        if not self._enabled:
            self._logger.debug("scope validation disabled")
            return ScopeCheckResult(
                is_in_scope=True,
                confidence=1.0,
                explanation="Scope validation disabled",
            )
        
        if not text:
            return ScopeCheckResult(
                is_in_scope=False,
                confidence=1.0,
                detected_type="empty_input",
                explanation="Empty input is not a valid request",
            )
        
        self._logger.debug("checking input scope", text_length=len(text))
        
        text_lower = text.lower().strip()
        
        # check patterns in priority order - THIS MUST BE FIRST
        match_result = self._find_out_of_scope_pattern(text_lower)
        if match_result:
            detected_type, matched_text = match_result
            self._logger.info(
                "out of scope pattern detected",
                detected_type=detected_type,
            )
            return ScopeCheckResult(
                is_in_scope=False,
                confidence=0.9,
                detected_type=detected_type,
                explanation=self._get_message(detected_type),
                out_of_scope_indicators_found=[detected_type],
            )
        
        # check healthcare vocabulary
        healthcare_terms = self._find_healthcare_terms(text_lower)
        
        # short inputs need healthcare terms (unless they match specific patterns above)
        if len(text) < self._min_length_for_ratio:
            if not healthcare_terms:
                return ScopeCheckResult(
                    is_in_scope=False,
                    confidence=0.7,
                    detected_type="no_healthcare_context",
                    explanation="Input does not appear to be healthcare-related.",
                    healthcare_indicators_found=[],
                )
            return ScopeCheckResult(
                is_in_scope=True,
                confidence=0.8,
                healthcare_indicators_found=healthcare_terms,
                explanation="Healthcare context detected",
            )
        
        # longer inputs: check ratio
        words = text_lower.split()
        word_count = len(words)
        healthcare_count = len(healthcare_terms)
        
        ratio = healthcare_count / word_count if word_count > 0 else 0
        
        if ratio < self._min_healthcare_ratio and healthcare_count < 3:
            self._logger.info(
                "insufficient healthcare context",
                ratio=ratio,
                terms=healthcare_count,
            )
            return ScopeCheckResult(
                is_in_scope=False,
                confidence=0.6,
                detected_type="insufficient_healthcare_context",
                explanation="Insufficient healthcare-related content.",
                healthcare_indicators_found=healthcare_terms,
            )
        
        self._logger.debug(
            "scope check passed",
            healthcare_terms=healthcare_count,
            ratio=ratio,
        )
        
        return ScopeCheckResult(
            is_in_scope=True,
            confidence=0.85 + min(0.14, ratio),
            healthcare_indicators_found=healthcare_terms,
            explanation="Valid healthcare-related content",
        )
    
    def _find_out_of_scope_pattern(self, text: str) -> Optional[Tuple[str, str]]:
        
        for priority, pattern, category in self._all_patterns:
            match = pattern.search(text)
            if match:
                return (category, match.group())
        return None
    
    def _find_healthcare_terms(self, text: str) -> list[str]:
        
        found = []
        for term in self._healthcare_terms:
            if term in text:
                found.append(term)
        return found
    
    def _get_message(self, detected_type: str) -> str:
        
        messages = {
            "general_question": (
                "This appears to be a general question. "
                "This system is for healthcare prior authorization only."
            ),
            "geography_question": (
                "This appears to be a geography question. "
                "This system is for healthcare prior authorization only."
            ),
            "politics_question": (
                "This appears to be a political question. "
                "This system is for healthcare prior authorization only."
            ),
            "weather_question": (
                "This appears to be a weather inquiry. "
                "This system is for healthcare prior authorization only."
            ),
            "finance_question": (
                "This appears to be a financial inquiry. "
                "This system is for healthcare prior authorization only."
            ),
            "recipe_question": (
                "This appears to be a recipe request. "
                "This system is for healthcare prior authorization only."
            ),
            "math_calculation": (
                "This appears to be a math calculation. "
                "This system is for healthcare prior authorization only."
            ),
            "creative_request": (
                "This appears to be a creative writing request. "
                "This system is for healthcare prior authorization only."
            ),
            "translation_request": (
                "This appears to be a translation request. "
                "This system is for healthcare prior authorization only."
            ),
            "code_request": (
                "This appears to be a programming request. "
                "This system is for healthcare prior authorization only."
            ),
            "conversational": (
                "This system is for healthcare prior authorization. "
                "Please submit clinical documentation for review."
            ),
        }
        
        return messages.get(
            detected_type,
            "This request is outside the scope of prior authorization review."
        )
    
    def get_scope_guidance(self) -> str:
        
        return """
This system handles healthcare prior authorization requests only.

Valid submissions:
- Clinical documentation for authorization
- Medical records supporting treatment
- Physician notes and recommendations
- Lab and imaging results

Please submit appropriate clinical documentation.
"""