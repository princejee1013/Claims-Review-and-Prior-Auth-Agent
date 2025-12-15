"""MCP Configuration"""
from pathlib import Path

# Get the absolute path to this config file's directory
_CONFIG_DIR = Path(__file__).parent
_PROJECT_ROOT = _CONFIG_DIR.parent

# MCP Server Ports
POLICY_DB_PORT = 8001
DOCUMENT_PARSER_PORT = 8002
CLINICAL_GUIDELINES_PORT = 8003

# MCP Server Timeouts
SERVER_TIMEOUT = 30
STARTUP_TIMEOUT = 10

# Retry Configuration
RETRY_ATTEMPTS = 3
RETRY_DELAY = 1

# Server Executables - Use absolute paths
POLICY_DB_SCRIPT = str(_CONFIG_DIR / "servers" / "policy_db_server.py")
DOCUMENT_PARSER_SCRIPT = str(_CONFIG_DIR / "servers" / "document_parser_server.py")
CLINICAL_GUIDELINES_SCRIPT = str(_CONFIG_DIR / "servers" / "clinical_guidelines_server.py")

# Transport Configuration
TRANSPORT = "stdio"

# Logging
LOG_MCP_REQUESTS = True
LOG_MCP_RESPONSES = True
