"""Policy checker agent - evaluates extracted claims against policies."""
from agents.base_agent import BaseAgent
from services.policy_manager import PolicyManager
from core.state import ClaimState
from models import PolicyMatchResult
from config.logging_config import DebugLogger, AgentIOLogger


class PolicyCheckerAgent(BaseAgent):
    
    def __init__(self):
        super().__init__("policy_checker")
        self.policy_manager = PolicyManager()
        self._logger = DebugLogger(component="policy_checker")
        self._io_logger = AgentIOLogger(agent_name="policy_checker")
    
    def process(self, state: ClaimState) -> ClaimState:
        trace_entry, transaction_id = self._start_processing(state, ["extraction"])
        
        try:
            # Get extraction data, use defaults if missing
            extraction = state.get("extraction") or {}
            
            # Log agent input
            self._io_logger.log_agent_input(
                claim_id=state.get("claim_id", "unknown"),
                input_data=state,
                input_keys=["extraction"]
            )
            
            # Provide defaults for missing extraction data
            if not extraction:
                self._logger.warning("no extraction data found, using defaults")
                extraction = {
                    "diagnoses": [],
                    "procedures": [],
                    "patient_member_id": "UNKNOWN",
                    "patient_name": "Unknown Patient",
                }
            
            self._logger.info(
                "policy_checker_processing",
                claim_id=state.get("claim_id"),
                patient_id=extraction.get("patient_member_id")
            )
            
            if not extraction.get("diagnoses") and not extraction.get("procedures"):
                raise ValueError("No diagnoses or procedures found in extraction")
            
            self._logger.debug(
                "searching_policies",
                num_diagnoses=len(extraction.get("diagnoses", [])),
                num_procedures=len(extraction.get("procedures", []))
            )
            
            matched_policies = self._find_matching_policies(extraction)
            
            self._logger.info(
                "policies_matched",
                num_policies=len(matched_policies),
                procedure_count=len(extraction.get("procedures", [])),
                diagnosis_count=len(extraction.get("diagnoses", []))
            )
            
            policy_matches = [
                PolicyMatchResult(
                    policy_id=policy.policy_id,
                    policy_name=policy.policy_name,
                    service_category=policy.service_category,
                    coverage_percentage=policy.coverage_percentage,
                    matched_codes=self._extract_matched_codes(policy, extraction),
                    required_criteria=[c.description for c in policy.medical_necessity_criteria if c.is_required],
                    exclusions=policy.exclusions,
                    limitations=policy.limitations,
                    pre_auth_required=policy.requires_prior_auth,
                    pre_auth_timeline_days=policy.pre_auth_approval_timeline_days,
                )
                for policy in matched_policies
            ]
            
            # Convert PolicyMatchResult objects to dicts for LangGraph serialization
            # This ensures they survive the state graph transitions
            state["policy_matches"] = [
                {
                    "policy_id": pm.policy_id,
                    "policy_name": pm.policy_name,
                    "service_category": pm.service_category,
                    "coverage_percentage": pm.coverage_percentage,
                    "matched_codes": pm.matched_codes,
                    "required_criteria": pm.required_criteria,
                    "exclusions": pm.exclusions,
                    "limitations": pm.limitations,
                    "pre_auth_required": pm.pre_auth_required,
                    "pre_auth_timeline_days": pm.pre_auth_timeline_days,
                }
                for pm in policy_matches
            ]
            state["policies_checked_count"] = len(matched_policies)
            state["current_agent"] = "clinical_evaluator"
            
            # Log agent output
            self._io_logger.log_agent_output(
                claim_id=state.get("claim_id", "unknown"),
                output_data=state,
                output_keys=["policy_matches"],
                status="success"
            )
            
            # Log what we're sending to next agent
            self._logger.info(
                "policy_checker_output",
                claim_id=state.get("claim_id"),
                num_policy_matches=len(policy_matches),
                output_keys=list(state.keys()) if isinstance(state, dict) else "not_a_dict"
            )
            
            self._logger.info(
                "policy_checker_completed",
                claim_id=state.get("claim_id"),
                policies_found=len(policy_matches)
            )
            
            return self._complete_processing(
                state,
                trace_entry,
                output_keys=["policy_matches", "policies_checked_count"],
                tokens_used=len(str(matched_policies)) // 4
            )
        
        except Exception as e:
            import traceback
            tb_str = traceback.format_exc()
            self._logger.error(
                "policy_checker_exception",
                error=str(e),
                error_type=type(e).__name__,
                traceback=tb_str
            )
            print(f"\n❌ POLICY CHECKER ERROR:\n{tb_str}\n")
            return self._handle_error(state, trace_entry, e)
    
    def _find_matching_policies(self, extraction: dict) -> list:
        matched = []
        
        procedure_codes = [p.get("code") for p in extraction.get("procedures", [])]
        diagnosis_codes = [d.get("code") for d in extraction.get("diagnoses", [])]
        
        print(f"\n🔍 POLICY CHECKER - DEBUGGING:")
        print(f"Procedure codes extracted: {procedure_codes}")
        print(f"Diagnosis codes extracted: {diagnosis_codes}")
        
        for proc_code in procedure_codes:
            if proc_code:
                print(f"  Looking up CPT code: {proc_code}")
                policies = self.policy_manager.find_by_cpt_code(proc_code)
                print(f"    Found {len(policies)} policies for {proc_code}")
                for p in policies:
                    print(f"      - {p.policy_id}: {p.policy_name}")
                matched.extend(policies)
        
        for diag_code in diagnosis_codes:
            if diag_code:
                print(f"  Looking up ICD code: {diag_code}")
                policies = self.policy_manager.find_by_icd_code(diag_code)
                print(f"    Found {len(policies)} policies for {diag_code}")
                for p in policies:
                    print(f"      - {p.policy_id}: {p.policy_name}")
                matched.extend(policies)
        
        unique_matched = {}
        for policy in matched:
            if policy.policy_id not in unique_matched:
                unique_matched[policy.policy_id] = policy
        
        print(f"Total unique policies matched: {len(unique_matched)}")
        print()
        
        return list(unique_matched.values())
    
    def _extract_matched_codes(self, policy, extraction: dict) -> dict:
        matched = {
            "procedures": [],
            "diagnoses": []
        }
        
        procedure_codes = [p.get("code") for p in extraction.get("procedures", [])]
        diagnosis_codes = [d.get("code") for d in extraction.get("diagnoses", [])]
        
        policy_cpt_codes = policy.cpt_codes
        policy_icd_codes = policy.icd_codes
        
        matched["procedures"] = [code for code in procedure_codes if code in policy_cpt_codes]
        matched["diagnoses"] = [code for code in diagnosis_codes if code in policy_icd_codes]
        
        return matched
