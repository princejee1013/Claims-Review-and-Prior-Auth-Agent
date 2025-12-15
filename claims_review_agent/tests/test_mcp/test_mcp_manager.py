"""Tests for MCP Manager."""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock, MagicMock

from mcp.mcp_manager import (
    MCPServerManager,
    get_mcp_manager,
    initialize_mcp_servers,
)


@pytest.fixture
def test_project_root():
    """Get test project root."""
    return Path(__file__).parent.parent.parent


class TestMCPServerManager:
    """Tests for MCPServerManager."""
    
    def test_initialization(self, test_project_root):
        """Test MCPServerManager initialization."""
        manager = MCPServerManager(test_project_root)
        
        assert manager.project_root == test_project_root
        assert manager.mcp_client is not None
        assert manager.server_processes == {}
        assert manager.is_running is False

    def test_configure_servers(self, test_project_root):
        """Test server configuration."""
        manager = MCPServerManager(test_project_root)
        manager.configure_servers()
        
        assert "policy-db-server" in manager.mcp_client.servers
        assert "clinical-guidelines-server" in manager.mcp_client.servers
        assert "document-parser-server" in manager.mcp_client.servers

    def test_register_tools(self, test_project_root):
        """Test tool registration."""
        manager = MCPServerManager(test_project_root)
        manager.configure_servers()
        manager.register_tools()
        
        # Policy DB tools
        assert "policy-db-server:lookup_policy" in manager.mcp_client.tool_registry
        assert "policy-db-server:check_coverage" in manager.mcp_client.tool_registry
        assert "policy-db-server:get_criteria" in manager.mcp_client.tool_registry
        assert "policy-db-server:search_policies" in manager.mcp_client.tool_registry
        
        # Clinical Guidelines tools
        assert "clinical-guidelines-server:get_guidelines" in manager.mcp_client.tool_registry
        assert "clinical-guidelines-server:check_medical_necessity" in manager.mcp_client.tool_registry
        assert "clinical-guidelines-server:get_alternatives" in manager.mcp_client.tool_registry
        assert "clinical-guidelines-server:check_contraindications" in manager.mcp_client.tool_registry
        
        # Document Parser tools
        assert "document-parser-server:extract_patient_info" in manager.mcp_client.tool_registry
        assert "document-parser-server:extract_diagnoses" in manager.mcp_client.tool_registry
        assert "document-parser-server:extract_procedures" in manager.mcp_client.tool_registry
        assert "document-parser-server:parse_clinical_notes" in manager.mcp_client.tool_registry
        assert "document-parser-server:validate_codes" in manager.mcp_client.tool_registry

    def test_get_client_not_running(self, test_project_root):
        """Test get_client raises error when not running."""
        manager = MCPServerManager(test_project_root)
        
        with pytest.raises(RuntimeError):
            manager.get_client()

    def test_initialization_default_project_root(self):
        """Test MCPServerManager with default project root."""
        manager = MCPServerManager()
        
        assert manager.project_root is not None
        assert manager.project_root.exists()

    @pytest.mark.asyncio
    async def test_stop_not_running(self, test_project_root):
        """Test stopping when not running."""
        manager = MCPServerManager(test_project_root)
        
        # Should not raise error
        await manager.stop()
        assert manager.is_running is False


class TestMCPServerManagerGlobal:
    """Tests for global MCP manager functions."""
    
    def test_get_mcp_manager_singleton(self):
        """Test that get_mcp_manager returns singleton."""
        manager1 = get_mcp_manager()
        manager2 = get_mcp_manager()
        
        assert manager1 is manager2

    def test_get_mcp_manager_with_project_root(self):
        """Test get_mcp_manager with project root."""
        test_path = Path(__file__).parent.parent.parent
        manager = get_mcp_manager(test_path)
        
        assert manager.project_root == test_path


class TestMCPServerManagerIntegration:
    """Integration tests for MCPServerManager."""
    
    def test_policy_db_server_configuration(self, test_project_root):
        """Test policy DB server configuration."""
        manager = MCPServerManager(test_project_root)
        manager.configure_servers()
        
        server = manager.mcp_client.servers["policy-db-server"]
        assert server.server_name == "policy-db-server"
        assert server.command is not None
        assert len(server.args) > 0

    def test_clinical_guidelines_server_configuration(self, test_project_root):
        """Test clinical guidelines server configuration."""
        manager = MCPServerManager(test_project_root)
        manager.configure_servers()
        
        server = manager.mcp_client.servers["clinical-guidelines-server"]
        assert server.server_name == "clinical-guidelines-server"
        assert server.command is not None
        assert len(server.args) > 0

    def test_document_parser_server_configuration(self, test_project_root):
        """Test document parser server configuration."""
        manager = MCPServerManager(test_project_root)
        manager.configure_servers()
        
        server = manager.mcp_client.servers["document-parser-server"]
        assert server.server_name == "document-parser-server"
        assert server.command is not None
        assert len(server.args) > 0

    def test_tool_registration_completeness(self, test_project_root):
        """Test that all tools are registered."""
        manager = MCPServerManager(test_project_root)
        manager.configure_servers()
        manager.register_tools()
        
        # Should have at least 13 tools (4 + 4 + 5)
        assert len(manager.mcp_client.tool_registry) >= 13

    def test_server_paths_valid(self, test_project_root):
        """Test that server script paths are valid."""
        manager = MCPServerManager(test_project_root)
        manager.configure_servers()
        
        for server_name, server in manager.mcp_client.servers.items():
            # Check that command is python
            assert "python" in server.command or "python3" in server.command
            # Check that args contain a path
            assert len(server.args) > 0
