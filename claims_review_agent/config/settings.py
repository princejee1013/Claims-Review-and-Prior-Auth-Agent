"""
Configuration management module for Claims Review Agent.

This module provides centralized configuration management using Pydantic Settings.
All configuration values are loaded from environment variables with sensible defaults.
Configuration is validated at application startup to fail fast on misconfigurations.

Author: Claims Review Agent Team
Version: 1.0.0
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AzureOpenAISettings(BaseSettings):
    """Azure OpenAI service configuration."""
    
    model_config = SettingsConfigDict(
        env_prefix="AZURE_OPENAI_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    
    api_key: str = Field(
        ...,
        description="Azure OpenAI API key",
        min_length=1,
    )
    endpoint: str = Field(
        ...,
        description="Azure OpenAI endpoint URL",
    )
    api_version: str = Field(
        default="2024-10-21",
        description="Azure OpenAI API version",
    )
    deployment_name: str = Field(
        ...,
        description="Azure OpenAI deployment name",
    )
    model_name: str = Field(
        default="gpt-4o",
        description="Azure OpenAI model name",
    )
    
    @field_validator("endpoint")
    @classmethod
    def validate_endpoint(cls, v: str) -> str:
        """Ensure endpoint is a valid Azure OpenAI URL."""
        if not v.startswith("https://"):
            raise ValueError("Azure OpenAI endpoint must start with https://")
        if not v.endswith(".openai.azure.com") and not v.endswith(".openai.azure.com/"):
            raise ValueError("Azure OpenAI endpoint must be a valid Azure OpenAI URL")
        return v.rstrip("/")


class LoggingSettings(BaseSettings):
    """Logging configuration."""
    
    model_config = SettingsConfigDict(
        env_prefix="LOG_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="DEBUG",
        description="Logging level",
    )
    format: Literal["json", "text"] = Field(
        default="json",
        description="Log output format",
    )
    output_dir: Path = Field(
        default=Path("output/logs"),
        description="Directory for log files",
    )
    access_log_file: str = Field(
        default="access.log",
        description="Access log filename",
    )
    transaction_log_file: str = Field(
        default="transaction.log",
        description="Transaction log filename",
    )
    debug_log_file: str = Field(
        default="debug.log",
        description="Debug log filename",
    )
    
    @model_validator(mode="after")
    def ensure_log_directory_exists(self) -> "LoggingSettings":
        """Create log directory if it does not exist."""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        return self


class LangSmithSettings(BaseSettings):
    """LangSmith tracing and monitoring configuration."""
    
    model_config = SettingsConfigDict(
        env_prefix="LANGCHAIN_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )
    
    api_key: str = Field(
        default="",
        alias="API_KEY",
        description="LangSmith API key for tracing",
    )
    tracing_v2: bool = Field(
        default=False,
        alias="TRACING_V2",
        description="Enable LangSmith tracing v2",
    )
    project: str = Field(
        default="claims-review-agent",
        alias="PROJECT",
        description="LangSmith project name",
    )
    
    @property
    def enabled(self) -> bool:
        """Check if LangSmith tracing is properly configured."""
        return bool(self.api_key and self.tracing_v2)


class SecuritySettings(BaseSettings):
    """Security configuration."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    
    max_input_length: int = Field(
        default=50000,
        description="Maximum allowed input length in characters",
        ge=1000,
        le=100000,
    )
    enable_prompt_injection_detection: bool = Field(
        default=True,
        alias="ENABLE_PROMPT_INJECTION_DETECTION",
        description="Enable prompt injection attack detection",
    )
    enable_scope_validation: bool = Field(
        default=True,
        alias="ENABLE_SCOPE_VALIDATION",
        description="Enable out-of-scope query detection",
    )


