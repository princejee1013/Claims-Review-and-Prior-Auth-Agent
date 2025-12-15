"""Clinical Evaluator Wrapper - Uses MCP with fallback to direct import"""
from typing import Optional, Any
from core.state import ClaimState
from agents.clinical_evaluator import ClinicalEvaluatorAgent
from config.logging_config import DebugLogger

logger = DebugLogger(component="ClinicalEvaluatorWrapper")


class ClinicalEvaluatorWrapper:
    """
    Wraps ClinicalEvaluatorAgent with MCP fallback.
    
    Tries to use MCP clinical_guidelines server first.
    Falls back to direct ClinicalEvaluatorAgent if MCP unavailable.
    """

    def __init__(self, mcp_client: Optional[Any] = None):
        """
        Initialize wrapper
        
        Args:
            mcp_client: MCPClientV2 instance or None
        """
        self.mcp_client = mcp_client
        self.direct_agent = ClinicalEvaluatorAgent()
        self.use_mcp = mcp_client is not None

    async def process(self, state: ClaimState) -> ClaimState:
        """
        Process claim through clinical evaluation with MCP fallback
        
        Args:
            state: Current claim state
            
        Returns:
            Updated claim state
        """
        logger.debug("ClinicalEvaluator: Starting clinical evaluation")
        
        # Try MCP first if available
        if self.use_mcp:
            try:
                is_healthy = self.mcp_client.is_server_healthy("clinical_guidelines")
                if is_healthy:
                    logger.info("ClinicalEvaluator: Using MCP clinical_guidelines server")
                    return await self._process_via_mcp(state)
            except Exception as e:
                logger.warning(f"ClinicalEvaluator: MCP attempt failed, falling back to direct: {e}")
        
        # Fallback to direct import
        logger.debug("ClinicalEvaluator: Using direct agent")
        return await self._process_direct(state)

    async def _process_via_mcp(self, state: ClaimState) -> ClaimState:
        """Process using MCP server"""
        try:
            # Get extracted information from state
            extraction = state.get("extraction", {})
            diagnosis_codes = extraction.get("diagnosis_codes", [])
            procedure_codes = extraction.get("procedure_codes", [])
            clinical_doc = state.get("raw_clinical_document", "")
            
            if not diagnosis_codes or not procedure_codes:
                # Missing codes - fall back to direct agent
                return await self._process_direct(state)
            
            # Evaluate medical necessity for each diagnosis/procedure combo
            evaluation_results = []
            
            for proc_code in procedure_codes:
                for diag_code in diagnosis_codes:
                    result = await self.mcp_client.call_tool(
                        "clinical_guidelines",
                        "evaluate_medical_necessity",
                        procedure=proc_code,  # Match function parameter name
                        diagnosis=diag_code   # Match function parameter name
                    )
                    
                    if result.get("success"):
                        eval_result = result.get("result", {})
                        evaluation_results.append({
                            "procedure_code": proc_code,
                            "diagnosis_code": diag_code,
                            "is_necessary": eval_result.get("confidence", 0) > 50,  # Convert from response format
                            "confidence": eval_result.get("confidence", 0),
                            "reasoning": eval_result.get("assessment", "")
                        })
                        logger.debug(f"Medical necessity evaluated for {proc_code}/{diag_code}")
            
            if not evaluation_results:
                logger.warning("ClinicalEvaluator: No evaluation results from MCP")
                return await self._process_direct(state)
            
            # Update state with evaluation results
            overall_necessary = all(r.get("is_necessary") for r in evaluation_results)
            avg_confidence = sum(r.get("confidence", 0) for r in evaluation_results) / len(evaluation_results)
            
            state["clinical"] = {
                "is_medically_necessary": overall_necessary,
                "confidence_score": avg_confidence,
                "evaluations": evaluation_results,
                "source": "mcp"
            }
            
            logger.info(f"ClinicalEvaluator: MCP evaluation completed (necessary: {overall_necessary}, confidence: {avg_confidence:.2f})")
            return state
        
        except Exception as e:
            logger.error(f"ClinicalEvaluator: MCP processing failed: {e}")
            logger.debug("ClinicalEvaluator: Falling back to direct agent")
            return await self._process_direct(state)

    async def _process_direct(self, state: ClaimState) -> ClaimState:
        """Process using direct agent (fallback)"""
        try:
            return self.direct_agent.process(state)
        except Exception as e:
            logger.error(f"ClinicalEvaluator: Direct processing also failed: {e}")
            # Set failed state
            state["processing_status"] = "failed"
            state["error_message"] = f"Clinical evaluation failed: {str(e)}"
            return state
