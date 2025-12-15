#!/usr/bin/env python
"""Quick test of API endpoint"""
import httpx
import json

print("[TEST] Sending request to http://localhost:8000/v1/prior-auth")

claim = {
    "claim_id": "E2E-TEST-001",
    "patient_name": "Jane Smith",
    "requested_procedure": "MRI Brain",
    "diagnosis_codes": ["G89.29"],
    "procedure_codes": ["70553"],
    "clinical_document": "Patient with chronic headaches. MRI necessary to rule out structural abnormalities."
}

try:
    response = httpx.post("http://localhost:8000/v1/prior-auth", json=claim, timeout=30)
    print(f"\n[STATUS] {response.status_code}\n")
    
    if response.status_code == 200:
        result = response.json()
        print(json.dumps(result, indent=2))
        print("\n[SUCCESS] End-to-end MCP workflow test PASSED!")
    else:
        print(f"[ERROR] Response:\n{response.text}")
        
except Exception as e:
    print(f"[ERROR] {type(e).__name__}: {e}")
