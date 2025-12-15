import json
from pathlib import Path
from typing import Optional, Dict, List, Any
from dataclasses import dataclass

from config.logging_config import DebugLogger


@dataclass
class PolicyCriteria:
    criteria_id: str
    description: str
    is_required: bool
    evidence_types: List[str]
    keywords: List[str]


@dataclass
class Policy:
    policy_id: str
    policy_name: str
    policy_version: str
    service_category: str
    cpt_codes: List[str]
    icd_codes: List[str]
    is_covered: bool
    requires_prior_auth: bool
    coverage_percentage: int
    medical_necessity_criteria: List[PolicyCriteria]
    exclusions: List[str]
    limitations: List[str]
    pre_auth_approval_timeline_days: int
    appeal_mechanism: str
    clinical_guideline_reference: str
    raw_data: Dict[str, Any]


class PolicyManager:
    
    def __init__(self):
        self._logger = DebugLogger(component="policy_manager")
        self._policies: Dict[str, Policy] = {}
        self._cpt_to_policies: Dict[str, List[str]] = {}
        self._icd_to_policies: Dict[str, List[str]] = {}
        self._policy_dir = Path(__file__).parent.parent / "data" / "policy_rules"
        self._load_all_policies()
    
    def _load_all_policies(self) -> None:
        
        if not self._policy_dir.exists():
            self._logger.warning(f"Policy directory not found: {self._policy_dir}")
            return
        
        json_files = list(self._policy_dir.glob("*.json"))
        self._logger.info(f"Found {len(json_files)} policy files", directory=str(self._policy_dir))
        
        for json_file in json_files:
            self._load_policy_file(json_file)
        
        self._logger.info(
            "policies loaded",
            total_policies=len(self._policies),
            cpt_mappings=len(self._cpt_to_policies),
            icd_mappings=len(self._icd_to_policies),
        )
        
        # Debug: Show what CPT and ICD codes are loaded
        print(f"\n📋 POLICY MANAGER LOADED:")
        print(f"Total policies: {len(self._policies)}")
        print(f"CPT codes available: {list(self._cpt_to_policies.keys())}")
        print(f"ICD codes available: {list(self._icd_to_policies.keys())}")
        print()
    
    def _load_policy_file(self, file_path: Path) -> None:
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            policies = data.get("policies", [])
            
            for policy_data in policies:
                policy = self._parse_policy(policy_data)
                self._policies[policy.policy_id] = policy
                
                for cpt in policy.cpt_codes:
                    if cpt not in self._cpt_to_policies:
                        self._cpt_to_policies[cpt] = []
                    self._cpt_to_policies[cpt].append(policy.policy_id)
                
                for icd in policy.icd_codes:
                    if icd not in self._icd_to_policies:
                        self._icd_to_policies[icd] = []
                    self._icd_to_policies[icd].append(policy.policy_id)
            
            self._logger.debug(f"loaded {len(policies)} policies from {file_path.name}")
            
        except Exception as e:
            self._logger.error(f"failed to load policy file {file_path.name}", error=str(e))
    
    def _parse_policy(self, data: Dict[str, Any]) -> Policy:
        
        criteria_list = []
        for crit_data in data.get("medical_necessity_criteria", []):
            criteria = PolicyCriteria(
                criteria_id=crit_data.get("criteria_id", ""),
                description=crit_data.get("description", ""),
                is_required=crit_data.get("is_required", False),
                evidence_types=crit_data.get("evidence_types", []),
                keywords=crit_data.get("keywords", []),
            )
            criteria_list.append(criteria)
        
        return Policy(
            policy_id=data.get("policy_id", ""),
            policy_name=data.get("policy_name", ""),
            policy_version=data.get("policy_version", ""),
            service_category=data.get("service_category", ""),
            cpt_codes=data.get("cpt_codes", []),
            icd_codes=data.get("icd_codes", []),
            is_covered=data.get("is_covered", True),
            requires_prior_auth=data.get("requires_prior_auth", False),
            coverage_percentage=data.get("coverage_percentage", 80),
            medical_necessity_criteria=criteria_list,
            exclusions=data.get("exclusions", []),
            limitations=data.get("limitations", []),
            pre_auth_approval_timeline_days=data.get("pre_auth_approval_timeline_days", 5),
            appeal_mechanism=data.get("appeal_mechanism", "Standard appeal process"),
            clinical_guideline_reference=data.get("clinical_guideline_reference", ""),
            raw_data=data,
        )
    
    def find_by_cpt_code(self, cpt_code: str) -> List[Policy]:
        
        policy_ids = self._cpt_to_policies.get(cpt_code, [])
        return [self._policies[pid] for pid in policy_ids if pid in self._policies]
    
    def find_by_icd_code(self, icd_code: str) -> List[Policy]:
        
        policy_ids = self._icd_to_policies.get(icd_code, [])
        return [self._policies[pid] for pid in policy_ids if pid in self._policies]
    
    def find_by_service_category(self, category: str) -> List[Policy]:
        
        return [p for p in self._policies.values() if p.service_category == category]
    
    def get_policy(self, policy_id: str) -> Optional[Policy]:
        
        return self._policies.get(policy_id)
    
    def get_all_policies(self) -> List[Policy]:
        
        return list(self._policies.values())
    
    def find_policies_for_claim(self, cpt_codes: List[str], icd_codes: List[str]) -> List[Policy]:
        
        matched_policies = set()
        
        for cpt in cpt_codes:
            for policy in self.find_by_cpt_code(cpt):
                matched_policies.add(policy.policy_id)
        
        for icd in icd_codes:
            for policy in self.find_by_icd_code(icd):
                matched_policies.add(policy.policy_id)
        
        return [self._policies[pid] for pid in matched_policies if pid in self._policies]
    
    def get_required_criteria(self, policy_id: str) -> List[PolicyCriteria]:
        
        policy = self.get_policy(policy_id)
        if not policy:
            return []
        
        return [c for c in policy.medical_necessity_criteria if c.is_required]
    
    def policy_requires_prior_auth(self, policy_id: str) -> bool:
        
        policy = self.get_policy(policy_id)
        return policy.requires_prior_auth if policy else False
