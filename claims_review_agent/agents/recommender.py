"""Recommender agent - synthesizes all evaluations and makes final authorization decision."""
from agents.base_agent import BaseAgent
from services.llm_service import LLMService
from core.state import ClaimState
from models import AuthorizationRecommendation
from config.logging_config import DebugLogger, AgentIOLogger


class RecommenderAgent(BaseAgent):
    
    def __init__(self):
        super().__init__("recommender")
        self.llm_service = LLMService()
        self._logger = DebugLogger(component="recommender")
        self._io_logger = AgentIOLogger(agent_name="recommender")
    
    def process(self, state: ClaimState) -> ClaimState:
        trace_entry, transaction_id = self._start_processing(
            state,
            ["extraction", "policy_matches", "clinical_evaluation"]
        )
        
        try:
            # Get data with defaults
            extraction = state.get("extraction") or {}
            policy_matches = state.get("policy_matches") or []
            clinical_eval = state.get("clinical_evaluation") or {}
            
            # DEBUG: Print what we received
            print(f"\n🟡 RECOMMENDER - RECEIVED DATA:")
            print(f"policy_matches type: {type(policy_matches)}")
            print(f"policy_matches length: {len(policy_matches)}")
            if policy_matches:
                for i, pm in enumerate(policy_matches):
                    print(f"  [{i}] type: {type(pm)}, value: {pm}")
                    if hasattr(pm, 'policy_name'):
                        print(f"       has policy_name: {pm.policy_name}")
                    elif isinstance(pm, dict):
                        print(f"       dict keys: {pm.keys()}")
            print(f"clinical_eval: {clinical_eval}")
            print()
            
            # Log agent input
            self._io_logger.log_agent_input(
                claim_id=state.get("claim_id", "unknown"),
                input_data=state,
                input_keys=["extraction", "policy_matches", "clinical_evaluation"]
            )
            
            if not extraction:
                extraction = {
                    "diagnoses": [],
                    "procedures": [],
                    "patient_name": "Unknown",
                    "provider_name": "Unknown",
                }
            
            if not clinical_eval:
                clinical_eval = {
                    "is_medically_necessary": True,
                    "confidence_score": 0.5,
                    "clinical_rationale": "Insufficient clinical data for full evaluation",
                }
            
            self._logger.info(
                "recommendation_synthesis_starting",
                claim_id=state.get("claim_id"),
                num_policies=len(policy_matches),
                medical_necessary=clinical_eval.get("is_medically_necessary")
            )
            
            recommendation_prompt = self._build_recommendation_prompt(
                extraction,
                policy_matches,
                clinical_eval
            )
            
            self._logger.debug(
                "making_recommendation",
                patient=extraction.get("patient_member_id"),
                procedures=len(extraction.get("procedures", [])),
                diagnoses=len(extraction.get("diagnoses", []))
            )
            
            # SHORT-CIRCUIT LOGIC: If policy matches and medically necessary, approve directly
            has_policy_match = len(policy_matches) > 0
            is_medically_necessary = clinical_eval.get("is_medically_necessary", False)
            clinical_confidence = clinical_eval.get("confidence_score", 0.0)
            
            # If all criteria clearly met, approve without LLM call
            if has_policy_match and is_medically_necessary and clinical_confidence >= 0.6:
                self._logger.info(
                    "short_circuit_approved",
                    claim_id=state.get("claim_id"),
                    reason="Policy match + Medical necessity confirmed"
                )
                recommendation_result = {
                    "decision": "APPROVED",
                    "confidence_score": min(0.95, clinical_confidence),  # Use clinical confidence, capped at 0.95
                    "reasoning": "Prior authorization approved based on policy coverage and confirmed medical necessity.",
                    "conditions": [],
                    "appeal_instructions": "",
                    "required_documentation": []
                }
                # No LLM call was made, so tokens_used = 0
                llm_tokens_used = 0
            else:
                # Otherwise, use LLM for complex decision
                recommendation_result = self.llm_service.make_recommendation(
                    prompt=recommendation_prompt,
                    extraction=extraction,
                    policy_matches=policy_matches,
                    clinical_eval=clinical_eval
                )
                # LLM was called, estimate tokens
                llm_tokens_used = len(str(recommendation_result)) // 4 + len(recommendation_prompt) // 4
            
            decision = recommendation_result.get("decision", "PENDING_INFO")
            confidence = recommendation_result.get("confidence_score", 0.0)
            reasoning = recommendation_result.get("reasoning", "")
            conditions = recommendation_result.get("conditions", [])
            appeal_instructions = recommendation_result.get("appeal_instructions", "")
            required_documentation = recommendation_result.get("required_documentation", [])
            
            # Enhance reasoning with policy criteria details
            enhanced_reasoning = self._enhance_reasoning_with_criteria(
                decision,
                reasoning,
                policy_matches,
                clinical_eval,
                extraction
            )
            
            self._logger.info(
                "recommendation_made",
                claim_id=state.get("claim_id"),
                decision=decision,
                confidence=confidence,
                policy_matches=len(policy_matches),
                has_clinical_support=clinical_eval.get("is_medically_necessary", False)
            )
            
            recommendation = AuthorizationRecommendation(
                decision=decision,
                confidence_score=confidence,
                reasoning=enhanced_reasoning,
                conditions=conditions,
                appeal_instructions=appeal_instructions,
                required_documentation=required_documentation,
            )
            
            state["recommendation"] = {
                "decision": recommendation.decision,
                "confidence_score": recommendation.confidence_score,
                "reasoning": recommendation.reasoning,
                "conditions": recommendation.conditions,
                "appeal_instructions": recommendation.appeal_instructions,
                "required_documentation": recommendation.required_documentation,
            }
            
            # Log agent output
            self._io_logger.log_agent_output(
                claim_id=state.get("claim_id", "unknown"),
                output_data=state,
                output_keys=["recommendation"],
                status="success"
            )
            
            state["current_agent"] = "output_formatter"
            state["should_terminate"] = False
            
            self._logger.info(
                "recommender_completed",
                claim_id=state.get("claim_id"),
                final_decision=decision
            )
            
            return self._complete_processing(
                state,
                trace_entry,
                output_keys=["recommendation"],
                tokens_used=llm_tokens_used  # CRITICAL FIX: Pass actual tokens used
            )
        
        except Exception as e:
            import traceback
            tb_str = traceback.format_exc()
            self._logger.error(
                "recommender_exception",
                error=str(e),
                error_type=type(e).__name__,
                traceback=tb_str
            )
            print(f"\n❌ RECOMMENDER ERROR:\n{tb_str}\n")
            return self._handle_error(state, trace_entry, e)
    
    def _enhance_reasoning_with_criteria(
        self,
        decision: str,
        base_reasoning: str,
        policy_matches: list,
        clinical_eval: dict,
        extraction: dict
    ) -> str:
        """Enhance the LLM reasoning with specific policy criteria details."""
        
        enhanced = base_reasoning or ""
        
        # Add policy criteria summary
        if policy_matches:
            criteria_met = []
            for pm in policy_matches:
                policy_name = getattr(pm, 'policy_name', pm.get('policy_name')) if hasattr(pm, 'policy_name') or isinstance(pm, dict) else 'Unknown'
                criteria_met.append(f"✅ Policy '{policy_name}' matches")
            
            if criteria_met and "Policy Criteria" not in enhanced:
                enhanced += "\n\n**Policy Criteria Met:**\n"
                enhanced += "\n".join(criteria_met)
        
        # Add clinical evaluation summary
        if clinical_eval:
            is_medically_necessary = clinical_eval.get("is_medically_necessary", False)
            clinical_confidence = clinical_eval.get("confidence_score", 0.0)
            
            if "Clinical Necessity" not in enhanced:
                enhanced += f"\n\n**Clinical Necessity:** "
                if is_medically_necessary:
                    enhanced += f"✅ Medically necessary (Confidence: {clinical_confidence:.0%})"
                else:
                    enhanced += f"❌ May not be medically necessary (Confidence: {clinical_confidence:.0%})"
        
        # Add specific guidance based on decision type
        if decision == "APPROVED" and "next steps" not in enhanced.lower():
            enhanced += "\n\n**Next Steps:**\n✅ Prior authorization approved\n📧 Notification will be sent to provider\n🕐 Valid for 30 days"
        elif decision == "DENIED" and "appeal" not in enhanced.lower():
            enhanced += "\n\n**Appeal Option:** You may appeal this decision with additional supporting documentation"
        elif decision == "PENDING_INFO" and "required" not in enhanced.lower():
            enhanced += "\n\n**Action Required:** Please provide the listed documentation to complete the review"
        
        return enhanced
    
    def _build_recommendation_prompt(
        self,
        extraction: dict,
        policy_matches: list,
        clinical_eval: dict
    ) -> str:
        patient_name = extraction.get("patient_name", "Unknown Patient")
        # Handle None values in diagnosis/procedure codes
        diagnoses = ", ".join([
            str(d.get("code")) for d in extraction.get("diagnoses", [])
            if d.get("code") is not None
        ]) or "Pending"
        procedures = ", ".join([
            str(p.get("code")) for p in extraction.get("procedures", [])
            if p.get("code") is not None
        ]) or "Pending"
        provider_name = extraction.get("provider_name", "Unknown Provider")
        
        is_medically_necessary = clinical_eval.get("is_medically_necessary", False)
        clinical_confidence = clinical_eval.get("confidence_score", 0.0)
        clinical_rationale = clinical_eval.get("clinical_rationale", "")
        
        policies_info = []
        for pm in policy_matches:
            if hasattr(pm, 'policy_name') and hasattr(pm, 'coverage_percentage') and hasattr(pm, 'pre_auth_required'):
                policies_info.append(
                    f"- {pm.policy_name}: {pm.coverage_percentage}% coverage, Pre-auth required: {pm.pre_auth_required}"
                )
            elif isinstance(pm, dict):
                policies_info.append(
                    f"- {pm.get('policy_name', 'Unknown')}: {pm.get('coverage_percentage', 0)}% coverage, Pre-auth required: {pm.get('pre_auth_required', True)}"
                )
        
        prompt = f"""FINAL AUTHORIZATION DECISION

PATIENT & PROVIDER:
- Patient: {patient_name}
- Provider: {provider_name}

CLINICAL:
- Diagnoses: {diagnoses or 'Pending'}
- Procedures: {procedures or 'Pending'}

POLICIES MATCHED:
{chr(10).join(policies_info) if policies_info else "- No matching policies"}

MEDICAL NECESSITY: {is_medically_necessary} (Confidence: {clinical_confidence:.0%})
Rationale: {clinical_rationale}

DECISION RULES:
1. APPROVED: Policy covers + Medically necessary (confidence ≥60%)
2. DENIED: Not medically necessary OR no policy coverage
3. PENDING_INFO: Insufficient evidence

TASK: Decide (APPROVED/DENIED/PENDING_INFO) and explain briefly.
Respond as JSON: {{"decision": "...", "confidence_score": 0-1, "reasoning": "...", "conditions": [...], "appeal_instructions": "...", "required_documentation": [...]}}"""
        return prompt
