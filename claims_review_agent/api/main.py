"""FastAPI application for Claims Review Agent.

Provides REST API endpoints for prior authorization and claims review.
"""

import logging
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from config.settings import get_settings
from config.logging_config import LoggerFactory, AccessLogger, TransactionLogger, DebugLogger
from config.langsmith_config import LangSmithTracer
from core.state import ClaimState
from models.request_models import PriorAuthRequest
from models.response_models import PriorAuthResponse
from security.input_guard import InputGuard
from graph.workflow import create_claim_processing_graph
from mcp_integration.client.mcp_startup import initialize_mcp_client, shutdown_mcp_client


# Initialize logging system
LoggerFactory.initialize()
access_logger = AccessLogger()
transaction_logger = TransactionLogger()
debug_logger = DebugLogger(component="api")

# Configure logging
logger = logging.getLogger(__name__)
settings = get_settings()


# Lifespan event handlers
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle events."""
    debug_logger.info("Starting Claims Review Agent API")
    
    # Initialize LangSmith tracing
    tracer = LangSmithTracer.get_instance()
    if settings.langsmith.enabled:
        debug_logger.info("LangSmith tracing enabled")
        tracer.initialize(
            api_key=settings.langsmith.api_key,
            project=settings.langsmith.project,
            enable_tracing=True
        )
        debug_logger.info(f"LangSmith project: {settings.langsmith.project}")
    else:
        debug_logger.info("LangSmith tracing not configured or disabled")
        tracer.initialize(
            api_key="",
            project=settings.langsmith.project,
            enable_tracing=False
        )
    
    # Initialize MCP client
    try:
        app.state.mcp_client = await initialize_mcp_client()
        debug_logger.info("MCP client initialized successfully")
    except Exception as e:
        debug_logger.error(f"Failed to initialize MCP client: {e}")
        app.state.mcp_client = None
    
    yield
    
    # Shutdown MCP client
    if hasattr(app.state, 'mcp_client') and app.state.mcp_client:
        try:
            await shutdown_mcp_client(app.state.mcp_client)
            debug_logger.info("MCP client shutdown complete")
        except Exception as e:
            debug_logger.error(f"Error during MCP shutdown: {e}")
    
    debug_logger.info("Shutting down Claims Review Agent API")


# Initialize FastAPI app with lifespan
app = FastAPI(
    title="Claims Review Agent API",
    description="Prior Authorization and Claims Review Service",
    version="1.0.0",
    lifespan=lifespan
)


# Middleware for access logging
@app.middleware("http")
async def log_access_middleware(request: Request, call_next):
    """Log all HTTP requests and responses (AccessLogger)."""
    start_time = time.time()
    request_id = str(uuid.uuid4())
    
    # Store request ID for use in endpoint
    request.state.request_id = request_id
    
    # Get basic info
    method = request.method
    path = request.url.path
    client_ip = request.client.host if request.client else "unknown"
    
    try:
        response = await call_next(request)
        duration = time.time() - start_time
        
        # Log access
        access_logger.log_request(
            request_id=request_id,
            method=method,
            path=path,
            client_ip=client_ip,
            status_code=response.status_code,
            duration=duration
        )
        
        return response
    except Exception as exc:
        duration = time.time() - start_time
        access_logger.log_request(
            request_id=request_id,
            method=method,
            path=path,
            client_ip=client_ip,
            status_code=500,
            duration=duration
        )
        raise


# Error handlers
@app.exception_handler(ValidationError)
async def validation_exception_handler(request: Request, exc: ValidationError):
    """Handle Pydantic validation errors."""
    return JSONResponse(
        status_code=422,
        content={
            "error": "Validation error",
            "details": exc.errors(),
            "status": "error"
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions."""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "status": "error"
        }
    )


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    """Health check endpoint.
    
    Returns:
        Health status
    """
    return {
        "status": "healthy",
        "version": "1.0.0"
    }


