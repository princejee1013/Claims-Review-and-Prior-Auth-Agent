#!/usr/bin/env python
"""Test MCP client with real server subprocess"""
import asyncio
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from mcp_integration.client.mcp_client_v2 import MCPClientV2
from mcp_integration.config import (
    POLICY_DB_SCRIPT,
    DOCUMENT_PARSER_SCRIPT,
    CLINICAL_GUIDELINES_SCRIPT,
    POLICY_DB_PORT,
    DOCUMENT_PARSER_PORT,
    CLINICAL_GUIDELINES_PORT,
)
from config.logging_config import DebugLogger

logger = DebugLogger(component="TestMCPServer", use_stderr=True)


async def test_real_server():
    """Test MCP client with actual running server"""
    logger.info("=" * 60)
    logger.info("TESTING MCP CLIENT WITH REAL SERVER")
    logger.info("=" * 60)
    
    # Define server config
    servers_config = {
        "policy_db": {
            "script": POLICY_DB_SCRIPT,
            "port": POLICY_DB_PORT,
            "process": "existing",
        },
        "document_parser": {
            "script": DOCUMENT_PARSER_SCRIPT,
            "port": DOCUMENT_PARSER_PORT,
            "process": "existing",
        },
        "clinical_guidelines": {
            "script": CLINICAL_GUIDELINES_SCRIPT,
            "port": CLINICAL_GUIDELINES_PORT,
            "process": "existing",
        },
    }
    
    logger.info(f"Servers to test: {list(servers_config.keys())}")
    
    # Initialize MCP client
    mcp_client = MCPClientV2(mcp_servers_config=servers_config)
    
    logger.info("\n[INIT] Initializing MCP client...")
    success = await mcp_client.initialize()
    if not success:
        logger.error("[ERROR] Failed to initialize MCP client")
        return False
    
    logger.info("[OK] MCP client initialized")
    
    # Give servers time to start
    await asyncio.sleep(1)
    
    # Test each server
    logger.info("\n[TEST] Testing policy_db server...")
    logger.info("Calling: policy_db.query_by_cpt(cpt_code='70553')")
    
    result = await mcp_client.call_tool(
        "policy_db",
        "query_by_cpt",
        cpt_code="70553"
    )
    
    if result.get("success"):
        logger.info(f"[OK] Policy DB response: success={result.get('success')}")
        logger.info(f"     Result keys: {list(result.get('result', {}).keys())}")
        test1_pass = True
    else:
        logger.error(f"[ERROR] Policy DB failed: {result.get('error')}")
        test1_pass = False
    
    logger.info("\n[TEST] Testing document_parser server...")
    logger.info("Calling: document_parser.extract_text(...)")
    
    result = await mcp_client.call_tool(
        "document_parser",
        "extract_text",
        file_content="Test claim document",
        filename="test.txt"
    )
    
    if result.get("success"):
        logger.info(f"[OK] Document Parser response: success={result.get('success')}")
        logger.info(f"     Result keys: {list(result.get('result', {}).keys())}")
        test2_pass = True
    else:
        logger.error(f"[ERROR] Document Parser failed: {result.get('error')}")
        test2_pass = False
    
    logger.info("\n[TEST] Testing clinical_guidelines server...")
    logger.info("Calling: clinical_guidelines.evaluate_medical_necessity(...)")
    
    result = await mcp_client.call_tool(
        "clinical_guidelines",
        "evaluate_medical_necessity",
        procedure="MRI Scan",
        diagnosis="Back Pain"
    )
    
    if result.get("success"):
        logger.info(f"[OK] Clinical Guidelines response: success={result.get('success')}")
        logger.info(f"     Result keys: {list(result.get('result', {}).keys())}")
        test3_pass = True
    else:
        logger.error(f"[ERROR] Clinical Guidelines failed: {result.get('error')}")
        test3_pass = False
    
    # Shutdown
    logger.info("\n[SHUTDOWN] Shutting down MCP servers...")
    await mcp_client.shutdown()
    logger.info("[OK] Shutdown complete")
    
    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("TEST SUMMARY")
    logger.info("=" * 60)
    logger.info(f"Policy DB:            {'PASS' if test1_pass else 'FAIL'}")
    logger.info(f"Document Parser:      {'PASS' if test2_pass else 'FAIL'}")
    logger.info(f"Clinical Guidelines:  {'PASS' if test3_pass else 'FAIL'}")
    logger.info("=" * 60)
    
    return test1_pass and test2_pass and test3_pass


async def main():
    try:
        success = await test_real_server()
        return 0 if success else 1
    except Exception as e:
        logger.error(f"[ERROR] Test exception: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
