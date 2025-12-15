"""Document Extractor Wrapper - Uses MCP with fallback to direct import"""
from typing import Optional, Any
from core.state import ClaimState
from agents.document_extractor import DocumentExtractorAgent
from config.logging_config import DebugLogger

logger = DebugLogger(component="DocumentExtractorWrapper")


class DocumentExtractorWrapper:
    """
    Wraps DocumentExtractorAgent with MCP fallback.
    
    Tries to use MCP document_parser server first.
    Falls back to direct DocumentExtractorAgent if MCP unavailable.
    """

    def __init__(self, mcp_client: Optional[Any] = None):
        """
        Initialize wrapper
        
        Args:
            mcp_client: MCPClientV2 instance or None
        """
        self.mcp_client = mcp_client
        self.direct_agent = DocumentExtractorAgent()
        self.use_mcp = mcp_client is not None

    async def process(self, state: ClaimState) -> ClaimState:
        """
        Process claim through document extraction with MCP fallback
        
        Args:
            state: Current claim state
            
        Returns:
            Updated claim state
        """
        logger.debug("DocumentExtractor: Starting document extraction")
        
        # Try MCP first if available
        if self.use_mcp:
            try:
                is_healthy = self.mcp_client.is_server_healthy("document_parser")
                if is_healthy:
                    logger.info("DocumentExtractor: Using MCP document_parser server")
                    return await self._process_via_mcp(state)
            except Exception as e:
                logger.warning(f"DocumentExtractor: MCP attempt failed, falling back to direct: {e}")
        
        # Fallback to direct import
        logger.debug("DocumentExtractor: Using direct agent")
        return await self._process_direct(state)

    async def _process_via_mcp(self, state: ClaimState) -> ClaimState:
        """Process using MCP server for text extraction, then fall back to LLM for code extraction"""
        try:
            # Get clinical document from state
            clinical_doc = state.get("raw_clinical_document", "")
            
            if not clinical_doc:
                logger.warning("DocumentExtractor: No clinical document found")
                return await self._process_direct(state)
            
            # Call MCP server to extract text (preprocessing)
            result = await self.mcp_client.call_tool(
                "document_parser",
                "extract_text",
                file_content=clinical_doc,
                filename="clinical_document.txt"
            )
            
            if not result.get("success"):
                logger.warning(f"DocumentExtractor: MCP extraction failed: {result.get('error')}")
                return await self._process_direct(state)
            
            # MCP text extraction worked, but parse_claim doesn't extract procedure/diagnosis codes
            # So we fall back to the direct LLM-based agent for actual medical code extraction
            logger.debug("DocumentExtractor: MCP text extraction succeeded, using direct agent for code extraction")
            return await self._process_direct(state)
        
        except Exception as e:
            logger.error(f"DocumentExtractor: MCP processing failed: {e}")
            logger.debug("DocumentExtractor: Falling back to direct agent")
            return await self._process_direct(state)

    async def _process_direct(self, state: ClaimState) -> ClaimState:
        """Process using direct agent (fallback)"""
        try:
            return self.direct_agent.process(state)
        except Exception as e:
            logger.error(f"DocumentExtractor: Direct processing also failed: {e}")
            # Set failed state
            state["processing_status"] = "failed"
            state["error_message"] = f"Document extraction failed: {str(e)}"
            return state
