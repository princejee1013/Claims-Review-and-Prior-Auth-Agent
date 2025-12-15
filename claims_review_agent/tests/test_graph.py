"""Tests for LangGraph workflow."""
import pytest
from unittest.mock import patch, MagicMock

from graph.workflow import create_claim_processing_graph
from core.state import create_initial_state


class TestClaimProcessingGraph:
    
    def setup_method(self):
        self.initial_state = create_initial_state(
            request_id="REQ-001",
            claim_id="CLM-001",
            transaction_id="TXN-001",
            clinical_document="""
            Patient: John Smith, MEM123
            Diagnosis: M17.11 (OA right knee)
            Procedure: 27447 (Total knee arthroplasty)
            Provider: Dr. Smith, NPI 1234567890
            Clinical: Severe OA with failed conservative treatment
            """
        )
    
    @patch("agents.document_extractor.LLMService")
    @patch("agents.clinical_evaluator.LLMService")
    @patch("agents.recommender.LLMService")
    def test_graph_creation(self, mock_rec_llm, mock_clin_llm, mock_doc_llm):
        """Test that graph is created successfully."""
        graph = create_claim_processing_graph()
        assert graph is not None
    
    @patch("agents.document_extractor.LLMService")
    @patch("agents.clinical_evaluator.LLMService")
    @patch("agents.recommender.LLMService")
    def test_graph_has_all_nodes(self, mock_rec_llm, mock_clin_llm, mock_doc_llm):
        """Test that graph contains all expected nodes."""
        graph = create_claim_processing_graph()
        
        # Check node names
        expected_nodes = [
            "document_extractor",
            "policy_checker",
            "clinical_evaluator",
            "recommender",
            "output_formatter",
            "error_handler"
        ]
        
        # Get node names from compiled graph
        node_names = list(graph.nodes.keys())
        for node in expected_nodes:
            assert node in node_names, f"Missing node: {node}"
    
    @patch("agents.document_extractor.LLMService")
    @patch("agents.clinical_evaluator.LLMService")
    @patch("agents.recommender.LLMService")
    def test_graph_nodes_accessible(self, mock_rec_llm, mock_clin_llm, mock_doc_llm):
        """Test that all graph nodes are accessible."""
        graph = create_claim_processing_graph()
        
        # Verify node structure - compiled graph has nodes dict
        assert hasattr(graph, 'nodes'), "Graph should have nodes attribute"
        node_names = list(graph.nodes.keys())
        
        expected_nodes = [
            "document_extractor",
            "policy_checker",
            "clinical_evaluator",
            "recommender",
            "output_formatter",
            "error_handler"
        ]
        
        for node in expected_nodes:
            assert node in node_names, f"Missing node: {node}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
