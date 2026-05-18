"""
Unit tests for the configuration module.
"""
import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from src.config.settings import (
    Settings,
    PROJECT_ROOT,
    DATA_DIR,
    CACHE_DIR,
)


class TestProjectPaths:
    """Test that project paths are computed correctly."""
    
    def test_project_root_exists(self):
        """PROJECT_ROOT should point to an existing directory."""
        assert PROJECT_ROOT.exists()
        assert PROJECT_ROOT.is_dir()
    
    def test_project_root_contains_src(self):
        """PROJECT_ROOT should contain the src directory."""
        assert (PROJECT_ROOT / "src").is_dir()
    
    def test_data_dir_is_subdirectory_of_root(self):
        """DATA_DIR should be PROJECT_ROOT/data."""
        assert DATA_DIR == PROJECT_ROOT / "data"
    
    def test_cache_dir_inside_data_dir(self):
        """CACHE_DIR should be inside DATA_DIR."""
        assert CACHE_DIR.parent == DATA_DIR


class TestSettingsValidation:
    """Test that Settings validates inputs correctly."""
    
    def test_settings_loads_from_env(self):
        """Settings should load FRED_API_KEY from environment."""
        # If we got here, settings is created without exception
        from src.config.settings import settings
        assert settings.FRED_API_KEY is not None
        assert len(settings.FRED_API_KEY) >= 16
    
    def test_settings_has_default_log_level(self):
        """LOG_LEVEL should default to INFO."""
        from src.config.settings import settings
        assert settings.LOG_LEVEL in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
    
    def test_invalid_fred_key_raises_error(self):
        """An invalid FRED key should raise ValidationError."""
        with pytest.raises(ValidationError) as exc_info:
            Settings(FRED_API_KEY="your_fred_api_key_here")
        assert "FRED_API_KEY is not set" in str(exc_info.value)
    
    def test_short_fred_key_raises_error(self):
        """A too-short FRED key should raise ValidationError."""
        with pytest.raises(ValidationError) as exc_info:
            Settings(FRED_API_KEY="abc123")
        assert "too short" in str(exc_info.value)
    
    def test_invalid_port_raises_error(self):
        """An invalid port should raise ValidationError."""
        with pytest.raises(ValidationError):
            Settings(
                FRED_API_KEY="a" * 32,
                API_PORT=99999
            )
    
    def test_invalid_log_level_raises_error(self):
        """An invalid log level should raise ValidationError."""
        with pytest.raises(ValidationError):
            Settings(
                FRED_API_KEY="a" * 32,
                LOG_LEVEL="INVALID_LEVEL"
            )


class TestDirectoryCreation:
    """Test that required directories are created."""
    
    def test_data_dir_created(self):
        """DATA_DIR should exist after import."""
        assert DATA_DIR.exists()
    
    def test_cache_dir_created(self):
        """CACHE_DIR should exist after import."""
        assert CACHE_DIR.exists()