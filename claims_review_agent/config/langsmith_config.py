"""
LangSmith tracing configuration and utilities.

Provides comprehensive tracing support for the Claims Review Agent
with proper tagging, metadata, and run tracking.
"""

import os
import logging
from typing import Optional, Dict, Any
from functools import wraps
from datetime import datetime

from langchain_core.callbacks import AsyncCallbackHandler
from langsmith import Client
from langsmith.schemas import Run


logger = logging.getLogger(__name__)


class LangSmithTracer:
    """Manages LangSmith tracing configuration and client."""
    
    _instance: Optional['LangSmithTracer'] = None
    _initialized: bool = False
    
    def __init__(self):
        """Initialize LangSmith tracer."""
        self.client: Optional[Client] = None
        self.enabled: bool = False
        self.project: str = "claims-review-agent"
        self.api_key: str = ""
    
    @classmethod
    def get_instance(cls) -> 'LangSmithTracer':
        """Get singleton instance."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    def initialize(
        self,
        api_key: str,
        project: str = "claims-review-agent",
        enable_tracing: bool = True
    ) -> None:
        """
        Initialize LangSmith tracing.
        
        Args:
            api_key: LangSmith API key
            project: LangSmith project name
            enable_tracing: Whether to enable tracing
        """
        if self._initialized:
            return
        
        self.api_key = api_key
        self.project = project
        self.enabled = enable_tracing and bool(api_key)
        
        if self.enabled:
            try:
                # Set environment variables
                os.environ["LANGCHAIN_API_KEY"] = api_key
                os.environ["LANGCHAIN_TRACING_V2"] = "true"
                os.environ["LANGCHAIN_PROJECT"] = project
                
                # Initialize client
                self.client = Client(api_key=api_key)
                
                # Verify connection
                try:
                    _ = self.client.list_projects(limit=1)
                    logger.info(f"✓ LangSmith initialized: project={project}")
                except Exception as e:
                    logger.warning(f"✓ LangSmith configured but API unreachable: {e}")
                    # Still consider it enabled for configuration purposes
                
                self._initialized = True
            except Exception as e:
                logger.error(f"Failed to initialize LangSmith: {e}")
                self.enabled = False
        else:
            logger.info("LangSmith not configured or disabled")
    
    def create_run(
        self,
        name: str,
        run_type: str = "chain",
        inputs: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[list] = None,
    ) -> Optional[Run]:
        """
        Create a new LangSmith run.
        
        Args:
            name: Run name
            run_type: Type of run (chain, llm, tool, agent)
            inputs: Input data
            metadata: Additional metadata
            tags: Tags for the run
            
        Returns:
            Created run object or None if tracing disabled
        """
        if not self.enabled or not self.client:
            return None
        
        try:
            run = self.client.create_run(
                name=name,
                run_type=run_type,
                inputs=inputs or {},
                tags=tags or [],
                extra={
                    "metadata": metadata or {},
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )
            return run
        except Exception as e:
            logger.debug(f"Failed to create LangSmith run: {e}")
            return None
    
    def update_run(
        self,
        run_id: str,
        outputs: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
    ) -> None:
        """
        Update an existing run.
        
        Args:
            run_id: Run ID
            outputs: Output data
            error: Error message if failed
        """
        if not self.enabled or not self.client:
            return
        
        try:
            self.client.update_run(
                run_id=run_id,
                outputs=outputs,
                error=error,
            )
        except Exception as e:
            logger.debug(f"Failed to update LangSmith run: {e}")


def trace_agent_call(agent_name: str, run_type: str = "agent"):
    """
    Decorator for tracing agent function calls to LangSmith.
    
    Args:
        agent_name: Name of the agent
        run_type: Type of run (agent, tool, chain, etc.)
    """
    def decorator(func):
        @wraps(func)
        async def async_wrapper(self, state, *args, **kwargs):
            tracer = LangSmithTracer.get_instance()
            
            if not tracer.enabled:
                return await func(self, state, *args, **kwargs)
            
            # Create run
            run = tracer.create_run(
                name=f"{agent_name}",
                run_type=run_type,
                inputs={
                    "claim_id": state.get("claim_id"),
                    "request_id": state.get("request_id"),
                    "state_keys": list(state.keys()),
                },
                tags=[agent_name, "async"],
                metadata={
                    "component": agent_name,
                    "claim_id": state.get("claim_id"),
                    "request_id": state.get("request_id"),
                }
            )
            
            try:
                result = await func(self, state, *args, **kwargs)
                
                # Update run with success
                if run:
                    tracer.update_run(
                        run.id,
                        outputs={
                            "claim_id": result.get("claim_id"),
                            "status": result.get("processing_status"),
                            "state_keys": list(result.keys()),
                        }
                    )
                
                return result
            except Exception as e:
                # Update run with error
                if run:
                    tracer.update_run(
                        run.id,
                        error=str(e)
                    )
                raise
        
        @wraps(func)
        def sync_wrapper(self, state, *args, **kwargs):
            tracer = LangSmithTracer.get_instance()
            
            if not tracer.enabled:
                return func(self, state, *args, **kwargs)
            
            # Create run
            run = tracer.create_run(
                name=f"{agent_name}",
                run_type=run_type,
                inputs={
                    "claim_id": state.get("claim_id"),
                    "request_id": state.get("request_id"),
                    "state_keys": list(state.keys()),
                },
                tags=[agent_name, "sync"],
                metadata={
                    "component": agent_name,
                    "claim_id": state.get("claim_id"),
                    "request_id": state.get("request_id"),
                }
            )
            
            try:
                result = func(self, state, *args, **kwargs)
                
                # Update run with success
                if run:
                    tracer.update_run(
                        run.id,
                        outputs={
                            "claim_id": result.get("claim_id"),
                            "status": result.get("processing_status"),
                            "state_keys": list(result.keys()),
                        }
                    )
                
                return result
            except Exception as e:
                # Update run with error
                if run:
                    tracer.update_run(
                        run.id,
                        error=str(e)
                    )
                raise
        
        # Return appropriate wrapper
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def trace_mcp_call(server_name: str, tool_name: str):
    """
    Decorator for tracing MCP tool calls to LangSmith.
    
    Args:
        server_name: Name of MCP server
        tool_name: Name of tool being called
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            tracer = LangSmithTracer.get_instance()
            
            if not tracer.enabled:
                return await func(*args, **kwargs)
            
            run = tracer.create_run(
                name=f"MCP:{server_name}:{tool_name}",
                run_type="tool",
                inputs={"server": server_name, "tool": tool_name, "args": str(kwargs)},
                tags=["mcp", server_name, tool_name],
                metadata={
                    "server": server_name,
                    "tool": tool_name,
                    "type": "mcp_call",
                }
            )
            
            try:
                result = await func(*args, **kwargs)
                
                if run:
                    tracer.update_run(
                        run.id,
                        outputs={"success": result.get("success")}
                    )
                
                return result
            except Exception as e:
                if run:
                    tracer.update_run(run.id, error=str(e))
                raise
        
        return wrapper
    
    return decorator


# Import asyncio for the decorator
import asyncio