# Prior Authorization endpoint
@app.post(
    "/v1/prior-auth",
    response_model=PriorAuthResponse,
    tags=["Prior Authorization"],
    summary="Process Prior Authorization Request",
    description="Submit a claim for prior authorization review"
)
async def process_prior_auth(
    request: PriorAuthRequest,
) -> PriorAuthResponse:
    """Process a prior authorization request.
    
    Args:
        request: Prior authorization request
        
    Returns:
        Prior authorization response with decision
        
    Raises:
        HTTPException: If processing fails
    """
    transaction_id = request.correlation_id or request.claim_id
    
    # Extract procedure code from first procedure if available
    procedure_code = None
    if request.procedures and len(request.procedures) > 0:
        procedure_code = request.procedures[0].code
    
    # Extract patient member ID if available
    patient_id = None
    if request.patient:
        patient_id = request.patient.member_id
    
    # Log transaction start
    transaction_logger.log_transaction_start(
        transaction_id=transaction_id,
        transaction_type="prior_auth_request",
        claim_id=request.claim_id,
        details={
            "request_id": request.request_id,
            "patient_id": patient_id,
            "procedure_code": procedure_code,
            "urgency": request.urgency
        }
    )
    
    try:
        # Validate input
        input_guard = InputGuard()
        clinical_doc = request.clinical_document or ""
        guard_result = input_guard.check(clinical_doc, transaction_id=transaction_id)
        
        if not guard_result.passed:
            debug_logger.warning(f"Input validation failed: {guard_result.failure_reason}")
            
            # Log transaction failure
            transaction_logger.log_transaction_update(
                transaction_id=transaction_id,
                update_type="validation_failed",
                details={
                    "reason": guard_result.failure_reason,
                    "check_details": guard_result.check_details
                }
            )
            
            raise HTTPException(
                status_code=400,
                detail=f"Input validation failed: {guard_result.user_message}"
            )
        
        debug_logger.info(f"Input validation passed for claim {request.claim_id}")
        
        # Create initial claim state
        state = ClaimState(
            request_id=request.request_id,
            claim_id=request.claim_id,
            transaction_id=transaction_id,
            raw_clinical_document=request.clinical_document,
            raw_structured_input={},
            current_agent="document_extractor",
            processing_status="processing",
            should_terminate=False,
            security={
                "input_validation": {
                    "passed": guard_result.passed,
                    "check_details": guard_result.check_details or {}
                }
            },
            extraction={},
            policy={},
            clinical={},
            decision={},
            trace=[],
            total_tokens_used=0,
            total_llm_calls=0
        )
        
        debug_logger.info(f"Starting workflow for claim {request.claim_id}")
        
        # Log workflow started
        transaction_logger.log_transaction_update(
            transaction_id=transaction_id,
            update_type="workflow_started",
            details={"initial_agent": "document_extractor"}
        )
        
        # Process claim through workflow
        graph = create_claim_processing_graph(mcp_client=app.state.mcp_client)
        result_state = await graph.ainvoke(state)
        
        debug_logger.info(f"Workflow completed for claim {request.claim_id}")
        
        # Extract decision and recommendation
        recommendation = result_state.get("recommendation", {})
        now = datetime.utcnow()
        
        # CRITICAL FIX: Properly extract decision with validation
        decision = recommendation.get("decision") if isinstance(recommendation, dict) else None
        
        # If recommendation is missing or malformed, check for error status
        if not decision:
            if result_state.get("processing_status") == "failed":
                decision = "PENDING_INFO"
                reasoning = result_state.get("error_message", "Processing failed, insufficient information to make decision")
            else:
                # This should not happen - recommender must set decision
                decision = "PENDING_INFO"
                reasoning = "Decision not found in recommendation"
                debug_logger.error(
                    "CRITICAL BUG: Recommender did not set decision",
                    claim_id=request.claim_id,
                    recommendation=recommendation,
                    result_state_keys=list(result_state.keys())
                )
        else:
            reasoning = recommendation.get("reasoning", "Processing completed successfully")
        
        confidence = recommendation.get("confidence_score", 0.85)
        conditions = recommendation.get("conditions", [])
        required_documentation = recommendation.get("required_documentation", [])
        
        # Extract metrics - MUST use proper keys
        total_llm_calls = result_state.get("total_llm_calls", 0)
        total_tokens_used = result_state.get("total_tokens_used", 0)
        
        debug_logger.info(
            "Extracted metrics from workflow",
            claim_id=request.claim_id,
            total_llm_calls=total_llm_calls,
            total_tokens_used=total_tokens_used,
            decision=decision,
            confidence=confidence
        )
        
        # Log decision made
        transaction_logger.log_transaction_update(
            transaction_id=transaction_id,
            update_type="decision_made",
            details={
                "decision": decision,
                "confidence_score": confidence,
                "reasoning": reasoning
            }
        )
        
        # Log transaction completion
        transaction_logger.log_transaction_completed(
            transaction_id=transaction_id,
            status="success",
            details={
                "decision": decision,
                "confidence": confidence,
                "llm_calls": total_llm_calls,
                "tokens_used": total_tokens_used
            }
        )
        
        # Create response with all fields populated
        response = PriorAuthResponse(
            request_id=request.request_id,
            claim_id=request.claim_id,
            status="completed",
            decision=decision,
            confidence_score=confidence,
            reasoning=reasoning,
            conditions=conditions,
            required_documentation=required_documentation,
            received_at=now,
            completed_at=now,
            processing_metrics={
                "total_duration_ms": 0,
                "llm_calls": total_llm_calls,
                "tokens_used": total_tokens_used
            },
            # NEW: Add processing_details
            processing_details={
                "decision": decision,
                "confidence_score": confidence,
                "reasoning": reasoning,
                "conditions": conditions,
                "required_documentation": required_documentation
            },
            # NEW: Add decision_results
            decision_results={
                "request_id": request.request_id,
                "claim_id": request.claim_id,
                "status": "completed",
                "decision": decision,
                "confidence_score": confidence,
                "reasoning": reasoning,
                "conditions": conditions,
                "required_documentation": required_documentation,
                "received_at": now,
                "completed_at": now,
                "processing_metrics": {
                    "total_duration_ms": 0,
                    "llm_calls": total_llm_calls,
                    "tokens_used": total_tokens_used
                }
            }
        )
        
        debug_logger.info(f"Returning response for claim {request.claim_id}: {decision}")
        return response
    
    except HTTPException:
        raise
    except Exception as e:
        debug_logger.error(f"Error processing prior auth: {str(e)}")
        
        # Log transaction failure
        transaction_logger.log_transaction_completed(
            transaction_id=transaction_id,
            status="error",
            details={
                "error": str(e),
                "error_type": type(e).__name__
            }
        )
        
        raise HTTPException(
            status_code=500,
            detail=f"Error processing prior authorization: {str(e)}"
        )


# Configuration endpoint
@app.get(
    "/v1/config",
    tags=["Admin"],
    summary="Get Application Configuration",
    description="Get current application configuration"
)
async def get_config() -> dict:
    """Get application configuration.
    
    Returns:
        Configuration details
    """
    return {
        "environment": settings.environment,
        "api_host": settings.api.host,
        "api_port": settings.api.port,
        "llm_model": settings.azure_openai.model_name,
        "logging": {
            "level": settings.logging.level,
            "format": settings.logging.format
        }
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        app,
        host=settings.api.host,
        port=settings.api.port,
        log_level=settings.logging.level.lower()
    )
