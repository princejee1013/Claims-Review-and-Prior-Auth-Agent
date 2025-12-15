"""Tests for MCP Document Parser Server."""

import pytest
from unittest.mock import Mock, patch, AsyncMock

from mcp.servers.document_parser_server import DocumentParserServer


@pytest.fixture
def parser_server():
    """Create a document parser server instance for testing."""
    return DocumentParserServer(skip_server=True)


class TestDocumentParserServer:
    """Tests for DocumentParserServer."""
    
    def test_initialization(self, parser_server):
        """Test server initialization."""
        assert parser_server.name == "document-parser-server"
        assert parser_server.document_preprocessor is not None

    def test_get_tools(self, parser_server):
        """Test getting available tools."""
        tools = parser_server.get_tools()
        
        assert len(tools) == 5
        tool_names = [tool.get("name") if isinstance(tool, dict) else tool.name for tool in tools]
        assert "extract_patient_info" in tool_names
        assert "extract_diagnoses" in tool_names
        assert "extract_procedures" in tool_names
        assert "parse_clinical_notes" in tool_names
        assert "validate_codes" in tool_names

    def test_extract_patient_info_tool_exists(self, parser_server):
        """Test extract_patient_info tool exists."""
        tools = parser_server.get_tools()
        tool_names = [tool.get("name") if isinstance(tool, dict) else tool.name for tool in tools]
        assert "extract_patient_info" in tool_names

    def test_extract_diagnoses_tool_exists(self, parser_server):
        """Test extract_diagnoses tool exists."""
        tools = parser_server.get_tools()
        tool_names = [tool.get("name") if isinstance(tool, dict) else tool.name for tool in tools]
        assert "extract_diagnoses" in tool_names

    def test_extract_procedures_tool_exists(self, parser_server):
        """Test extract_procedures tool exists."""
        tools = parser_server.get_tools()
        tool_names = [tool.get("name") if isinstance(tool, dict) else tool.name for tool in tools]
        assert "extract_procedures" in tool_names

    def test_parse_clinical_notes_tool_exists(self, parser_server):
        """Test parse_clinical_notes tool exists."""
        tools = parser_server.get_tools()
        tool_names = [tool.get("name") if isinstance(tool, dict) else tool.name for tool in tools]
        assert "parse_clinical_notes" in tool_names

    def test_validate_codes_tool_exists(self, parser_server):
        """Test validate_codes tool exists."""
        tools = parser_server.get_tools()
        tool_names = [tool.get("name") if isinstance(tool, dict) else tool.name for tool in tools]
        assert "validate_codes" in tool_names


class TestDocumentParserServerIntegration:
    """Integration tests for DocumentParserServer."""
    
    def test_tools_count(self, parser_server):
        """Test correct number of tools."""
        tools = parser_server.get_tools()
        assert len(tools) == 5

    def test_document_preprocessor_initialized(self, parser_server):
        """Test document preprocessor is initialized."""
        assert parser_server.document_preprocessor is not None

    def test_server_name_correct(self, parser_server):
        """Test server has correct name."""
        assert parser_server.name == "document-parser-server"

