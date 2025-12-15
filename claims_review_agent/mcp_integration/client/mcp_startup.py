"""MCP Startup Helper - Initialize MCP client during FastAPI startup"""
import asyncio
import sys
from pathlib import Path
from typing import Dict, Optional, Any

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

logger = DebugLogger(component="MCPStartup")


async def _detect_mcp_servers() -> Dict[str, Dict[str, Any]]:
    """
    Prepare MCP server configuration
    
    Returns:
        Dictionary with server info configured to launch on startup
    """
    servers_config = {
        "policy_db": {
            "script": POLICY_DB_SCRIPT,
            "port": POLICY_DB_PORT,
            "process": "existing",  # Will be replaced with actual process in initialize()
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
    
    for server_name, server_info in servers_config.items():
        try:
            script_path = server_info["script"]
            
            # Verify script exists
            if not Path(script_path).exists():
                logger.warning(f"Server script not found: {script_path}, MCP {server_name} will be unavailable")
                server_info["process"] = None
                continue
            
            logger.debug(f"Server script available: {server_name}")
            
        except Exception as e:
            logger.error(f"Error checking MCP server {server_name}: {e}")
            server_info["process"] = None
    
    return servers_config


async def initialize_mcp_client() -> Optional[MCPClientV2]:
    """
    Initialize MCP client and launch server subprocesses
    
    Returns:
        MCPClientV2 instance if successful, None if failed
    
    This is called during FastAPI lifespan startup.
    """
    try:
        logger.info("Initializing MCP client...")
        
        # Prepare server configuration
        logger.debug("Preparing MCP servers...")
        servers_config = await _detect_mcp_servers()
        
        # Create client with server configuration
        client = MCPClientV2(mcp_servers_config=servers_config)
        
        # Initialize will launch all servers
        await client.initialize()
        
        # Log status of each server
        available_count = 0
        for server_name in ["policy_db", "document_parser", "clinical_guidelines"]:
            if client.is_server_healthy(server_name):
                logger.info(f"[OK] MCP server launched: {server_name}")
                available_count += 1
            else:
                logger.warning(f"⚠ MCP server not available: {server_name}")
        
        if available_count > 0:
            logger.info(f"[OK] MCP client initialized with {available_count} server(s)")
        else:
            logger.warning("⚠ No MCP servers available - using direct agent fallback")
        
        return client
    
    except Exception as e:
        logger.error(f"Failed to initialize MCP client: {e}")
        return None


async def shutdown_mcp_client(client: Optional[MCPClientV2]) -> None:
    """
    Shutdown MCP client and stop all servers
    
    Args:
        client: MCPClientV2 instance to shutdown
    
    This is called during FastAPI lifespan shutdown.
    """
    if client is None:
        return
    
    try:
        logger.info("Shutting down MCP client...")
        await client.shutdown()
        logger.info("[OK] MCP client shutdown complete")
    except Exception as e:
        logger.error(f"Error during MCP shutdown: {e}")

