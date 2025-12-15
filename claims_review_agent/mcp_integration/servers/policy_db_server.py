"""MCP Server for Policy Database - Wraps PolicyManager"""
import sys
import logging
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# Redirect all logging to stderr to keep stdout clean for MCP protocol
logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format='[%(levelname)s] %(name)s: %(message)s'
)

from mcp.server.fastmcp import FastMCP
from services.policy_manager import PolicyManager
from config.logging_config import DebugLogger

# Initialize FastMCP server
mcp = FastMCP("PolicyDBServer")
logger = DebugLogger(component="PolicyDBServer", use_stderr=True)

# Initialize PolicyManager
try:
    policy_manager = PolicyManager()
    logger.info("PolicyManager initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize PolicyManager: {e}")
    policy_manager = None


@mcp.tool()
def query_by_cpt(cpt_code: str) -> dict:
    """Find policies by CPT code"""
    try:
        if policy_manager is None:
            return {"success": False, "error": "PolicyManager not initialized"}
        
        policies = policy_manager.query_by_cpt(cpt_code)
        logger.info(f"CPT query for {cpt_code} returned {len(policies)} policies")
        
        return {
            "success": True,
            "cpt_code": cpt_code,
            "count": len(policies),
            "policies": [
                {
                    "policy_id": p.policy_id,
                    "policy_name": p.policy_name,
                    "is_covered": p.is_covered,
                    "requires_prior_auth": p.requires_prior_auth,
                    "coverage_percentage": p.coverage_percentage,
                }
                for p in policies
            ]
        }
    except Exception as e:
        logger.error(f"Error querying CPT {cpt_code}: {e}")
        return {"success": False, "error": str(e), "cpt_code": cpt_code}


@mcp.tool()
def query_by_icd(icd_code: str) -> dict:
    """Find policies by ICD code"""
    try:
        if policy_manager is None:
            return {"success": False, "error": "PolicyManager not initialized"}
        
        policies = policy_manager.query_by_icd(icd_code)
        logger.info(f"ICD query for {icd_code} returned {len(policies)} policies")
        
        return {
            "success": True,
            "icd_code": icd_code,
            "count": len(policies),
            "policies": [
                {
                    "policy_id": p.policy_id,
                    "policy_name": p.policy_name,
                    "is_covered": p.is_covered,
                    "requires_prior_auth": p.requires_prior_auth,
                    "coverage_percentage": p.coverage_percentage,
                }
                for p in policies
            ]
        }
    except Exception as e:
        logger.error(f"Error querying ICD {icd_code}: {e}")
        return {"success": False, "error": str(e), "icd_code": icd_code}


@mcp.tool()
def lookup_policy(policy_id: str) -> dict:
    """Get detailed policy information"""
    try:
        if policy_manager is None:
            return {"success": False, "error": "PolicyManager not initialized"}
        
        policy = policy_manager.get_policy(policy_id)
        if policy is None:
            return {"success": False, "error": f"Policy {policy_id} not found"}
        
        logger.info(f"Retrieved policy {policy_id}")
        
        return {
            "success": True,
            "policy": {
                "policy_id": policy.policy_id,
                "policy_name": policy.policy_name,
                "policy_version": policy.policy_version,
                "service_category": policy.service_category,
                "cpt_codes": policy.cpt_codes,
                "icd_codes": policy.icd_codes,
                "is_covered": policy.is_covered,
                "requires_prior_auth": policy.requires_prior_auth,
                "coverage_percentage": policy.coverage_percentage,
                "exclusions": policy.exclusions,
                "limitations": policy.limitations,
                "pre_auth_approval_timeline_days": policy.pre_auth_approval_timeline_days,
                "appeal_mechanism": policy.appeal_mechanism,
                "clinical_guideline_reference": policy.clinical_guideline_reference,
            }
        }
    except Exception as e:
        logger.error(f"Error looking up policy {policy_id}: {e}")
        return {"success": False, "error": str(e), "policy_id": policy_id}


@mcp.tool()
def get_coverage_details(policy_id: str) -> dict:
    """Get coverage details for a policy"""
    try:
        if policy_manager is None:
            return {"success": False, "error": "PolicyManager not initialized"}
        
        policy = policy_manager.get_policy(policy_id)
        if policy is None:
            return {"success": False, "error": f"Policy {policy_id} not found"}
        
        logger.info(f"Retrieved coverage details for {policy_id}")
        
        return {
            "success": True,
            "policy_id": policy_id,
            "is_covered": policy.is_covered,
            "coverage_percentage": policy.coverage_percentage,
            "requires_prior_auth": policy.requires_prior_auth,
            "pre_auth_approval_timeline_days": policy.pre_auth_approval_timeline_days,
            "medical_necessity_criteria_count": len(policy.medical_necessity_criteria),
            "exclusions": policy.exclusions,
            "limitations": policy.limitations,
        }
    except Exception as e:
        logger.error(f"Error getting coverage details for {policy_id}: {e}")
        return {"success": False, "error": str(e), "policy_id": policy_id}


if __name__ == "__main__":
    logger.info("Starting PolicyDBServer on stdio transport")
    mcp.run(transport="stdio")
