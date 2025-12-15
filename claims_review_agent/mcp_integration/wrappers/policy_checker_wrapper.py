"""Policy Checker Wrapper - Uses MCP with fallback to direct import"""
from typing import Optional, Any
from core.state import ClaimState
from agents.policy_checker import PolicyCheckerAgent
from config.logging_config import DebugLogger

logger = DebugLogger(component="PolicyCheckerWrapper")


class PolicyCheckerWrapper:
    """
    Wraps PolicyCheckerAgent with MCP fallback.
    
    Tries to use MCP policy_db server first.
    Falls back to direct PolicyCheckerAgent if MCP unavailable.
    """

    def __init__(self, mcp_client: Optional[Any] = None):
        """
        Initialize wrapper
        
        Args:
            mcp_client: MCPClientV2 instance or None
        """
        self.mcp_client = mcp_client
        self.direct_agent = PolicyCheckerAgent()
        self.use_mcp = mcp_client is not None

    async def process(self, state: ClaimState) -> ClaimState:
        """
        Process claim through policy checking with MCP fallback
        
        Args:
            state: Current claim state
            
        Returns:
            Updated claim state
        """
        logger.debug("PolicyChecker: Starting policy check")
        
        # Try MCP first if available
        if self.use_mcp:
            try:
                is_healthy = self.mcp_client.is_server_healthy("policy_db")
                if is_healthy:
                    logger.info("PolicyChecker: Using MCP policy_db server")
                    return await self._process_via_mcp(state)
            except Exception as e:
                logger.warning(f"PolicyChecker: MCP attempt failed, falling back to direct: {e}")
        
        # Fallback to direct import
        logger.debug("PolicyChecker: Using direct agent")
        return await self._process_direct(state)

    async def _process_via_mcp(self, state: ClaimState) -> ClaimState:
        """Process using MCP server"""
        try:
            # Extract CPT and ICD codes from state
            cpt_codes = state.get("extraction", {}).get("procedure_codes", [])
            icd_codes = state.get("extraction", {}).get("diagnosis_codes", [])
            
            if not cpt_codes and not icd_codes:
                # No codes to check - fall back to direct agent
                return await self._process_direct(state)
            
            # Call MCP server for each code
            all_matches = []
            
            # Query by CPT codes
            for cpt_code in cpt_codes:
                result = await self.mcp_client.call_tool(
                    "policy_db",
                    "query_by_cpt",
                    cpt_code=cpt_code
                )
                
                if result.get("success"):
                    policies = result.get("result", {}).get("policies", [])
                    all_matches.extend(policies)
                    logger.debug(f"Found {len(policies)} policies for CPT {cpt_code}")
            
            # Query by ICD codes
            for icd_code in icd_codes:
                result = await self.mcp_client.call_tool(
                    "policy_db",
                    "query_by_icd",
                    icd_code=icd_code
                )
                
                if result.get("success"):
                    policies = result.get("result", {}).get("policies", [])
                    all_matches.extend(policies)
                    logger.debug(f"Found {len(policies)} policies for ICD {icd_code}")
            
            # Update state with results
            state["policy"] = {
                "matching_policies": all_matches,
                "policy_count": len(all_matches),
                "source": "mcp"
            }
            
            logger.info(f"PolicyChecker: MCP found {len(all_matches)} matching policies")
            return state
        
        except Exception as e:
            logger.error(f"PolicyChecker: MCP processing failed: {e}")
            logger.debug("PolicyChecker: Falling back to direct agent")
            return await self._process_direct(state)

    async def _process_direct(self, state: ClaimState) -> ClaimState:
        """Process using direct agent (fallback)"""
        try:
            return self.direct_agent.process(state)
        except Exception as e:
            logger.error(f"PolicyChecker: Direct processing also failed: {e}")
            # Set failed state
            state["processing_status"] = "failed"
            state["error_message"] = f"Policy checking failed: {str(e)}"
            return state
