"""Tests for MCP Client Wrapper."""

import pytest
import json
from unittest.mock import Mock, patch, AsyncMock, MagicMock

from mcp.client.mcp_client_wrapper import (
    MCPClientWrapper,
    MCPToolConfig,
    MCPServerConnection,
)


class TestMCPToolConfig:
    """Tests for MCPToolConfig."""
    
    def test_tool_config_initialization(self):
        """Test MCPToolConfig initialization."""
        config = MCPToolConfig(
            server_name="test-server",
            tool_name="test-tool",
            description="Test tool description",
            required_params=["param1", "param2"]
        )
        
        assert config.server_name == "test-server"
        assert config.tool_name == "test-tool"
        assert config.description == "Test tool description"
        assert config.required_params == ["param1", "param2"]

    def test_tool_config_default_params(self):
        """Test MCPToolConfig with default parameters."""
        config = MCPToolConfig(
            server_name="test-server",
            tool_name="test-tool"
        )
        
        assert config.server_name == "test-server"
        assert config.tool_name == "test-tool"
        assert config.description == ""
        assert config.required_params == []


class TestMCPServerConnection:
    """Tests for MCPServerConnection."""
    
    def test_server_connection_initialization(self):
        """Test MCPServerConnection initialization."""
        connection = MCPServerConnection(
            server_name="test-server",
            command="python",
            args=["test_server.py"]
        )
        
        assert connection.server_name == "test-server"
        assert connection.command == "python"
        assert connection.args == ["test_server.py"]
        assert connection.session is None
        assert connection.transport is None

    def test_server_connection_default_args(self):
        """Test MCPServerConnection with default args."""
        connection = MCPServerConnection(
            server_name="test-server",
            command="python"
        )
        
        assert connection.args == []


class TestMCPClientWrapper:
    """Tests for MCPClientWrapper."""
    
    def test_client_initialization(self):
        """Test MCPClientWrapper initialization."""
        client = MCPClientWrapper()
        
        assert client.servers == {}
        assert client.tool_registry == {}

    def test_register_server(self):
        """Test server registration."""
        client = MCPClientWrapper()
        
        client.register_server(
            server_name="test-server",
            command="python",
            args=["test_server.py"]
        )
        
        assert "test-server" in client.servers
        server = client.servers["test-server"]
        assert server.server_name == "test-server"
        assert server.command == "python"
        assert server.args == ["test_server.py"]

    def test_register_multiple_servers(self):
        """Test registering multiple servers."""
        client = MCPClientWrapper()
        
        client.register_server("server1", "python", ["server1.py"])
        client.register_server("server2", "python", ["server2.py"])
        client.register_server("server3", "python", ["server3.py"])
        
        assert len(client.servers) == 3
        assert "server1" in client.servers
        assert "server2" in client.servers
        assert "server3" in client.servers

    def test_register_tool(self):
        """Test tool registration."""
        client = MCPClientWrapper()
        
        client.register_tool(
            server_name="test-server",
            tool_name="test-tool",
            description="Test tool",
            required_params=["param1"]
        )
        
        tool_key = "test-server:test-tool"
        assert tool_key in client.tool_registry
        config = client.tool_registry[tool_key]
        assert config.server_name == "test-server"
        assert config.tool_name == "test-tool"
        assert config.description == "Test tool"
        assert config.required_params == ["param1"]

    def test_register_multiple_tools(self):
        """Test registering multiple tools."""
        client = MCPClientWrapper()
        
        client.register_tool("server1", "tool1", required_params=["p1"])
        client.register_tool("server1", "tool2", required_params=["p2"])
        client.register_tool("server2", "tool1", required_params=["p1"])
        
        assert len(client.tool_registry) == 3
        assert "server1:tool1" in client.tool_registry
        assert "server1:tool2" in client.tool_registry
        assert "server2:tool1" in client.tool_registry

    def test_call_policy_lookup_method(self):
        """Test convenience method for policy lookup."""
        client = MCPClientWrapper()
        
        # Just verify the method exists and is callable
        assert hasattr(client, 'call_policy_lookup')
        assert callable(client.call_policy_lookup)

    def test_call_check_coverage_method(self):
        """Test convenience method for coverage check."""
        client = MCPClientWrapper()
        
        assert hasattr(client, 'call_check_coverage')
        assert callable(client.call_check_coverage)

    def test_call_get_guidelines_method(self):
        """Test convenience method for getting guidelines."""
        client = MCPClientWrapper()
        
        assert hasattr(client, 'call_get_guidelines')
        assert callable(client.call_get_guidelines)

    def test_call_extract_patient_info_method(self):
        """Test convenience method for extracting patient info."""
        client = MCPClientWrapper()
        
        assert hasattr(client, 'call_extract_patient_info')
        assert callable(client.call_extract_patient_info)

    def test_call_extract_diagnoses_method(self):
        """Test convenience method for extracting diagnoses."""
        client = MCPClientWrapper()
        
        assert hasattr(client, 'call_extract_diagnoses')
        assert callable(client.call_extract_diagnoses)

    def test_call_extract_procedures_method(self):
        """Test convenience method for extracting procedures."""
        client = MCPClientWrapper()
        
        assert hasattr(client, 'call_extract_procedures')
        assert callable(client.call_extract_procedures)

    def test_call_parse_clinical_notes_method(self):
        """Test convenience method for parsing clinical notes."""
        client = MCPClientWrapper()
        
        assert hasattr(client, 'call_parse_clinical_notes')
        assert callable(client.call_parse_clinical_notes)

    def test_call_validate_codes_method(self):
        """Test convenience method for validating codes."""
        client = MCPClientWrapper()
        
        assert hasattr(client, 'call_validate_codes')
        assert callable(client.call_validate_codes)

    def test_context_manager_support(self):
        """Test context manager support."""
        client = MCPClientWrapper()
        
        assert hasattr(client, '__enter__')
        assert hasattr(client, '__exit__')
        assert callable(client.__enter__)
        assert callable(client.__exit__)


