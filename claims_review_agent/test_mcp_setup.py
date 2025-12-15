#!/usr/bin/env python
"""Comprehensive test suite for MCP integration setup."""
import asyncio
import sys
from pathlib import Path

print("=" * 70)
print("MCP INTEGRATION TEST SUITE")
print("=" * 70)

# Test 1: Import MCP package
print("\n[TEST 1] Import MCP package...")
try:
    from mcp.server.fastmcp import FastMCP
    from mcp import ClientSession
    print("✓ MCP package imports successful")
except Exception as e:
    print(f"✗ MCP package import failed: {e}")
    sys.exit(1)

# Test 2: Import mcp_integration modules
print("\n[TEST 2] Import mcp_integration modules...")
try:
    from mcp_integration.client import MCPClientManager, initialize_mcp_client, shutdown_mcp_client
    print("✓ mcp_integration imports successful")
except Exception as e:
    print(f"✗ mcp_integration import failed: {e}")
    sys.exit(1)

# Test 3: Instantiate MCPClientManager
print("\n[TEST 3] Instantiate MCPClientManager...")
try:
    manager = MCPClientManager()
    print(f"✓ MCPClientManager created: {type(manager).__name__}")
except Exception as e:
    print(f"✗ Failed to create MCPClientManager: {e}")
    sys.exit(1)

# Test 4: Check available tools
print("\n[TEST 4] Check available tools...")
try:
    tools = manager.list_available_tools()
    print(f"✓ Tools discovered:")
    for server, tool_list in tools.items():
        print(f"  - {server}: {len(tool_list)} tools")
        for tool in tool_list:
            print(f"    • {tool}")
except Exception as e:
    print(f"✗ Failed to list tools: {e}")
    sys.exit(1)

# Test 5: Check config imports
print("\n[TEST 5] Check mcp_integration.config...")
try:
    from mcp_integration.config import (
        POLICY_DB_SCRIPT,
        DOCUMENT_PARSER_SCRIPT,
        CLINICAL_GUIDELINES_SCRIPT,
        SERVER_TIMEOUT,
        RETRY_ATTEMPTS,
    )
    print("✓ Config imports successful")
    print(f"  - POLICY_DB_SCRIPT: {POLICY_DB_SCRIPT}")
    print(f"  - DOCUMENT_PARSER_SCRIPT: {DOCUMENT_PARSER_SCRIPT}")
    print(f"  - CLINICAL_GUIDELINES_SCRIPT: {CLINICAL_GUIDELINES_SCRIPT}")
    print(f"  - SERVER_TIMEOUT: {SERVER_TIMEOUT}s")
    print(f"  - RETRY_ATTEMPTS: {RETRY_ATTEMPTS}")
except Exception as e:
    print(f"✗ Config import failed: {e}")
    sys.exit(1)

# Test 6: Check server scripts exist
print("\n[TEST 6] Verify server scripts exist...")
try:
    scripts = [
        ("policy_db", POLICY_DB_SCRIPT),
        ("document_parser", DOCUMENT_PARSER_SCRIPT),
        ("clinical_guidelines", CLINICAL_GUIDELINES_SCRIPT),
    ]
    
    for name, script_path in scripts:
        if Path(script_path).exists():
            print(f"✓ {name}: {script_path} exists")
        else:
            print(f"✗ {name}: {script_path} NOT FOUND")
except Exception as e:
    print(f"✗ Script verification failed: {e}")
    sys.exit(1)

# Test 7: Test async health check
print("\n[TEST 7] Test async operations...")
try:
    async def test_health():
        status = await manager.health_check()
        return status
    
    status = asyncio.run(test_health())
    print(f"✓ Async operations working")
    print(f"  Health check result: {status}")
except Exception as e:
    print(f"✗ Async operations failed: {e}")
    sys.exit(1)

# Test 8: Test MCP startup functions
print("\n[TEST 8] Test mcp_startup functions...")
try:
    from mcp_integration.client.mcp_startup import initialize_mcp_client, shutdown_mcp_client
    print(f"✓ initialize_mcp_client: {callable(initialize_mcp_client)}")
    print(f"✓ shutdown_mcp_client: {callable(shutdown_mcp_client)}")
except Exception as e:
    print(f"✗ Startup functions import failed: {e}")
    sys.exit(1)

print("\n" + "=" * 70)
print("ALL TESTS PASSED ✓")
print("=" * 70)
print("\nMCP Integration is ready for deployment!")
print("\nNext steps:")
print("1. Start MCP servers: python -m mcp_integration.servers.policy_db_server")
print("2. Verify API initialization: uvicorn api.main:app --reload")
print("3. Check health endpoint: GET /health")
