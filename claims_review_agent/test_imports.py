#!/usr/bin/env python
"""Test basic imports."""

import sys
import os

# Ensure project root is in path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

print("Testing imports...")
print(f"Project root: {project_root}")
print(f"Python path: {sys.path[0]}\n")

try:
    print("1. Testing config import...")
    from config.settings import get_settings
    print("   ✓ config.settings.get_settings")
    
    print("2. Testing config initialization...")
    settings = get_settings()
    print(f"   ✓ Settings loaded: {settings.name} v{settings.version}")
    print(f"   ✓ API will run on {settings.api.host}:{settings.api.port}")
    
    print("\n3. Testing core imports...")
    from core.state import ClaimState, create_initial_state
    print("   ✓ core.state")
    
    print("\n4. Testing models import...")
    from models.request_models import PriorAuthRequest
    from models.response_models import PriorAuthResponse
    print("   ✓ models")
    
    print("\n5. Testing security imports...")
    from security.input_guard import InputGuard
    print("   ✓ security.input_guard")
    
    print("\n6. Testing agents import...")
    from agents.base_agent import BaseAgent
    from agents.document_extractor import DocumentExtractorAgent
    print("   ✓ agents")
    
    print("\n7. Testing services import...")
    from services.llm_service import LLMService
    from services.policy_manager import PolicyManager
    print("   ✓ services")
    
    print("\n8. Testing graph import...")
    from graph.workflow import create_claim_processing_graph
    print("   ✓ graph.workflow")
    
    print("\n✅ All imports successful!\n")

except Exception as e:
    print(f"\n❌ Import failed: {e}\n")
    import traceback
    traceback.print_exc()
    sys.exit(1)
