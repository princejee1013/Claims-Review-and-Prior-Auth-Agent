#!/usr/bin/env python
"""
Test script to verify MCP server communication
Starts API and sends test request
"""

import subprocess
import time
import requests
import sys

def test_mcp_communication():
    """Test MCP servers are communicating correctly"""
    
    print("=" * 60)
    print("MCP Server Communication Test")
    print("=" * 60)
    
    # Start API server
    print("\n1. Starting FastAPI server...")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "api.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=r"d:\Lanchain-Project\Claims Review and Prior Auth Agent\claims_review_agent",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    
    # Wait for API to start
    time.sleep(5)
    
    print("✓ API server started")
    print("\n2. Sending test claim request...")
    
    # Send test request
    payload = {
        "claim_id": "TEST-MCP-001",
        "patient_name": "John Doe",
        "requested_procedure": "MRI Scan",
        "diagnosis_codes": ["M79.3"],
        "procedure_codes": ["70553"],
        "clinical_document": "Patient has persistent back pain lasting 3 months",
    }
    
    try:
        response = requests.post(
            "http://localhost:8000/v1/prior-auth",
            json=payload,
            timeout=30
        )
        
        print(f"✓ Response received (Status: {response.status_code})")
        
        if response.status_code == 200:
            data = response.json()
            print("\n3. Results:")
            print(f"   - Claim ID: {data.get('claim_id')}")
            print(f"   - Recommendation: {data.get('recommendation')}")
            print(f"   - Status: {data.get('processing_status')}")
            print("\n✓ MCP COMMUNICATION SUCCESSFUL!")
            return True
        else:
            print(f"✗ Error: {response.text}")
            return False
            
    except Exception as e:
        print(f"✗ Error: {e}")
        return False
    finally:
        # Stop API server
        proc.terminate()
        proc.wait(timeout=5)

if __name__ == "__main__":
    success = test_mcp_communication()
    sys.exit(0 if success else 1)
