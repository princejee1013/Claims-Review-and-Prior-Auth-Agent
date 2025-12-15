"""MCP Server for Document Parser - Wraps DocumentPreprocessor"""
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
from services.document_preprocessor import DocumentPreprocessor
from config.logging_config import DebugLogger

# Initialize FastMCP server
mcp = FastMCP("DocumentParserServer")
logger = DebugLogger(component="DocumentParserServer", use_stderr=True)

# Initialize DocumentPreprocessor
try:
    doc_preprocessor = DocumentPreprocessor()
    logger.info("DocumentPreprocessor initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize DocumentPreprocessor: {e}")
    doc_preprocessor = None


@mcp.tool()
def extract_text(file_content: str, filename: str) -> dict:
    """Extract text from a document file"""
    try:
        if doc_preprocessor is None:
            return {"success": False, "error": "DocumentPreprocessor not initialized"}
        
        # Convert base64 or string content to bytes
        if isinstance(file_content, str):
            file_bytes = file_content.encode('utf-8')
        else:
            file_bytes = file_content
        
        result = doc_preprocessor.process_file(file_bytes, filename)
        
        if result.success:
            logger.info(f"Successfully extracted text from {filename}")
            return {
                "success": True,
                "filename": filename,
                "file_type": result.file_type,
                "file_size_kb": result.file_size_kb,
                "content": result.content[:5000],  # Limit to first 5000 chars for response
                "content_length": len(result.content) if result.content else 0,
            }
        else:
            logger.warning(f"Failed to extract text from {filename}: {result.error_message}")
            return {
                "success": False,
                "filename": filename,
                "error": result.error_message,
            }
    except Exception as e:
        logger.error(f"Error extracting text from {filename}: {e}")
        return {"success": False, "error": str(e), "filename": filename}


@mcp.tool()
def parse_claim(claim_text: str) -> dict:
    """Parse claim text for relevant information"""
    try:
        if doc_preprocessor is None:
            return {"success": False, "error": "DocumentPreprocessor not initialized"}
        
        # Basic claim parsing - extract key sections
        lines = claim_text.split('\n')
        
        logger.info(f"Parsing claim with {len(lines)} lines")
        
        return {
            "success": True,
            "line_count": len(lines),
            "word_count": len(claim_text.split()),
            "character_count": len(claim_text),
            "sections": {
                "header": lines[0] if lines else "",
                "content_preview": '\n'.join(lines[:5]) if lines else "",
            },
            "parsed": True,
        }
    except Exception as e:
        logger.error(f"Error parsing claim: {e}")
        return {"success": False, "error": str(e)}


@mcp.tool()
def validate_document_format(content: str) -> dict:
    """Validate document format and structure"""
    try:
        if doc_preprocessor is None:
            return {"success": False, "error": "DocumentPreprocessor not initialized"}
        
        # Basic validation
        is_valid = isinstance(content, str) and len(content) > 0
        
        logger.info(f"Document validation: valid={is_valid}, length={len(content)}")
        
        return {
            "success": True,
            "is_valid": is_valid,
            "content_length": len(content),
            "is_empty": len(content) == 0,
            "estimated_pages": max(1, len(content) // 3000),
        }
    except Exception as e:
        logger.error(f"Error validating document: {e}")
        return {"success": False, "error": str(e)}


if __name__ == "__main__":
    logger.info("Starting DocumentParserServer on stdio transport")
    mcp.run(transport="stdio")
