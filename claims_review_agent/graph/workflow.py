"""LangGraph workflow for claim authorization processing."""
from typing import Optional, Any
from langgraph.graph import StateGraph, START, END

from core.state import ClaimState, create_initial_state
from agents.recommender import RecommenderAgent
from mcp_integration.wrappers import (
    PolicyCheckerWrapper,
    DocumentExtractorWrapper,
    ClinicalEvaluatorWrapper,
)


def create_claim_processing_graph(mcp_client: Optional[Any] = None):
    """Create the LangGraph StateGraph for claim processing.
    
    Processes claims through a multi-agent workflow.
    Uses MCP servers when available, falls back to direct agents.
    
    Args:
        mcp_client: Optional MCPClientV2 instance for server communication
    """
    
    # Initialize wrappers with MCP client (they handle fallback internally)
    document_extractor = DocumentExtractorWrapper(mcp_client)
    policy_checker = PolicyCheckerWrapper(mcp_client)
    clinical_evaluator = ClinicalEvaluatorWrapper(mcp_client)
    recommender = RecommenderAgent()
    
    # Create graph
    graph = StateGraph(ClaimState)
    
    # Define nodes - each agent is a node (async for MCP wrappers)
    async def node_document_extractor(state: ClaimState) -> ClaimState:
        """Process document extraction."""
        return await document_extractor.process(state)
    
    async def node_policy_checker(state: ClaimState) -> ClaimState:
        """Check matching policies."""
        return await policy_checker.process(state)
    
    async def node_clinical_evaluator(state: ClaimState) -> ClaimState:
        """Evaluate medical necessity."""
        return await clinical_evaluator.process(state)
    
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
    # Entry point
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



def get_visualization_graph():
    """
    Get a parameterless graph for visualization purposes.
    
    Used by LangGraph Visualizer extension and LangSmith.
    Returns a graph instance that can be visualized without parameters.
    
    Returns:
        CompiledGraph: LangGraph compiled graph with MCP client set to None
    """
    return create_claim_processing_graph(mcp_client=None)


def create_batch_processing_graph():
    """Create a graph for processing multiple claims in batch."""
    graph = StateGraph(ClaimState)
    
    # Map claim IDs to processing tasks
    def process_claim(claim_id: str) -> ClaimState:
        """Process a single claim."""
        claim_graph = create_claim_processing_graph()
        initial_state = create_initial_state(
            request_id=f"REQ-{claim_id}",
            claim_id=claim_id,
            transaction_id=f"TXN-{claim_id}"
        )
        return claim_graph.invoke(initial_state)
    
    return None  # Batch processing handled by API layer
