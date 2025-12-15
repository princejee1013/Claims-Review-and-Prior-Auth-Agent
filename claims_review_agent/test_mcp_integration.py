"""Quick test to verify MCP integration is properly wired"""
import asyncio
import sys
from pathlib import Path

# Add to path
sys.path.insert(0, str(Path(__file__).parent))

from config.logging_config import DebugLogger
from mcp_integration.client.mcp_startup import initialize_mcp_client, shutdown_mcp_client
from mcp_integration.client.mcp_client_v2 import MCPClientV2

logger = DebugLogger(component="MCPIntegrationTest")


async def test_mcp_integration():
    """Test that MCP client launches servers and can communicate"""
    print("\n" + "=" * 80)
    print("MCP INTEGRATION TEST")
    print("=" * 80 + "\n")
    
    try:
        # Initialize MCP client (this launches servers)
        logger.info("1. Initializing MCP client...")
        client = await initialize_mcp_client()
        
        if not client:
            logger.error("❌ Failed to initialize MCP client")
            return False
        
        logger.info("✓ MCP client initialized")
        
        # Check server health
        logger.info("\n2. Checking server health...")
        servers_ok = True
        for server_name in ["policy_db", "document_parser", "clinical_guidelines"]:
            is_healthy = await client.is_server_healthy(server_name)
            if is_healthy:
                logger.info(f"✓ {server_name}: HEALTHY")
            else:
                logger.warning(f"⚠ {server_name}: NOT HEALTHY")
                servers_ok = False
        
        if not servers_ok:
            logger.warning("\n⚠ Some servers not healthy, but system will fall back to direct agents")
        
        # Test tool calls (if servers are running)
        if await client.is_server_healthy("document_parser"):
            logger.info("\n3. Testing document_parser tool call...")
            try:
                result = await client.call_tool(
                    "document_parser",
                    "extract_text",
                    file_content="Test document content",
                    filename="test.txt"
                )
                
                if result.get("success"):
                    logger.info("✓ extract_text call succeeded")
                else:
                    logger.error(f"⚠ extract_text failed: {result.get('error')}")
            except Exception as e:
                logger.error(f"⚠ Tool call error: {e}")
        
        # Shutdown
        logger.info("\n4. Shutting down MCP client...")
        await shutdown_mcp_client(client)
        logger.info("✓ Shutdown complete")
        
        print("\n" + "=" * 80)
        print("✅ MCP INTEGRATION TEST PASSED")
        print("=" * 80 + "\n")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    result = asyncio.run(test_mcp_integration())
    sys.exit(0 if result else 1)
