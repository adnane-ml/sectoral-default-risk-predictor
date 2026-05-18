"""
Centralized configuration for the project.

This module loads configuration from environment variables (.env file)
and provides a singleton 'settings' object usable everywhere.

Usage:
    from src.config.settings import settings
    
    api_key = settings.FRED_API_KEY
    cache_dir = settings.CACHE_DIR
"""

from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# ─────────────────────────────────────────────────────────
# Project paths (computed from this file's location)
# ─────────────────────────────────────────────────────────

# This file is at: <PROJECT_ROOT>/src/config/settings.py
# So PROJECT_ROOT is 3 levels up
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent.parent


# Standard project directories
DATA_DIR: Path = PROJECT_ROOT / "data"
DATA_RAW_DIR: Path = DATA_DIR / "raw"
DATA_INTERIM_DIR: Path = DATA_DIR / "interim"
DATA_PROCESSED_DIR: Path = DATA_DIR / "processed"

LOGS_DIR: Path = PROJECT_ROOT / "logs"
MODELS_DIR: Path = PROJECT_ROOT / "models"
CACHE_DIR: Path = DATA_DIR / "cache"

# ─────────────────────────────────────────────────────────
# Settings class with Pydantic validation
# ─────────────────────────────────────────────────────────


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    Reads .env file at project root automatically.
    Validates types and required fields on instantiation.
    """

    # Pydantic settings configurations
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT/".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",   # ignore extra vars in .env (not declared here)
    )

    # API Keys
    FRED_API_KEY : str = Field(
        ...,
        description="FRED API key from https://fred.stlouisfed.org/"
        )
    
    # External API URLs (no key needed but configurable)
    WORLD_BANK_API_BASE : str = Field(
        default="https://api.worldbank.org/v2",
        description="World Bank API base URL"
    )

    IMF_API_BASE : str = Field(
        default="https://www.imf.org/external/datamapper/api/v1",
        description="IMF DataMapper API base URL"
    )

    # Application config
    APP_ENV : Literal["development","staging","production"] = Field(
        default="development",
        description="Application environment" 
    )

    LOG_LEVEL : Literal["DEBUG","INFO","WARNING","ERROR","CRITICAL"] = Field (
        default="INFO",
        description="logging level"
    )

    # Api server config
    API_HOST : str = Field(
        default="0.0.0.0",
        description="API server host"
    )
    API_PORT : int = Field(
        default=8000,
        description="API server port"
    )
    API_KEY : str = Field(
        default="change me in production",
        description="API authentication key (X-API-Key header)"
    )

    # ── MLflow config ────────────────────────────────────
    MLFLOW_TRACKING_URI: str = Field(
        default="http://localhost:5000",
        description="MLflow tracking server URI"
    )
    
    MLFLOW_EXPERIMENT_NAME: str = Field(
        default="sectoral-default-risk",
        description="Default MLflow experiment name"
    )
    
    # ── Cache config ─────────────────────────────────────
    CACHE_ENABLED: bool = Field(
        default=True,
        description="Enable local caching for API responses"
    )
    
    CACHE_TTL_HOURS: int = Field(
        default=24,
        description="Cache time-to-live in hours"
    )

    # validators
    @field_validator("FRED_API_KEY")
    @classmethod
    def validate_fred_api_key(cls,v:str) -> str :
        """Ensure FRED API Key is set and has expected format"""
        if not v or v == 'your_fred_api_key_here':
            raise ValueError( "FRED_API_KEY is not set. "
                "Get a free key at: https://fred.stlouisfed.org/")
        # FRED keys are typically 32 alphanumeric characters
        if len(v) < 16:
            raise ValueError(
                f"FRED_API_KEY seems too short ({len(v)} chars). "
                "Expected ~32 characters."
            )
        return v
    
    @field_validator("API_PORT")
    @classmethod
    def validate_api_port(cls, v: int) -> int:
        """Ensure port is in valid range."""
        if not (1 <= v <= 65535):
            raise ValueError(f"API_PORT must be between 1 and 65535, got {v}")
        return v
    

# ─────────────────────────────────────────────────────────
# Singleton instance
# ─────────────────────────────────────────────────────────

# Create the singleton settings instance
# This will validate all settings at import time
settings = Settings()


# ─────────────────────────────────────────────────────────
# Ensure required directories exist
# ─────────────────────────────────────────────────────────

def ensure_directories() -> None:
    for directory in [DATA_DIR,
                      DATA_RAW_DIR,
                      DATA_INTERIM_DIR,
                      DATA_PROCESSED_DIR,
                      LOGS_DIR,
                      MODELS_DIR,
                      CACHE_DIR]:
        directory.mkdir(parents=True,exist_ok=True)
# Create directories on import
ensure_directories()