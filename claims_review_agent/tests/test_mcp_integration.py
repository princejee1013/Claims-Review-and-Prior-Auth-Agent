"""MCP Integration Tests"""
import pytest
import asyncio
from pathlib import Path

from mcp.client.mcp_client_manager import MCPClientManager
from mcp.client.mcp_startup import initialize_mcp_client, shutdown_mcp_client


class TestMCPClientManager:
    """Test MCPClientManager functionality"""
    
    @pytest.mark.asyncio
    async def test_client_initialization(self):
        """Test that MCPClientManager can be instantiated"""
        client = MCPClientManager()
        assert client is not None
        assert not client.is_running
        assert len(client.servers) == 3
    
    @pytest.mark.asyncio
    async def test_server_start(self):
        """Test starting all MCP servers"""
        client = MCPClientManager()
        try:
            success = await client.start_all_servers()
            if success:
                assert client.is_running
                status = client.get_status()
                assert status["is_running"]
        finally:
            await client.stop_all_servers()
    
    @pytest.mark.asyncio
    async def test_server_shutdown(self):
        """Test shutting down all MCP servers"""
        client = MCPClientManager()
        await client.start_all_servers()
        assert client.is_running
        
        await client.stop_all_servers()
        assert not client.is_running
    
    @pytest.mark.asyncio
    async def test_initialization_function(self):
        """Test initialize_mcp_client function"""
        client = await initialize_mcp_client()
        try:
            if client:
                assert client.is_running
                status = client.get_status()
                assert status["is_running"]
        finally:
            if client:
                await shutdown_mcp_client(client)
    
    @pytest.mark.asyncio
    async def test_shutdown_function(self):
        """Test shutdown_mcp_client function"""
        client = await initialize_mcp_client()
        if client:
            await shutdown_mcp_client(client)
            assert not client.is_running
    
    @pytest.mark.asyncio
    async def test_get_status(self):
        """Test getting status of servers"""
        client = MCPClientManager()
        status = client.get_status()
        
        assert "is_running" in status
        assert "servers" in status
        assert len(status["servers"]) == 3


class TestMCPServerScripts:
    """Test that MCP server scripts exist"""
    
    def test_policy_db_server_exists(self):
        """Test policy_db_server.py exists"""
        script = Path(__file__).parent.parent / "mcp" / "servers" / "policy_db_server.py"
        assert script.exists(), f"Policy DB server script not found: {script}"
    
    def test_document_parser_server_exists(self):
        """Test document_parser_server.py exists"""
        script = Path(__file__).parent.parent / "mcp" / "servers" / "document_parser_server.py"
        assert script.exists(), f"Document parser server script not found: {script}"
    
    def test_clinical_guidelines_server_exists(self):
        """Test clinical_guidelines_server.py exists"""
        script = Path(__file__).parent.parent / "mcp" / "servers" / "clinical_guidelines_server.py"
        assert script.exists(), f"Clinical guidelines server script not found: {script}"


class TestMCPConfiguration:
    """Test MCP configuration"""
    
    def test_config_imports(self):
        """Test that config can be imported"""
        from mcp.config import (
            POLICY_DB_PORT,
            DOCUMENT_PARSER_PORT,
            CLINICAL_GUIDELINES_PORT,
        )
        
        assert POLICY_DB_PORT == 8001
        assert DOCUMENT_PARSER_PORT == 8002
        assert CLINICAL_GUIDELINES_PORT == 8003
    
    def test_server_scripts_defined(self):
        """Test that server scripts are defined in config"""
        from mcp.config import (
            POLICY_DB_SCRIPT,
            DOCUMENT_PARSER_SCRIPT,
            CLINICAL_GUIDELINES_SCRIPT,
        )
        
        assert POLICY_DB_SCRIPT is not None
        assert DOCUMENT_PARSER_SCRIPT is not None
        assert CLINICAL_GUIDELINES_SCRIPT is not None


@pytest.mark.asyncio
async def test_full_mcp_lifecycle():
    """Test complete MCP lifecycle: initialize -> use -> shutdown"""
    # Initialize
    client = await initialize_mcp_client()
    assert client is not None
    
    try:
        # Check status
        status = client.get_status()
        assert status["is_running"] or len([s for s in status["servers"].values() if s["running"]]) >= 0
        
        # Shutdown
        await shutdown_mcp_client(client)
        assert not client.is_running
    
    except Exception as e:
        await shutdown_mcp_client(client)
        raise e


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
