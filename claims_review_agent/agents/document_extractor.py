from typing import Optional
import json

from agents.base_agent import BaseAgent
from core.state import ClaimState
from services.llm_service import LLMService
from models import ExtractedClaimData, PatientInfo, ProviderInfo, DiagnosisCode, ProcedureCode, ServiceInfo, ClinicalInfo
from config.logging_config import DebugLogger, AgentIOLogger


class DocumentExtractorAgent(BaseAgent):
    
    def __init__(self):
        super().__init__("document_extractor")
        self._llm_service = LLMService()
        self._logger = DebugLogger(component="document_extractor")
        self._io_logger = AgentIOLogger(agent_name="document_extractor")
    
    def process(self, state: ClaimState) -> ClaimState:
        
        trace_entry, transaction_id = self._start_processing(
            state,
            input_keys=["raw_clinical_document"],
        )
        
        try:
            if not self._validate_state(state, ["raw_clinical_document"]):
                return self._handle_error(
                    state,
                    trace_entry,
                    ValueError("Missing raw_clinical_document in state"),
                )
            
            clinical_document = state["raw_clinical_document"]
            
            # Log agent input
            self._io_logger.log_agent_input(
                claim_id=state.get("claim_id", "unknown"),
                input_data=state,
                input_keys=["raw_clinical_document"]
            )
            
            self._log_step("extracting from clinical document", doc_length=len(clinical_document))
            
            self._logger.debug("calling_llm_for_extraction", claim_id=state.get("claim_id"))
            extracted_data = self._llm_service.extract_structured_data(clinical_document)
            
            self._logger.debug(
                "llm_extraction_response",
                response_keys=list(extracted_data.keys()) if isinstance(extracted_data, dict) else "not_a_dict",
                response_preview=str(extracted_data)[:300],
                claim_id=state.get("claim_id")
            )
            
            if "error" in extracted_data:
                self._logger.error(
                    "extraction_error",
                    error_msg=extracted_data.get('raw_response'),
                    claim_id=state.get("claim_id")
                )
                return self._handle_error(
                    state,
                    trace_entry,
                    ValueError(f"LLM extraction failed: {extracted_data.get('raw_response')}"),
                )
            
            self._logger.debug("parsing_extraction_response", claim_id=state.get("claim_id"))
            try:
                claim_data = self._parse_extraction(extracted_data)
            except Exception as parse_error:
                self._logger.error(
                    "parse_extraction_failed",
                    error=str(parse_error),
                    error_type=type(parse_error).__name__,
                    claim_id=state.get("claim_id")
                )
                # Use extracted_data directly as fallback
                claim_data = ExtractedClaimData(
                    patient=None,
                    requesting_provider=None,
                    diagnoses=[],
                    procedures=[],
                    urgency_level=extracted_data.get("urgency_level", "routine"),
                    extraction_confidence=extracted_data.get("confidence_score", 0.5),
                )
            
            # Build extraction using fallbacks
            diagnoses_list = []
            if claim_data.diagnoses:
                diagnoses_list = [
                    {
                        "code": d.code,
                        "description": d.description,
                        "is_primary": d.is_primary,
                    }
                    for d in claim_data.diagnoses
                ]
            else:
                diagnoses_list = extracted_data.get("diagnoses", [])
            
            procedures_list = []
            if claim_data.procedures:
                procedures_list = [
                    {
                        "code": p.code,
                        "description": p.description,
                    }
                    for p in claim_data.procedures
                ]
            else:
                procedures_list = extracted_data.get("procedures", [])
            
            state["extraction"] = {
                "patient_member_id": claim_data.patient.member_id if claim_data and claim_data.patient else extracted_data.get("member_id"),
                "patient_name": self._format_patient_name(claim_data.patient) if claim_data and claim_data.patient else extracted_data.get("patient_name"),
                "patient_dob": str(claim_data.patient.date_of_birth) if claim_data and claim_data.patient and claim_data.patient.date_of_birth else None,
                "provider_npi": claim_data.requesting_provider.npi if claim_data and claim_data.requesting_provider else extracted_data.get("provider_npi"),
                "provider_name": claim_data.requesting_provider.name if claim_data and claim_data.requesting_provider else extracted_data.get("provider_name"),
                "diagnoses": diagnoses_list,
                "procedures": procedures_list,
                "clinical_summary": self._generate_clinical_summary(claim_data) if claim_data and (claim_data.diagnoses or claim_data.procedures) else extracted_data.get("clinical_summary", ""),
                "urgency": claim_data.urgency_level if claim_data else "routine",
                "confidence": claim_data.extraction_confidence if claim_data else 0.5,
                "raw_extraction": extracted_data,
            }
            
            # Log agent output
            self._io_logger.log_agent_output(
                claim_id=state.get("claim_id", "unknown"),
                output_data=state,
                output_keys=["extraction"],
                status="success"
            )
            
            # Log what we extracted
            self._logger.info(
                "extraction_complete",
                patient_name=state["extraction"].get("patient_name"),
                num_diagnoses=len(state["extraction"].get("diagnoses", [])),
                num_procedures=len(state["extraction"].get("procedures", [])),
                diagnoses=[d.get("code") for d in state["extraction"].get("diagnoses", [])],
                procedures=[p.get("code") for p in state["extraction"].get("procedures", [])],
                claim_id=state.get("claim_id")
            )
            
            state["current_agent"] = "policy_checker"
            
            return self._complete_processing(
                state,
                trace_entry,
                output_keys=["extraction"],
                tokens_used=self._llm_service._client.chat.completions.create.__self__ if hasattr(self._llm_service._client.chat.completions, '__self__') else 0,
            )
            
        except Exception as e:
            import traceback
            self._logger.error(
                "document_extractor_exception",
                error=str(e),
                error_type=type(e).__name__,
                traceback=traceback.format_exc()
            )
            return self._handle_error(state, trace_entry, e)
    
    def _parse_extraction(self, extracted_data: dict) -> ExtractedClaimData:
        
        try:
            patient_info = None
            if "patient_name" in extracted_data or "member_id" in extracted_data:
                patient_info = PatientInfo(
                    member_id=extracted_data.get("member_id", "UNKNOWN"),
                    first_name=extracted_data.get("patient_name", "").split()[0] if extracted_data.get("patient_name") else None,
                    last_name=" ".join(extracted_data.get("patient_name", "").split()[1:]) if extracted_data.get("patient_name") else None,
                )
            
            provider_info = None
            if "provider_name" in extracted_data or "provider_npi" in extracted_data:
                provider_info = ProviderInfo(
                    npi=extracted_data.get("provider_npi", "0000000000"),
                    name=extracted_data.get("provider_name"),
                )
            
            diagnoses = []
            for dx in extracted_data.get("diagnoses", []):
                if isinstance(dx, dict):
                    diagnoses.append(DiagnosisCode(
                        code=dx.get("code", ""),
                        description=dx.get("description"),
                        is_primary=dx.get("is_primary", False),
                    ))
            
            procedures = []
            for proc in extracted_data.get("procedures", []):
                if isinstance(proc, dict):
                    procedures.append(ProcedureCode(
                        code=proc.get("code", ""),
                        description=proc.get("description"),
                    ))
            
            return ExtractedClaimData(
                patient=patient_info,
                requesting_provider=provider_info,
                diagnoses=diagnoses,
                procedures=procedures,
                urgency_level=extracted_data.get("urgency_level", "routine"),
                extraction_confidence=extracted_data.get("confidence_score", 0.75),
            )
            
        except Exception as e:
            self._logger.warning("error parsing extraction", error=str(e), error_type=type(e).__name__)
            import traceback
            self._logger.debug("parse_extraction_traceback", traceback=traceback.format_exc())
            # Return partial data even if parsing fails
            return ExtractedClaimData(
                patient=None,
                requesting_provider=None,
                diagnoses=[],
                procedures=[],
                urgency_level=extracted_data.get("urgency_level", "routine"),
                extraction_confidence=extracted_data.get("confidence_score", 0.5),
            )
    
    def _format_patient_name(self, patient: Optional[PatientInfo]) -> Optional[str]:
        
        if not patient:
            return None
        
        parts = []
        if patient.first_name:
            parts.append(patient.first_name)
        if patient.last_name:
            parts.append(patient.last_name)
        
        return " ".join(parts) if parts else None
    
    def _generate_clinical_summary(self, claim_data: ExtractedClaimData) -> str:
        
        parts = []
        
        if claim_data.patient:
            parts.append(f"Patient: {self._format_patient_name(claim_data.patient)}")
        
        if claim_data.diagnoses:
            dx_str = ", ".join([f"{d.code} ({d.description})" for d in claim_data.diagnoses])
            parts.append(f"Diagnoses: {dx_str}")
        
        if claim_data.procedures:
            proc_str = ", ".join([f"{p.code} ({p.description})" for p in claim_data.procedures])
            parts.append(f"Procedures: {proc_str}")
        
        if claim_data.requesting_provider:
            parts.append(f"Provider: {claim_data.requesting_provider.name}")
        
        return " | ".join(parts) if parts else "Clinical details extracted"
