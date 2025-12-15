"""
Centralized logging configuration for Claims Review Agent.

This module provides structured logging with three distinct log streams:
1. Access Log: HTTP request/response logging with timestamps
2. Transaction Log: Business transaction logging for audit trail
3. Debug Log: Detailed debug information for troubleshooting

All logs are output in JSON format for easy parsing and analysis.
"""

import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import structlog
from structlog.types import EventDict, Processor

from config.settings import get_settings


def add_timestamp(
    logger: logging.Logger,
    method_name: str,
    event_dict: EventDict,
) -> EventDict:
    """Add ISO 8601 timestamp to log event."""
    event_dict["timestamp"] = datetime.now(timezone.utc).isoformat()
    return event_dict


def add_service_context(
    logger: logging.Logger,
    method_name: str,
    event_dict: EventDict,
) -> EventDict:
    """Add service context to log event."""
    settings = get_settings()
    event_dict["service"] = settings.name
    event_dict["version"] = settings.version
    event_dict["environment"] = settings.environment
    return event_dict


def configure_structlog() -> None:
    """Configure structlog with appropriate processors."""
    settings = get_settings()
    
    shared_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.PositionalArgumentsFormatter(),
        add_timestamp,
        add_service_context,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]
    
    if settings.logging.format == "json":
        renderer = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer(colors=True)
    
    structlog.configure(
        processors=shared_processors + [
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


class LoggerFactory:
    """Factory for creating specialized loggers."""
    
    _initialized: bool = False
    _access_logger: logging.Logger | None = None
    _transaction_logger: logging.Logger | None = None
    _debug_logger: logging.Logger | None = None
    
    @classmethod
    def initialize(cls) -> None:
        """Initialize all loggers. Must be called before using any logger."""
        if cls._initialized:
            return
        
        settings = get_settings()
        log_dir = settings.logging.output_dir
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # Configure structlog
        configure_structlog()
        
        # Create formatters
        json_formatter = structlog.stdlib.ProcessorFormatter(
            processor=structlog.processors.JSONRenderer(),
            foreign_pre_chain=[
                structlog.stdlib.add_log_level,
                add_timestamp,
                add_service_context,
            ],
        )
        
        # Console formatter for readable output
        console_formatter = structlog.stdlib.ProcessorFormatter(
            processor=structlog.dev.ConsoleRenderer(colors=True),
            foreign_pre_chain=[
                structlog.stdlib.add_log_level,
                add_timestamp,
            ],
        )
        
        # Initialize access logger (JSON to file + console)
        cls._access_logger = cls._create_logger(
            name="access",
            log_file=log_dir / settings.logging.access_log_file,
            formatter=json_formatter,
            console_formatter=console_formatter,
            level=logging.INFO,
            also_console=True,  # Always show access logs in console
        )
        
        # Initialize transaction logger (JSON to file + console)
        cls._transaction_logger = cls._create_logger(
            name="transaction",
            log_file=log_dir / settings.logging.transaction_log_file,
            formatter=json_formatter,
            console_formatter=console_formatter,
            level=logging.INFO,
            also_console=True,  # Always show transaction logs in console
        )
        
        # Initialize debug logger (JSON to file + console)
        debug_level = getattr(logging, settings.logging.level)
        cls._debug_logger = cls._create_logger(
            name="debug",
            log_file=log_dir / settings.logging.debug_log_file,
            formatter=json_formatter,
            console_formatter=console_formatter,
            level=debug_level,
            also_console=True,  # Always show debug logs in console
        )
        
        cls._initialized = True
    
    @classmethod
    def _create_logger(
        cls,
        name: str,
        log_file: Path,
        formatter: logging.Formatter,
        console_formatter: logging.Formatter | None = None,
        level: int = logging.INFO,
        also_console: bool = False,
    ) -> logging.Logger:
        """Create a configured logger instance."""
        logger = logging.getLogger(f"claims_review.{name}")
        logger.setLevel(level)
        logger.handlers.clear()
        
        # File handler
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(formatter)
        file_handler.setLevel(level)
        logger.addHandler(file_handler)
        
        # Console handler (always added for visibility)
        if also_console or True:  # Always show console output
            console_handler = logging.StreamHandler(sys.stdout)
            console_fmt = console_formatter or formatter
            console_handler.setFormatter(console_fmt)
            console_handler.setLevel(level)
            logger.addHandler(console_handler)
        
        return logger
    
    @classmethod
    def get_access_logger(cls) -> logging.Logger:
        """Get the access logger for request/response logging."""
        if not cls._initialized:
            cls.initialize()
        return cls._access_logger
    
    @classmethod
    def get_transaction_logger(cls) -> logging.Logger:
        """Get the transaction logger for business transaction logging."""
        if not cls._initialized:
            cls.initialize()
        return cls._transaction_logger
    
    @classmethod
    def get_debug_logger(cls) -> logging.Logger:
        """Get the debug logger for detailed debug logging."""
        if not cls._initialized:
            cls.initialize()
        return cls._debug_logger


class AccessLogger:
    """
    Logger for HTTP request/response logging.
    
    Records all incoming requests and outgoing responses with:
    - Timestamp
    - Request ID
    - HTTP method and path
    - Response status code
    - Processing duration
    - Client information
    """
    
    def __init__(self) -> None:
        self._logger = LoggerFactory.get_access_logger()
    
    def log_request(
        self,
        request_id: str,
        method: str,
        path: str,
        client_ip: str,
        user_agent: str | None = None,
        body_size: int | None = None,
        status_code: int | None = None,
        duration: float | None = None,
    ) -> None:
        """Log HTTP request with optional response details."""
        self._logger.info(
            "http_request",
            extra={
                "request_id": request_id,
                "http_method": method,
                "path": path,
                "client_ip": client_ip,
                "user_agent": user_agent,
                "body_size": body_size,
                "status_code": status_code,
                "duration_seconds": round(duration, 4) if duration else None,
                "log_type": "access",
                "direction": "http",
            },
        )
    
    def log_incoming_request(
        self,
        request_id: str,
        method: str,
        path: str,
        client_ip: str,
        user_agent: str | None = None,
        body_size: int | None = None,
    ) -> None:
        """Log incoming HTTP request."""
        self._logger.info(
            "request_received",
            extra={
                "request_id": request_id,
                "http_method": method,
                "path": path,
                "client_ip": client_ip,
                "user_agent": user_agent,
                "body_size": body_size,
                "log_type": "access",
                "direction": "inbound",
            },
        )
    
    def log_response(
        self,
        request_id: str,
        status_code: int,
        duration_ms: float,
        response_size: int | None = None,
    ) -> None:
        """Log outgoing HTTP response."""
        self._logger.info(
            "response_sent",
            extra={
                "request_id": request_id,
                "status_code": status_code,
                "duration_ms": round(duration_ms, 2),
                "response_size": response_size,
                "log_type": "access",
                "direction": "outbound",
            },
        )


class TransactionLogger:
    """
    Logger for business transaction logging.
    
    Records business-level transactions for audit purposes:
    - Claim submissions
    - Authorization decisions
    - Policy evaluations
    - Agent handoffs
    """
    
    def __init__(self) -> None:
        self._logger = LoggerFactory.get_transaction_logger()
    
    def log_transaction_start(
        self,
        transaction_id: str,
        transaction_type: str,
        claim_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Log the start of a business transaction."""
        self._logger.info(
            "transaction_started",
            extra={
                "transaction_id": transaction_id,
                "transaction_type": transaction_type,
                "claim_id": claim_id,
                "metadata": metadata or {},
                "details": details or {},
                "log_type": "transaction",
                "status": "started",
            },
        )
    
    def log_transaction_update(
        self,
        transaction_id: str,
        update_type: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Log an update to an ongoing transaction."""
        self._logger.info(
            "transaction_update",
            extra={
                "transaction_id": transaction_id,
                "update_type": update_type,
                "details": details or {},
                "log_type": "transaction",
                "status": "update",
            },
        )
    
    def log_transaction_completed(
        self,
        transaction_id: str,
        status: str = "success",
        details: dict[str, Any] | None = None,
    ) -> None:
        """Log the completion of a business transaction."""
        self._logger.info(
            "transaction_completed",
            extra={
                "transaction_id": transaction_id,
                "status": status,
                "details": details or {},
                "log_type": "transaction",
            },
        )
    
    def log_transaction_failed(
        self,
        transaction_id: str,
        transaction_type: str,
        error_type: str,
        error_message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Log a failed transaction."""
        self._logger.error(
            "transaction_failed",
            extra={
                "transaction_id": transaction_id,
                "transaction_type": transaction_type,
                "error_type": error_type,
                "error_message": error_message,
                "details": details or {},
                "log_type": "transaction",
                "status": "failed",
            },
        )
    
    def log_agent_handoff(
        self,
        transaction_id: str,
        from_agent: str,
        to_agent: str,
        claim_id: str | None = None,
        context_summary: dict[str, Any] | None = None,
    ) -> None:
        """Log agent-to-agent handoff."""
        self._logger.info(
            "agent_handoff",
            extra={
                "transaction_id": transaction_id,
                "from_agent": from_agent,
                "to_agent": to_agent,
                "claim_id": claim_id,
                "context_summary": context_summary or {},
                "log_type": "transaction",
                "status": "handoff",
            },
        )


class DebugLogger:
    """
    Logger for detailed debug logging.
    
    Records detailed debug information:
    - LLM prompts and responses
    - State transitions
    - Intermediate calculations
    - Performance metrics
    """
    
    def __init__(self, component: str, use_stderr: bool = False) -> None:
        self._logger = LoggerFactory.get_debug_logger()
        self._component = component
        self._use_stderr = use_stderr
    
    def _print(self, message: str) -> None:
        """Print to stdout or stderr based on use_stderr flag."""
        stream = sys.stderr if self._use_stderr else sys.stdout
        print(message, file=stream, flush=True)
    
    def debug(self, message: str, **kwargs: Any) -> None:
        """Log debug message."""
        # Also print to console for visibility
        self._print(f"[DEBUG] {self._component}: {message}")
        self._logger.debug(
            message,
            extra={
                "component": self._component,
                "log_type": "debug",
                **kwargs,
            },
        )
    
    def info(self, message: str, **kwargs: Any) -> None:
        """Log info message."""
        # Also print to console for visibility
        self._print(f"[INFO] {self._component}: {message}")
        self._logger.info(
            message,
            extra={
                "component": self._component,
                "log_type": "debug",
                **kwargs,
            },
        )
    
    def warning(self, message: str, **kwargs: Any) -> None:
        """Log warning message."""
        # Also print to console for visibility
        self._print(f"[WARNING] {self._component}: {message}")
        self._logger.warning(
            message,
            extra={
                "component": self._component,
                "log_type": "debug",
                **kwargs,
            },
        )
    
    def error(self, message: str, **kwargs: Any) -> None:
        """Log error message."""
        # Also print to console for visibility
        self._print(f"[ERROR] {self._component}: {message}")
        self._logger.error(
            message,
            extra={
                "component": self._component,
                "log_type": "debug",
                **kwargs,
            },
        )
    
    def log_llm_interaction(
        self,
        transaction_id: str,
        prompt: str,
        response: str,
        model: str,
        tokens_used: int | None = None,
        duration_ms: float | None = None,
    ) -> None:
        """Log LLM prompt and response for debugging."""
        self._logger.debug(
            "llm_interaction",
            extra={
                "component": self._component,
                "transaction_id": transaction_id,
                "prompt_length": len(prompt),
                "response_length": len(response),
                "model": model,
                "tokens_used": tokens_used,
                "duration_ms": duration_ms,
                "log_type": "debug",
                # Note: Full prompt/response not logged by default for security
                # Enable in development only via debug_mode flag
            },
        )
    
    def log_state_transition(
        self,
        transaction_id: str,
        from_state: str,
        to_state: str,
        trigger: str,
        state_data: dict[str, Any] | None = None,
    ) -> None:
        """Log state machine transitions."""
        self._logger.debug(
            "state_transition",
            extra={
                "component": self._component,
                "transaction_id": transaction_id,
                "from_state": from_state,
                "to_state": to_state,
                "trigger": trigger,
                "state_data": state_data or {},
                "log_type": "debug",
            },
        )


class AgentIOLogger:
    """
    Logger for agent input/output tracking.
    
    Records what each agent receives as input and produces as output,
    making it easy to debug the agentic workflow end-to-end.
    """
    
    def __init__(self, agent_name: str) -> None:
        self._logger = LoggerFactory.get_access_logger()
        self._agent_name = agent_name
    
    def log_agent_input(
        self,
        claim_id: str,
        input_data: dict[str, Any],
        input_keys: list[str],
    ) -> None:
        """Log what an agent receives as input."""
        input_summary = {key: input_data.get(key) for key in input_keys if key in input_data}
        
        # Create readable summary
        summary_text = "\n".join([f"  {k}: {str(v)[:100]}..." if len(str(v)) > 100 else f"  {k}: {v}" 
                                  for k, v in input_summary.items()])
        
        print(f"\n{'='*60}")
        print(f"🔵 {self._agent_name.upper()} - INPUT")
        print(f"{'='*60}")
        print(f"Claim ID: {claim_id}")
        print(f"Expected Input Keys: {', '.join(input_keys)}")
        print(f"Input Summary:\n{summary_text}\n")
        
        self._logger.info(
            f"agent_input_{self._agent_name}",
            extra={
                "agent_name": self._agent_name,
                "claim_id": claim_id,
                "input_keys_expected": input_keys,
                "input_keys_received": list(input_summary.keys()),
                "input_data": {k: str(v)[:500] for k, v in input_summary.items()},  # Truncate for logging
                "log_type": "agent_io",
                "direction": "input",
            },
        )
    
    def log_agent_output(
        self,
        claim_id: str,
        output_data: dict[str, Any],
        output_keys: list[str],
        status: str = "success",
    ) -> None:
        """Log what an agent produces as output."""
        output_summary = {key: output_data.get(key) for key in output_keys if key in output_data}
        
        # Create readable summary
        summary_text = "\n".join([f"  {k}: {str(v)[:100]}..." if len(str(v)) > 100 else f"  {k}: {v}" 
                                  for k, v in output_summary.items()])
        
        status_symbol = "✅" if status == "success" else "❌"
        print(f"\n{'='*60}")
        print(f"{status_symbol} {self._agent_name.upper()} - OUTPUT ({status.upper()})")
        print(f"{'='*60}")
        print(f"Claim ID: {claim_id}")
        print(f"Output Keys Produced: {', '.join(list(output_summary.keys()))}")
        print(f"Output Summary:\n{summary_text}\n")
        
        self._logger.info(
            f"agent_output_{self._agent_name}",
            extra={
                "agent_name": self._agent_name,
                "claim_id": claim_id,
                "status": status,
                "output_keys_expected": output_keys,
                "output_keys_produced": list(output_summary.keys()),
                "output_data": {k: str(v)[:500] for k, v in output_summary.items()},  # Truncate for logging
                "log_type": "agent_io",
                "direction": "output",
            },
        )