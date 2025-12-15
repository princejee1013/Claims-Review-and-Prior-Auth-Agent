"""LangGraph workflow visualization - for IDE extension compatibility"""
from langgraph.graph import StateGraph, START, END

from core.state import ClaimState
from agents.document_extractor import DocumentExtractorAgent
from agents.policy_checker import PolicyCheckerAgent
from agents.clinical_evaluator import ClinicalEvaluatorAgent
from agents.recommender import RecommenderAgent


def create_visualization_graph():
    """Create a simple graph for visualization purposes only.
    
    This is a read-only version for IDE visualization.
    Production code uses create_claim_processing_graph() from workflow.py
    """
    
    # Initialize agents (direct, no MCP for visualization)
    document_extractor = DocumentExtractorAgent()
    policy_checker = PolicyCheckerAgent()
    clinical_evaluator = ClinicalEvaluatorAgent()
    recommender = RecommenderAgent()
    
    # Create graph
    graph = StateGraph(ClaimState)
    
    # Define nodes
    def node_document_extractor(state: ClaimState) -> ClaimState:
        """Process document extraction."""
        return document_extractor.process(state)
    
    def node_policy_checker(state: ClaimState) -> ClaimState:
        """Check matching policies."""
        return policy_checker.process(state)
    
    def node_clinical_evaluator(state: ClaimState) -> ClaimState:
        """Evaluate medical necessity."""
        return clinical_evaluator.process(state)
    
    def node_recommender(state: ClaimState) -> ClaimState:
        """Make authorization recommendation."""
        return recommender.process(state)
    
    def node_output_formatter(state: ClaimState) -> ClaimState:
        """Format final output."""
        state["should_terminate"] = True
        state["processing_status"] = "completed"
        return state
    
    def node_error_handler(state: ClaimState) -> ClaimState:
        """Handle processing errors."""
        state["should_terminate"] = True
        state["processing_status"] = "failed"
        return state
    
    # Add nodes to graph
    graph.add_node("document_extractor", node_document_extractor)
    graph.add_node("policy_checker", node_policy_checker)
    graph.add_node("clinical_evaluator", node_clinical_evaluator)
    graph.add_node("recommender", node_recommender)
    graph.add_node("output_formatter", node_output_formatter)
    graph.add_node("error_handler", node_error_handler)
    
    # Define edges with conditional routing
    graph.add_edge(START, "document_extractor")
    
    # Document extractor routes to policy checker or error handler
    def route_after_extraction(state: ClaimState) -> str:
        if state.get("processing_status") == "failed":
            return "error_handler"
        return "policy_checker"
    
    graph.add_conditional_edges(
        "document_extractor",
        route_after_extraction,
        {"policy_checker": "policy_checker", "error_handler": "error_handler"}
    )
    
    # Policy checker routes to clinical evaluator or error handler
    def route_after_policy_check(state: ClaimState) -> str:
        if state.get("processing_status") == "failed":
            return "error_handler"
        return "clinical_evaluator"
    
    graph.add_conditional_edges(
        "policy_checker",
        route_after_policy_check,
        {"clinical_evaluator": "clinical_evaluator", "error_handler": "error_handler"}
    )
    
    # Clinical evaluator routes to recommender or error handler
    def route_after_clinical_eval(state: ClaimState) -> str:
        if state.get("processing_status") == "failed":
            return "error_handler"
        return "recommender"
    
    graph.add_conditional_edges(
        "clinical_evaluator",
        route_after_clinical_eval,
        {"recommender": "recommender", "error_handler": "error_handler"}
    )
    
    # Recommender routes to output formatter or error handler
    def route_after_recommendation(state: ClaimState) -> str:
        if state.get("processing_status") == "failed":
            return "error_handler"
        return "output_formatter"
    
    graph.add_conditional_edges(
        "recommender",
        route_after_recommendation,
        {"output_formatter": "output_formatter", "error_handler": "error_handler"}
    )
    
    # Terminal edges
    graph.add_edge("output_formatter", END)
    graph.add_edge("error_handler", END)
    
    return graph.compile()


# This is the graph that the visualizer will detect and display
graph = create_visualization_graph()
