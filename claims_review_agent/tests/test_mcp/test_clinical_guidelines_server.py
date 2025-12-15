"""Tests for MCP Clinical Guidelines Server."""

import pytest
from unittest.mock import Mock, patch, AsyncMock

from mcp.servers.clinical_guidelines_server import ClinicalGuidelinesServer


@pytest.fixture
def guidelines_server():
    """Create a clinical guidelines server instance for testing."""
    return ClinicalGuidelinesServer(skip_server=True)


class TestClinicalGuidelinesServer:
    """Tests for ClinicalGuidelinesServer."""
    
    def test_initialization(self, guidelines_server):
        """Test server initialization."""
        assert guidelines_server.name == "clinical-guidelines-server"
        assert guidelines_server.guidelines is not None

    def test_guidelines_structure(self, guidelines_server):
        """Test that guidelines are properly structured."""
        guidelines = guidelines_server.guidelines
        
        # Check that guidelines are loaded
        assert len(guidelines) > 0
        assert "orthopedic" in guidelines
        assert "cardiology" in guidelines

    def test_orthopedic_guidelines_complete(self, guidelines_server):
        """Test orthopedic guidelines are complete."""
        ortho = guidelines_server.guidelines["orthopedic"]
        
        assert "mri_knee" in ortho
        assert "shoulder_arthroscopy" in ortho
        
        for procedure, guideline in ortho.items():
            assert "indication" in guideline
            assert "requirements" in guideline
            assert "contraindications" in guideline
            assert "alternatives" in guideline

    def test_cardiology_guidelines_complete(self, guidelines_server):
        """Test cardiology guidelines are complete."""
        cardio = guidelines_server.guidelines["cardiology"]
        
        assert "stress_test" in cardio
        assert "echocardiogram" in cardio
        
        for procedure, guideline in cardio.items():
            assert "indication" in guideline
            assert "requirements" in guideline
            assert "contraindications" in guideline
            assert "alternatives" in guideline

    def test_get_tools(self, guidelines_server):
        """Test getting available tools."""
        tools = guidelines_server.get_tools()
        
        assert len(tools) == 4
        tool_names = [tool.get("name") if isinstance(tool, dict) else tool.name for tool in tools]
        assert "get_guidelines" in tool_names
        assert "check_medical_necessity" in tool_names
        assert "get_alternatives" in tool_names
        assert "check_contraindications" in tool_names

    def test_get_guidelines_tool_exists(self, guidelines_server):
        """Test get_guidelines tool exists."""
        tools = guidelines_server.get_tools()
        tool_names = [tool.get("name") if isinstance(tool, dict) else tool.name for tool in tools]
        assert "get_guidelines" in tool_names

    def test_check_medical_necessity_tool_exists(self, guidelines_server):
        """Test check_medical_necessity tool exists."""
        tools = guidelines_server.get_tools()
        tool_names = [tool.get("name") if isinstance(tool, dict) else tool.name for tool in tools]
        assert "check_medical_necessity" in tool_names

    def test_get_alternatives_tool_exists(self, guidelines_server):
        """Test get_alternatives tool exists."""
        tools = guidelines_server.get_tools()
        tool_names = [tool.get("name") if isinstance(tool, dict) else tool.name for tool in tools]
        assert "get_alternatives" in tool_names

    def test_check_contraindications_tool_exists(self, guidelines_server):
        """Test check_contraindications tool exists."""
        tools = guidelines_server.get_tools()
        tool_names = [tool.get("name") if isinstance(tool, dict) else tool.name for tool in tools]
        assert "check_contraindications" in tool_names


class TestClinicalGuidelinesServerIntegration:
    """Integration tests for ClinicalGuidelinesServer."""
    
    def test_tools_count(self, guidelines_server):
        """Test correct number of tools."""
        tools = guidelines_server.get_tools()
        assert len(tools) == 4

    def test_server_name_correct(self, guidelines_server):
        """Test server has correct name."""
        assert guidelines_server.name == "clinical-guidelines-server"

    def test_mri_knee_requirements(self, guidelines_server):
        """Test MRI knee requirements."""
        guideline = guidelines_server.guidelines["orthopedic"]["mri_knee"]
        
        assert len(guideline["requirements"]) > 0
        assert len(guideline["alternatives"]) > 0
        assert len(guideline["contraindications"]) > 0

    def test_stress_test_requirements(self, guidelines_server):
        """Test stress test requirements."""
        guideline = guidelines_server.guidelines["cardiology"]["stress_test"]
        
        assert len(guideline["requirements"]) > 0
        assert len(guideline["contraindications"]) > 0
        assert len(guideline["alternatives"]) > 0

