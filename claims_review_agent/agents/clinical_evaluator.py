"""Clinical evaluator agent - assesses medical necessity and clinical appropriateness."""
from agents.base_agent import BaseAgent
from services.llm_service import LLMService
from core.state import ClaimState
from models import MedicalNecessityEvaluation
from config.logging_config import DebugLogger, AgentIOLogger


class ClinicalEvaluatorAgent(BaseAgent):
    
    def __init__(self):
        super().__init__("clinical_evaluator")
        self.llm_service = LLMService()
        self._logger = DebugLogger(component="clinical_evaluator")
        self._io_logger = AgentIOLogger(agent_name="clinical_evaluator")
    
    def process(self, state: ClaimState) -> ClaimState:
        trace_entry, transaction_id = self._start_processing(
            state, 
            ["extraction", "policy_matches"]
        )
        
        try:
            # Get data with defaults
            extraction = state.get("extraction") or {}
            policy_matches = state.get("policy_matches") or []
            
            # DEBUG: Print what we received
            print(f"\n🔵 CLINICAL EVALUATOR - RECEIVED DATA:")
            print(f"policy_matches type: {type(policy_matches)}")
            print(f"policy_matches length: {len(policy_matches)}")
            if policy_matches:
                for i, pm in enumerate(policy_matches):
                    print(f"  [{i}] type: {type(pm)}, value: {pm}")
                    if hasattr(pm, 'policy_name'):
                        print(f"       has policy_name: {pm.policy_name}")
                    elif isinstance(pm, dict):
                        print(f"       dict keys: {pm.keys()}")
            print()
            
            # Log agent input
            self._io_logger.log_agent_input(
                claim_id=state.get("claim_id", "unknown"),
                input_data=state,
                input_keys=["extraction", "policy_matches"]
            )
            
            self._logger.info(
                "clinical_evaluator_received_data",
                claim_id=state.get("claim_id"),
                has_extraction=bool(extraction),
                has_policy_matches=bool(policy_matches),
                has_raw_document=bool(state.get("raw_clinical_document")),
                raw_doc_length=len(state.get("raw_clinical_document", "")) if state.get("raw_clinical_document") else 0,
                extraction_keys=list(extraction.keys()) if extraction else [],
                num_policies=len(policy_matches),
                state_keys=list(state.keys())
            )
            
            if not extraction and not policy_matches:
                self._logger.warning("no extraction or policy data, using minimal defaults")
                extraction = {
                    "diagnoses": [],
                    "procedures": [],
                    "clinical_summary": "Medical necessity evaluation requested",
                }
                policy_matches = []
            
            self._logger.info(
                "clinical_evaluation_starting",
                claim_id=state.get("claim_id"),
                num_policies=len(policy_matches)
            )
            
            diagnoses = extraction.get("diagnoses", [])
            procedures = extraction.get("procedures", [])
            clinical_summary = extraction.get("clinical_summary", "")
            
            # Get the full clinical document if available (more comprehensive)
            full_clinical_document = state.get("raw_clinical_document", "") or clinical_summary
            
            # Use defaults if empty instead of failing
            if not diagnoses:
                diagnoses = [{"code": "Pending", "description": "Diagnosis to be confirmed"}]
            if not procedures:
                procedures = [{"code": "Pending", "description": "Procedure to be confirmed"}]
            
            self._logger.debug(
                "evaluating_medical_necessity",
                diagnoses=len(diagnoses),
                procedures=len(procedures),
                policy_count=len(policy_matches),
                has_full_document=bool(full_clinical_document and len(full_clinical_document) > len(clinical_summary))
            )
            
            evaluation_prompt = self._build_evaluation_prompt(
                diagnoses,
                procedures,
                full_clinical_document,  # Pass full document instead of summary
                policy_matches
            )
            
            # Log the prompt being sent to LLM
            print(f"\n📋 CLINICAL EVALUATOR - PROMPT BEING SENT TO LLM:")
            print(f"{evaluation_prompt[:500]}...")
            print(f"\nFull clinical document length: {len(full_clinical_document)} chars")
            print(f"Has clinical details: {'Grade' in full_clinical_document or 'conservative' in full_clinical_document}\n")
            
            evaluation_result = self.llm_service.evaluate_medical_necessity(
                prompt=evaluation_prompt,
                diagnoses=diagnoses,
                procedures=procedures,
                clinical_context=full_clinical_document  # Pass full document
            )
            
            is_medically_necessary = evaluation_result.get("is_medically_necessary", False)
            confidence_score = evaluation_result.get("confidence_score", 0.0)
            rationale = evaluation_result.get("rationale", "")
            supporting_evidence = evaluation_result.get("supporting_evidence", [])
            guidelines = evaluation_result.get("clinical_guidelines", [])
            alternatives = evaluation_result.get("alternatives_considered", [])
            contraindications = evaluation_result.get("contraindications_checked", [])
            
            self._logger.info(
                "medical_necessity_assessed",
                claim_id=state.get("claim_id"),
                is_necessary=is_medically_necessary,
                confidence=confidence_score
            )
            
            evaluation = MedicalNecessityEvaluation(
                is_medically_necessary=is_medically_necessary,
                confidence_score=confidence_score,
                clinical_rationale=rationale,
                supporting_evidence=supporting_evidence,
                guideline_references=guidelines,
                alternative_treatments_considered=alternatives,
                contraindications_checked=contraindications,
            )
            
            state["clinical_evaluation"] = {
                "is_medically_necessary": evaluation.is_medically_necessary,
                "confidence_score": evaluation.confidence_score,
                "clinical_rationale": evaluation.clinical_rationale,
                "supporting_evidence": evaluation.supporting_evidence,
                "guideline_references": evaluation.guideline_references,
                "alternative_treatments_considered": evaluation.alternative_treatments_considered,
                "contraindications_checked": evaluation.contraindications_checked,
            }
            
            # Log agent output
            self._io_logger.log_agent_output(
                claim_id=state.get("claim_id", "unknown"),
                output_data=state,
                output_keys=["clinical_evaluation"],
                status="success"
            )
            
            state["current_agent"] = "recommender"
            
            self._logger.info(
                "clinical_evaluation_completed",
                claim_id=state.get("claim_id")
            )
            
            return self._complete_processing(
                state,
                trace_entry,
                output_keys=["clinical_evaluation"],
                tokens_used=len(str(evaluation)) // 4
            )
        
        except Exception as e:
            import traceback
            tb_str = traceback.format_exc()
            self._logger.error(
                "clinical_evaluator_exception",
                error=str(e),
                error_type=type(e).__name__,
                traceback=tb_str
            )
            print(f"\n❌ CLINICAL EVALUATOR ERROR:\n{tb_str}\n")
            return self._handle_error(state, trace_entry, e)
    
    def _build_evaluation_prompt(
        self,
        diagnoses: list,
        procedures: list,
        clinical_summary: str,
        policy_matches: list
    ) -> str:
        # Handle None values in codes - filter them out and convert to strings
        diag_codes = ", ".join([
            str(d.get("code")) for d in diagnoses 
            if isinstance(d, dict) and d.get("code") is not None
        ]) or "No diagnoses provided"
        
        proc_codes = ", ".join([
            str(p.get("code")) for p in procedures 
            if isinstance(p, dict) and p.get("code") is not None
        ]) or "No procedures provided"
        
        # Handle policy_matches - they could be PolicyMatchResult objects or dicts
        policy_names = []
        for pm in policy_matches:
            print(f"  DEBUG pm: type={type(pm)}, has policy_name={hasattr(pm, 'policy_name')}, value={pm}")
            if hasattr(pm, 'policy_name'):
                policy_names.append(pm.policy_name)
                print(f"    -> Added from attribute: {pm.policy_name}")
            elif isinstance(pm, dict) and 'policy_name' in pm:
                policy_names.append(pm['policy_name'])
                print(f"    -> Added from dict: {pm['policy_name']}")
            else:
                print(f"    -> Could not extract policy_name")
        
        policy_names_str = ", ".join(policy_names) if policy_names else "No matching policies"
        
        # Truncate clinical summary if it's very long to speed up LLM processing
        clinical_context = clinical_summary[:2000] if clinical_summary else "No clinical context provided"
        
        prompt = f"""Is this procedure medically necessary?

Diagnoses: {diag_codes}
Procedures: {proc_codes}
Matching Policies: {policy_names_str}

Clinical Info:
{clinical_context}

Assess: (1) Medical necessity? (2) Confidence (0-1)? (3) Rationale? (4) Alternatives? (5) Contraindications?

JSON: {{"is_medically_necessary": bool, "confidence_score": 0-1, "rationale": "...", "supporting_evidence": [...], "clinical_guidelines": [...], "alternatives_considered": [...], "contraindications_checked": [...]}}"""
        return prompt
