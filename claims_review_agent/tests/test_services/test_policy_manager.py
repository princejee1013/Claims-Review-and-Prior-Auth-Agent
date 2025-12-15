"""Tests for policy manager service."""
import pytest
from services.policy_manager import PolicyManager


class TestPolicyManager:
    
    def setup_method(self):
        self.manager = PolicyManager()
    
    def test_policies_loaded(self):
        policies = self.manager.get_all_policies()
        assert len(policies) > 0
    
    def test_find_by_cpt_code(self):
        policies = self.manager.find_by_cpt_code("27447")
        assert len(policies) > 0
        assert any(p.policy_name == "Total Knee Arthroplasty" for p in policies)
    
    def test_find_by_icd_code(self):
        policies = self.manager.find_by_icd_code("M17.11")
        assert len(policies) > 0
    
    def test_find_by_service_category(self):
        policies = self.manager.find_by_service_category("surgical_procedure")
        assert len(policies) > 0
    
    def test_get_policy(self):
        policy = self.manager.get_policy("ORTHO-001")
        assert policy is not None
        assert policy.policy_name == "Total Knee Arthroplasty"
        assert policy.requires_prior_auth is True
    
    def test_policy_requires_prior_auth(self):
        assert self.manager.policy_requires_prior_auth("ORTHO-001") is True
        assert self.manager.policy_requires_prior_auth("SPECIALTY-001") is False
    
    def test_required_criteria(self):
        criteria = self.manager.get_required_criteria("ORTHO-001")
        assert len(criteria) > 0
        assert all(c.is_required for c in criteria)
    
    def test_find_policies_for_claim(self):
        cpt_codes = ["27447"]
        icd_codes = ["M17.11"]
        policies = self.manager.find_policies_for_claim(cpt_codes, icd_codes)
        assert len(policies) > 0
        assert any(p.policy_id == "ORTHO-001" for p in policies)
    
    def test_policy_coverage_percentage(self):
        policy = self.manager.get_policy("ORTHO-001")
        assert policy.coverage_percentage == 80
    
    def test_imaging_policy_exists(self):
        policy = self.manager.get_policy("IMAGING-001")
        assert policy is not None
        assert policy.service_category == "diagnostic_imaging"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
