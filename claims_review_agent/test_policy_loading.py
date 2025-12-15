#!/usr/bin/env python
"""Quick test to verify policies are loading correctly."""

from services.policy_manager import PolicyManager

print("Testing PolicyManager initialization...\n")

pm = PolicyManager()

print(f"\nTotal policies loaded: {len(pm.get_all_policies())}")

# List all policies
for policy in pm.get_all_policies():
    print(f"\n{policy.policy_id}: {policy.policy_name}")
    print(f"  CPT codes: {policy.cpt_codes}")
    print(f"  ICD codes: {policy.icd_codes}")

# Test specific lookups
print("\n" + "="*60)
print("TESTING CPT CODE LOOKUPS:")
print("="*60)

cpt_to_test = "27447"
print(f"\nLooking up CPT: {cpt_to_test}")
policies = pm.find_by_cpt_code(cpt_to_test)
print(f"Found {len(policies)} policies:")
for p in policies:
    print(f"  - {p.policy_id}: {p.policy_name}")

# Test ICD lookups
print("\n" + "="*60)
print("TESTING ICD CODE LOOKUPS:")
print("="*60)

icd_to_test = "M17.11"
print(f"\nLooking up ICD: {icd_to_test}")
policies = pm.find_by_icd_code(icd_to_test)
print(f"Found {len(policies)} policies:")
for p in policies:
    print(f"  - {p.policy_id}: {p.policy_name}")

# Test combined lookup
print("\n" + "="*60)
print("TESTING COMBINED LOOKUP:")
print("="*60)

policies = pm.find_policies_for_claim(["27447"], ["M17.11"])
print(f"\nLooking up CPT 27447 + ICD M17.11")
print(f"Found {len(policies)} policies:")
for p in policies:
    print(f"  - {p.policy_id}: {p.policy_name}")

print("\n✅ Policy loading test complete!")
