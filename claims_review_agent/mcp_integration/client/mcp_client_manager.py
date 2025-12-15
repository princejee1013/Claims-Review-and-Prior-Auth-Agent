"""MCP Client Manager - Manages connections to MCP servers"""
import asyncio
from typing import Dict, Optional, Any

from config.logging_config import DebugLogger
from mcp_integration.client.mcp_client_v2 import MCPClientV2

logger = DebugLogger(component="MCPClientManager")


class MCPClientManager:
    """Manages MCP connections using MCPClientV2"""

    def __init__(self, mcp_client: Optional[MCPClientV2] = None):
        """Initialize with an MCPClientV2 instance"""
        self.client = mcp_client
        self.available = mcp_client is not None

    async def call_tool(
        self,
        server_name: str,
        tool_name: str,
        **params
    ) -> Dict[str, Any]:
        """
        Call a tool on an MCP server
        
        Args:
            server_name: Name of the server
            tool_name: Name of the tool
            **params: Tool parameters
            
        Returns:
            Result or error response
        """
        if not self.available or not self.client:
            return {
                "success": False,
                "error": "MCP client not available"
            }
        
        return await self.client.call_tool(server_name, tool_name, **params)

    async def is_server_healthy(self, server_name: str) -> bool:
        """Check if a server is healthy"""
        if not self.available or not self.client:
            return False
        
        return self.client.is_server_healthy(server_name)
