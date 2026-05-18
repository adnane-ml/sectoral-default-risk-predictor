"""
Centralized logging configuration using loguru.

This module configures the logger ONCE at import time, then exposes
the configured logger for use throughout the project.

Usage:
    from src.utils.logger import logger
    
    logger.debug("Debug message")
    logger.info("Info message")
    logger.warning("Warning message")
    logger.error("Error message")
    logger.success("Success message")
    
    # Structured logging with context
    logger.info("Fetching FRED series {series_id}", series_id="GDP")
    
    # Automatic exception logging
    try:
        risky_operation()
    except Exception as e:
        logger.exception("Operation failed")    # auto stack trace
"""


import sys
from pathlib import Path

from loguru import logger

from src.config.settings import settings, LOGS_DIR


# ─────────────────────────────────────────────────────────
# Logger configuration
# ─────────────────────────────────────────────────────────

# Remove the default handler that loguru installs
# We want full control over the configuration
logger.remove()


# ── Console handler (with colors) ────────────────────────
logger.add(
    sink=sys.stderr,
    level=settings.LOG_LEVEL,
    format=(
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
        "<level>{message}</level>"
    ),
    colorize=True,
    backtrace=True,         # show full backtrace on exceptions
    diagnose=True,          # show variable values in backtrace (dev only)
)



# ── File handler (no colors, with rotation) ──────────────
logger.add(
    sink=LOGS_DIR / "app_{time:YYYY-MM-DD}.log",
    level=settings.LOG_LEVEL,
    format=(
        "{time:YYYY-MM-DD HH:mm:ss.SSS} | "
        "{level: <8} | "
        "{name}:{function}:{line} | "
        "{message}"
    ),
    rotation="00:00",       # new file every midnight
    retention="30 days",    # keep 30 days of logs
    compression="zip",      # compress old logs
    enqueue=True,           # thread-safe writing
    backtrace=True,
    diagnose=settings.APP_ENV == "development",
)

# ── Optional: separate error log file ────────────────────
logger.add(
    sink=LOGS_DIR / "errors_{time:YYYY-MM-DD}.log",
    level="ERROR",
    format=(
        "{time:YYYY-MM-DD HH:mm:ss.SSS} | "
        "{level: <8} | "
        "{name}:{function}:{line} | "
        "{message}\n"
        "{exception}"
    ),
    rotation="00:00",
    retention="90 days",     # errors kept longer
    compression="zip",
    enqueue=True,
    backtrace=True,
    diagnose=True,
)


# ─────────────────────────────────────────────────────────
# Initial log message to confirm setup
# ─────────────────────────────────────────────────────────

logger.info(
    "Logger initialized | Level={} | Environment={} | LogDir={}",
    settings.LOG_LEVEL,
    settings.APP_ENV,
    LOGS_DIR,
)


# Export the configured logger
__all__ = ["logger"]
