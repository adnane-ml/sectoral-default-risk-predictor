"""
Unit tests for the logger module.
"""
from pathlib import Path

import pytest
from loguru import logger as loguru_logger

from src.utils.logger import logger
from src.config.settings import LOGS_DIR


class TestLoggerSetup:
    """Test that logger is configured correctly."""
    
    def test_logger_is_loguru_instance(self):
        """Imported logger should be the loguru logger."""
        # The imported logger is the same loguru logger instance
        assert logger is loguru_logger
    
    def test_logs_directory_exists(self):
        """Logs directory should be created."""
        assert LOGS_DIR.exists()
        assert LOGS_DIR.is_dir()
    
    def test_logger_has_handlers(self):
        """Logger should have at least 2 handlers (console + file)."""
        # loguru tracks handlers in its private _core
        # We check at least that handlers were added (not the default 0)
        assert len(logger._core.handlers) >= 2


class TestLoggerLevels:
    """Test that logger handles different levels correctly."""
    
    def test_can_log_debug(self):
        """Logger should accept debug messages without error."""
        try:
            logger.debug("Test debug message")
        except Exception as e:
            pytest.fail(f"Logger.debug raised an error: {e}")
    
    def test_can_log_info(self):
        """Logger should accept info messages without error."""
        try:
            logger.info("Test info message")
        except Exception as e:
            pytest.fail(f"Logger.info raised an error: {e}")
    
    def test_can_log_warning(self):
        """Logger should accept warning messages without error."""
        try:
            logger.warning("Test warning message")
        except Exception as e:
            pytest.fail(f"Logger.warning raised an error: {e}")
    
    def test_can_log_error(self):
        """Logger should accept error messages without error."""
        try:
            logger.error("Test error message")
        except Exception as e:
            pytest.fail(f"Logger.error raised an error: {e}")
    
    def test_can_log_success(self):
        """Logger should accept success messages (loguru-specific)."""
        try:
            logger.success("Test success message")
        except Exception as e:
            pytest.fail(f"Logger.success raised an error: {e}")
    
    def test_can_log_with_kwargs(self):
        """Logger should support structured logging with kwargs."""
        try:
            logger.info("Fetching {series_id} data", series_id="GDP")
        except Exception as e:
            pytest.fail(f"Structured logging raised an error: {e}")


class TestLoggerException:
    """Test that logger handles exceptions correctly."""
    
    def test_can_log_exception(self):
        """logger.exception() should capture stack trace."""
        try:
            raise ValueError("Test exception")
        except ValueError:
            try:
                logger.exception("Caught a test exception")
            except Exception as e:
                pytest.fail(f"logger.exception raised an error: {e}")
    
    def test_can_use_catch_decorator(self):
        """logger.catch() should work as a decorator."""
        @logger.catch
        def function_that_raises():
            raise ValueError("Test error")
        
        # Should not raise (logger.catch catches it)
        try:
            function_that_raises()
        except Exception as e:
            pytest.fail(f"logger.catch should catch the exception: {e}")


class TestLogFiles:
    """Test that log files are created."""
    
    def test_log_file_pattern_writable(self):
        """LOGS_DIR should be writable."""
        test_file = LOGS_DIR / ".write_test"
        try:
            test_file.write_text("test")
            test_file.unlink()
        except Exception as e:
            pytest.fail(f"LOGS_DIR is not writable: {e}")