#!/usr/bin/env python
"""Test the full workflow with debugging."""

import sys
import json
from agents.document_extractor import DocumentExtractorAgent
from agents.policy_checker import PolicyCheckerAgent
from agents.clinical_evaluator import ClinicalEvaluatorAgent
from agents.recommender import RecommenderAgent
from core.state import ClaimState

# Sample clinical document
clinical_doc = """
PRIOR AUTHORIZATION REQUEST

PATIENT INFORMATION
Patient Name: Robert James Anderson
Member ID: MEM789456123
DOB: 05/21/1975

DIAGNOSIS INFORMATION
Primary ICD-10 Code: M17.11 - Primary osteoarthritis, right knee
Secondary ICD-10 Code: E11.65 - Type 2 diabetes mellitus

PROCEDURE INFORMATION
Procedure Name: Total Knee Arthroplasty (TKA) - Right Knee
CPT Code: 27447

CLINICAL NOTES
Mr. Anderson is a 49-year-old male with a 5-year history of progressive right 
knee pain. He has undergone extensive conservative management:
- Physical Therapy: 12 weeks with minimal improvement
- Medications: Ibuprofen, Meloxicam - partial relief only
- Injections: 2 corticosteroid injections, hyaluronic acid series - no benefit
- Assistive Devices: Currently uses a cane

PHYSICAL EXAMINATION
- Moderate varus deformity of right knee
- Range of motion: Flexion 95 degrees (limited), Extension -10 degrees
- Joint line tenderness medially

IMAGING RESULTS
- Kellgren-Lawrence Grade 4 osteoarthritis
- Complete loss of medial joint space with bone-on-bone contact
- Subchondral sclerosis and osteophyte formation

CLINICAL SUMMARY
Mr. Anderson meets all criteria for total knee arthroplasty. He has failed
comprehensive conservative management, has severe radiographic disease (K-L Grade 4),
and experiences significant functional limitation.
"""

print("="*80)
print("TESTING WORKFLOW")
print("="*80)

# Initialize state
state = ClaimState()
state["raw_clinical_document"] = clinical_doc
state["claim_id"] = "TEST-CLAIM-001"

# Step 1: Document Extractor
print("\n1️⃣  DOCUMENT EXTRACTOR")
print("-"*80)
extractor = DocumentExtractorAgent()
state = extractor.process(state)
print(f"Extraction complete. Keys: {list(state.get('extraction', {}).keys())}")
print(f"Procedures: {[p.get('code') for p in state.get('extraction', {}).get('procedures', [])]}")
print(f"Diagnoses: {[d.get('code') for d in state.get('extraction', {}).get('diagnoses', [])]}")

# Step 2: Policy Checker
print("\n2️⃣  POLICY CHECKER")
print("-"*80)
checker = PolicyCheckerAgent()
state = checker.process(state)
print(f"Policy check complete.")
policy_matches = state.get("policy_matches", [])
print(f"Policy matches type: {type(policy_matches)}")
print(f"Policy matches length: {len(policy_matches)}")
if policy_matches:
    for pm in policy_matches:
        print(f"  - {type(pm).__name__}: {pm}")

# Step 3: Clinical Evaluator
print("\n3️⃣  CLINICAL EVALUATOR")
print("-"*80)
evaluator = ClinicalEvaluatorAgent()
state = evaluator.process(state)
clinical_eval = state.get("clinical_evaluation", {})
print(f"Clinical evaluation complete.")
print(f"Is medically necessary: {clinical_eval.get('is_medically_necessary')}")
print(f"Confidence: {clinical_eval.get('confidence_score')}")

# Step 4: Recommender
print("\n4️⃣  RECOMMENDER")
print("-"*80)
recommender = RecommenderAgent()
state = recommender.process(state)
recommendation = state.get("recommendation", {})
print(f"Recommendation complete.")
print(f"Decision: {recommendation.get('decision')}")
print(f"Confidence: {recommendation.get('confidence_score')}")
print(f"Reasoning: {recommendation.get('reasoning')[:200]}...")

print("\n" + "="*80)
print("✅ TEST COMPLETE")
print("="*80)
