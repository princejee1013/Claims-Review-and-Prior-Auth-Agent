"""MCP Server for Clinical Guidelines - Wraps LLMService"""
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
from services.llm_service import LLMService
from config.logging_config import DebugLogger

# Initialize FastMCP server
mcp = FastMCP("ClinicalGuidelinesServer")
logger = DebugLogger(component="ClinicalGuidelinesServer", use_stderr=True)

# Initialize LLMService
try:
    llm_service = LLMService()
    logger.info("LLMService initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize LLMService: {e}")
    llm_service = None


@mcp.tool()
def evaluate_medical_necessity(procedure: str, diagnosis: str) -> dict:
    """Evaluate medical necessity of a procedure for given diagnosis"""
    try:
        if llm_service is None:
            return {"success": False, "error": "LLMService not initialized"}
        
        prompt = f"""
        Evaluate the medical necessity of the following procedure for the given diagnosis.
        
        Procedure: {procedure}
        Diagnosis: {diagnosis}
        
        Provide a brief assessment of medical necessity (necessary/questionable/not necessary)
        and confidence level (0-100%).
        """
        
        response = llm_service.call_llm(prompt)
        
        logger.info(f"Evaluated medical necessity for {procedure} with diagnosis {diagnosis}")
        
        return {
            "success": True,
            "procedure": procedure,
            "diagnosis": diagnosis,
            "assessment": response.content,
            "tokens_used": response.tokens_used,
            "confidence": 75,  # Placeholder - would parse from response
        }
    except Exception as e:
        logger.error(f"Error evaluating medical necessity: {e}")
        return {
            "success": False,
            "error": str(e),
            "procedure": procedure,
            "diagnosis": diagnosis,
        }


@mcp.tool()
def check_clinical_guidelines(procedure: str, diagnosis: str) -> dict:
    """Check clinical guidelines for a procedure and diagnosis combination"""
    try:
        if llm_service is None:
            return {"success": False, "error": "LLMService not initialized"}
        
        prompt = f"""
        Check the clinical guidelines for the following:
        
        Procedure: {procedure}
        Diagnosis: {diagnosis}
        
        Provide relevant clinical guidelines, best practices, and any contraindications.
        """
        
        response = llm_service.call_llm(prompt)
        
        logger.info(f"Checked clinical guidelines for {procedure} with diagnosis {diagnosis}")
        
        return {
            "success": True,
            "procedure": procedure,
            "diagnosis": diagnosis,
            "guidelines": response.content,
            "tokens_used": response.tokens_used,
        }
    except Exception as e:
        logger.error(f"Error checking clinical guidelines: {e}")
        return {
            "success": False,
            "error": str(e),
            "procedure": procedure,
            "diagnosis": diagnosis,
        }


@mcp.tool()
def assess_condition_severity(diagnosis: str, patient_info: str) -> dict:
    """Assess the severity of a medical condition based on patient information"""
    try:
        if llm_service is None:
            return {"success": False, "error": "LLMService not initialized"}
        
        prompt = f"""
        Assess the severity of the following medical condition:
        
        Diagnosis: {diagnosis}
        Patient Information: {patient_info}
        
        Provide a severity assessment (mild/moderate/severe/critical) and clinical justification.
        """
        
        response = llm_service.call_llm(prompt)
        
        logger.info(f"Assessed severity for condition {diagnosis}")
        
        return {
            "success": True,
            "diagnosis": diagnosis,
            "severity_assessment": response.content,
            "tokens_used": response.tokens_used,
        }
    except Exception as e:
        logger.error(f"Error assessing condition severity: {e}")
        return {
            "success": False,
            "error": str(e),
            "diagnosis": diagnosis,
        }


if __name__ == "__main__":
    logger.info("Starting ClinicalGuidelinesServer on stdio transport")
    mcp.run(transport="stdio")
