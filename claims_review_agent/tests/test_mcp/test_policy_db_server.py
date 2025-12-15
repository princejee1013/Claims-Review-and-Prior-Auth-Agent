"""Tests for MCP Policy DB Server."""

import json
import pytest
from unittest.mock import Mock, patch, AsyncMock

from mcp.servers.policy_db_server import PolicyDBServer


@pytest.fixture
def policy_server():
    """Create a policy DB server instance for testing."""
    return PolicyDBServer(skip_server=True)


class TestPolicyDBServer:
    """Tests for PolicyDBServer."""
    
    def test_initialization(self, policy_server):
        """Test server initialization."""
        assert policy_server.name == "policy-db-server"
        assert policy_server.policy_manager is not None

    def test_get_tools(self, policy_server):
        """Test getting available tools."""
        tools = policy_server.get_tools()
        
        assert len(tools) == 4
        tool_names = [tool.get("name") if isinstance(tool, dict) else tool.name for tool in tools]
        assert "lookup_policy" in tool_names
        assert "check_coverage" in tool_names
        assert "get_criteria" in tool_names
        assert "search_policies" in tool_names

    def test_lookup_policy_tool_exists(self, policy_server):
        """Test lookup_policy tool exists."""
        tools = policy_server.get_tools()
        tool_names = [tool.get("name") if isinstance(tool, dict) else tool.name for tool in tools]
        assert "lookup_policy" in tool_names

    def test_check_coverage_tool_exists(self, policy_server):
        """Test check_coverage tool exists."""
        tools = policy_server.get_tools()
        tool_names = [tool.get("name") if isinstance(tool, dict) else tool.name for tool in tools]
        assert "check_coverage" in tool_names

    def test_get_criteria_tool_exists(self, policy_server):
        """Test get_criteria tool exists."""
        tools = policy_server.get_tools()
        tool_names = [tool.get("name") if isinstance(tool, dict) else tool.name for tool in tools]
        assert "get_criteria" in tool_names

    def test_search_policies_tool_exists(self, policy_server):
        """Test search_policies tool exists."""
        tools = policy_server.get_tools()
        tool_names = [tool.get("name") if isinstance(tool, dict) else tool.name for tool in tools]
        assert "search_policies" in tool_names


class TestPolicyDBServerIntegration:
    """Integration tests for PolicyDBServer."""
    
    def test_tools_count(self, policy_server):
        """Test correct number of tools."""
        tools = policy_server.get_tools()
        assert len(tools) == 4

    def test_policy_manager_initialized(self, policy_server):
        """Test policy manager is initialized."""
        assert policy_server.policy_manager is not None

    def test_server_name_correct(self, policy_server):
        """Test server has correct name."""
        assert policy_server.name == "policy-db-server"