class LLMSettings(BaseSettings):
    """LLM behavior configuration."""
    
    model_config = SettingsConfigDict(
        env_prefix="LLM_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    
    temperature: float = Field(
        default=0.0,
        description="LLM temperature for response generation",
        ge=0.0,
        le=2.0,
    )
    max_tokens: int = Field(
        default=4096,
        description="Maximum tokens in LLM response",
        ge=100,
        le=16000,
    )
    request_timeout: int = Field(
        default=60,
        description="LLM request timeout in seconds",
        ge=10,
        le=300,
    )
    max_retries: int = Field(
        default=3,
        description="Maximum retry attempts for failed LLM calls",
        ge=1,
        le=10,
    )


class APISettings(BaseSettings):
    """FastAPI configuration."""
    
    model_config = SettingsConfigDict(
        env_prefix="API_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    
    host: str = Field(
        default="0.0.0.0",
        description="API server host",
    )
    port: int = Field(
        default=8000,
        description="API server port",
        ge=1024,
        le=65535,
    )
    workers: int = Field(
        default=1,
        description="Number of API workers",
        ge=1,
        le=16,
    )


class ApplicationSettings(BaseSettings):
    """Main application configuration aggregating all settings."""
    
    model_config = SettingsConfigDict(
        env_prefix="APP_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    
    name: str = Field(
        default="ClaimsReviewAgent",
        description="Application name",
    )
    version: str = Field(
        default="1.0.0",
        description="Application version",
    )
    environment: Literal["development", "staging", "production"] = Field(
        default="development",
        description="Deployment environment",
    )
    debug_mode: bool = Field(
        default=False,
        description="Enable debug mode",
    )
    demo_mode: bool = Field(
        default=False,
        alias="DEMO_MODE",
        description="Enable demo mode with mock LLM responses",
    )
    
    # Nested settings
    azure_openai: AzureOpenAISettings = Field(default_factory=AzureOpenAISettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    llm: LLMSettings = Field(default_factory=LLMSettings)
    api: APISettings = Field(default_factory=APISettings)
    langsmith: LangSmithSettings = Field(default_factory=LangSmithSettings)
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment == "production"
    
    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.environment == "development"


@lru_cache(maxsize=1)
def get_settings() -> ApplicationSettings:
    """
    Get cached application settings instance.
    
    Uses lru_cache to ensure settings are loaded only once and reused
    across the application lifecycle. This is the primary entry point
    for accessing configuration throughout the application.
    
    Returns:
        ApplicationSettings: Validated application configuration
        
    Raises:
        ValidationError: If required environment variables are missing or invalid
    """
    return ApplicationSettings()


def validate_settings_on_startup() -> None:
    """
    Validate all settings at application startup.
    
    This function should be called early in the application lifecycle
    to ensure all required configuration is present and valid.
    Fails fast with clear error messages if configuration is invalid.
    
    Raises:
        SystemExit: If configuration validation fails
    """
    try:
        settings = get_settings()
        
        # Validate Azure OpenAI connectivity requirements
        if not settings.azure_openai.api_key:
            raise ValueError("Azure OpenAI API key is required")
        
        if not settings.azure_openai.endpoint:
            raise ValueError("Azure OpenAI endpoint is required")
            
        if not settings.azure_openai.deployment_name:
            raise ValueError("Azure OpenAI deployment name is required")
        
        # Log successful validation (will be replaced with proper logging)
        print(f"[CONFIG] Application: {settings.name} v{settings.version}")
        print(f"[CONFIG] Environment: {settings.environment}")
        print(f"[CONFIG] Debug Mode: {settings.debug_mode}")
        print(f"[CONFIG] Azure OpenAI Endpoint: {settings.azure_openai.endpoint}")
        print(f"[CONFIG] Azure OpenAI Deployment: {settings.azure_openai.deployment_name}")
        print(f"[CONFIG] Log Level: {settings.logging.level}")
        langsmith_status = "✓ ENABLED" if settings.langsmith.enabled else "✗ DISABLED"
        print(f"[CONFIG] LangSmith Tracing: {langsmith_status}")
        if settings.langsmith.enabled:
            print(f"[CONFIG] LangSmith Project: {settings.langsmith.project}")
        print(f"[CONFIG] Configuration validated successfully")
        
    except Exception as e:
        print(f"[CONFIG ERROR] Configuration validation failed: {e}")
        raise SystemExit(1) from e