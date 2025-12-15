#!/usr/bin/env python
"""Test script to verify MCP response parsing fix and LangSmith integration"""
import asyncio
import json
import subprocess
import sys
import time
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from mcp_integration.client.mcp_client_v2 import MCPClientV2
from config.settings import get_settings
from config.logging_config import DebugLogger

logger = DebugLogger(component="TestLangSmith", use_stderr=True)


async def test_mcp_response_parsing():
    """Test that MCP client can properly parse Content-Length responses"""
    logger.info("Testing MCP response parsing with Content-Length framing...")
    
    # Initialize MCP client
    settings = get_settings()
    mcp_client = MCPClientV2(mcp_servers_config=settings.mcp.servers)
    
    success = await mcp_client.initialize()
    if not success:
        logger.error("Failed to initialize MCP client")
        return False
    
    # Test policy_db server
    logger.info("Testing policy_db server...")
    result = await mcp_client.call_tool(
        "policy_db",
        "query_by_cpt",
        cpt_code="70553"
    )
    
    if result.get("success"):
        logger.info(f"[OK] policy_db test passed: {result}")
    else:
        logger.error(f"[FAIL] policy_db test failed: {result}")
        return False
    
    # Test document_parser server
    logger.info("Testing document_parser server...")
    result = await mcp_client.call_tool(
        "document_parser",
        "extract_text",
        file_content="Test patient document",
        filename="test.txt"
    )
    
    if result.get("success"):
        logger.info(f"[OK] document_parser test passed")
    else:
        logger.error(f"[FAIL] document_parser test failed: {result}")
        return False
    
    # Test clinical_guidelines server
    logger.info("Testing clinical_guidelines server...")
    result = await mcp_client.call_tool(
        "clinical_guidelines",
        "evaluate_medical_necessity",
        procedure="MRI Scan",
        diagnosis="Back Pain"
    )
    
    if result.get("success"):
        logger.info(f"[OK] clinical_guidelines test passed")
    else:
        logger.error(f"[FAIL] clinical_guidelines test failed: {result}")
        return False
    
    await mcp_client.shutdown()
    return True


def test_langsmith_config():
    """Verify LangSmith configuration"""
    logger.info("Testing LangSmith configuration...")
    
    import os
    
    tracing_enabled = os.getenv("LANGCHAIN_TRACING_V2") == "true"
    api_key_set = bool(os.getenv("LANGCHAIN_API_KEY"))
    project_name = os.getenv("LANGCHAIN_PROJECT", "claims-review-agent")
    
    logger.info(f"LANGCHAIN_TRACING_V2: {tracing_enabled}")
    logger.info(f"LANGCHAIN_API_KEY: {'***set***' if api_key_set else 'NOT SET'}")
    logger.info(f"LANGCHAIN_PROJECT: {project_name}")
    
    if not api_key_set:
        logger.warning("LangSmith API key not set - traces will not be sent to dashboard")
    
    return True


async def main():
    """Run all tests"""
    logger.info("=" * 60)
    logger.info("LANGSMITH INTEGRATION TEST SUITE")
    logger.info("=" * 60)
    
    # Test config
    test_langsmith_config()
    logger.info("")
    
    # Test MCP parsing
    try:
        if await test_mcp_response_parsing():
            logger.info("")
            logger.info("[OK] All MCP tests passed!")
            logger.info("")
            logger.info("Next steps:")
            logger.info("1. Start the API: uvicorn api.main:app --reload")
            logger.info("2. Make a request to http://localhost:8000/v1/prior-auth")
            logger.info("3. View traces at https://smith.langchain.com")
            return 0
        else:
            logger.error("MCP tests failed")
            return 1
    except Exception as e:
        logger.error(f"Test error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