class TestMCPClientWrapperIntegration:
    """Integration tests for MCPClientWrapper."""
    
    def test_policy_db_server_registration(self):
        """Test registering policy DB server with tools."""
        client = MCPClientWrapper()
        
        client.register_server("policy-db-server", "python", ["policy_db_server.py"])
        client.register_tool("policy-db-server", "lookup_policy", required_params=["policy_code"])
        client.register_tool("policy-db-server", "check_coverage", required_params=["procedure_code"])
        client.register_tool("policy-db-server", "get_criteria", required_params=["policy_code"])
        client.register_tool("policy-db-server", "search_policies", required_params=["query"])
        
        assert "policy-db-server" in client.servers
        assert "policy-db-server:lookup_policy" in client.tool_registry
        assert "policy-db-server:check_coverage" in client.tool_registry
        assert "policy-db-server:get_criteria" in client.tool_registry
        assert "policy-db-server:search_policies" in client.tool_registry

    def test_clinical_guidelines_server_registration(self):
        """Test registering clinical guidelines server with tools."""
        client = MCPClientWrapper()
        
        client.register_server("clinical-guidelines-server", "python", ["clinical_guidelines_server.py"])
        client.register_tool("clinical-guidelines-server", "get_guidelines")
        client.register_tool("clinical-guidelines-server", "check_medical_necessity")
        client.register_tool("clinical-guidelines-server", "get_alternatives")
        client.register_tool("clinical-guidelines-server", "check_contraindications")
        
        assert "clinical-guidelines-server" in client.servers
        assert "clinical-guidelines-server:get_guidelines" in client.tool_registry
        assert "clinical-guidelines-server:check_medical_necessity" in client.tool_registry

    def test_document_parser_server_registration(self):
        """Test registering document parser server with tools."""
        client = MCPClientWrapper()
        
        client.register_server("document-parser-server", "python", ["document_parser_server.py"])
        client.register_tool("document-parser-server", "extract_patient_info")
        client.register_tool("document-parser-server", "extract_diagnoses")
        client.register_tool("document-parser-server", "extract_procedures")
        client.register_tool("document-parser-server", "parse_clinical_notes")
        client.register_tool("document-parser-server", "validate_codes")
        
        assert "document-parser-server" in client.servers
        assert "document-parser-server:extract_patient_info" in client.tool_registry
        assert "document-parser-server:extract_diagnoses" in client.tool_registry
