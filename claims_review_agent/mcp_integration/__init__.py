"""MCP (Model Context Protocol) Package

This package contains:
- MCP Servers: Expose services via MCP protocol
  - policy_db_server: PolicyManager wrapper
  - document_parser_server: DocumentPreprocessor wrapper
  - clinical_guidelines_server: LLMService wrapper

- MCP Client: Manages connections to MCP servers
  - MCPClientManager: Connection and tool call management
  - initialize_mcp_client: FastAPI startup hook
  - shutdown_mcp_client: FastAPI shutdown hook

- Configuration: MCP settings and constants
  - Port numbers, timeouts, script paths
"""

from mcp_integration.client import MCPClientManager, initialize_mcp_client, shutdown_mcp_client

__all__ = [
    "MCPClientManager",
    "initialize_mcp_client",
    "shutdown_mcp_client",
]
