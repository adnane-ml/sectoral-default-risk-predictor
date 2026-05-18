"""
Production-grade FRED API client.

Fetches economic time series from the Federal Reserve Economic Data (FRED)
with robust error handling, automatic retries, and structured logging.

Usage:
    from src.data.fred_client import FREDClient
    
    client = FREDClient()
    
    # Fetch a single series
    gdp = client.fetch_series("GDP", start_date="2010-01-01")
    
    # Fetch multiple series
    data = client.fetch_multiple_series(["GDP", "UNRATE", "CPIAUCSL"])
    
    # Search for series
    results = client.search_series("delinquency rate")
    
    # Get metadata
    info = client.get_series_metadata("GDP")

"""

from datetime import datetime
from typing import Optional, Union

import pandas as pd
from fredapi import Fred
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)

from src.config.settings import settings
from src.utils.logger import logger

from tenacity import retry_if_exception



# Place ces imports tout en haut du fichier
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception,    # CHANGE : au lieu de retry_if_exception_type
    before_sleep_log,
)



def _should_retry(exception: BaseException) -> bool:
    """
    Determine if we should retry on this exception.
    
    Retry on:
        - Network errors (ConnectionError, TimeoutError)
        - HTTP 5xx server errors (raised as ValueError by fredapi)
    
    Do NOT retry on:
        - Series not found errors (permanent)
        - Invalid API key errors (permanent)
    """
    # Always retry on network errors
    if isinstance(exception, (ConnectionError, TimeoutError)):
        return True
    
    # For ValueError from fredapi, only retry if it's a transient HTTP 5xx
    if isinstance(exception, ValueError):
        error_msg = str(exception).lower()
        transient_keywords = [
            "internal server error",
            "bad gateway",
            "service unavailable",
            "gateway timeout",
            "too many requests",
        ]
        return any(kw in error_msg for kw in transient_keywords)
    
    return False

# ─────────────────────────────────────────────────────────
# Exceptions
# ─────────────────────────────────────────────────────────

class FREDClientError(Exception):
    """Base exception for FRED client errors."""
    pass


class SeriesNotFoundError(FREDClientError):
    """Raised when a series ID doesn't exist on FRED."""
    pass


class FREDAPIError(FREDClientError):
    """Raised when FRED API returns an error."""
    pass


# ─────────────────────────────────────────────────────────
# Type aliases for readability
# ─────────────────────────────────────────────────────────


DateLike = Optional[Union[str, datetime, pd.Timestamp]]

# ─────────────────────────────────────────────────────────
# FRED Client class
# ─────────────────────────────────────────────────────────


class FREDClient:
    """
    Production-grade client for the FRED API.

    Features:
        - Automatic retries with exponential backoff
        - Structured logging
        - type-safe interface
        - Error handling with custom exceptions

    Attributes:
        api_key(str) : The FRED API Key
        _fred (Fred) : The underlying fredapi client

    """

    # Maximum number of retries on errors
    MAX_RETRIES = 3

    # Backoff configuration (in seconds)
    RETRY_MIN_WAIT = 1
    RETRY_MAX_WAIT = 10
   
    

    def __init__(self,api_key: Optional[str] = None) -> None :
        """
        Initialize the FRED Client.

        Args:
            api_key: Optional FRED API key. If not provided, uses settings.FRED_API_KEY.
        
        Raises:
            FREDClientError: If no API key is available.

        """
        if api_key is None:
            self.api_key = settings.FRED_API_KEY
        else:
            self.api_key = api_key

        if not self.api_key:
            raise FREDClientError(
                "No FRED API key provided"
                "Set FRED_API_KEY in .env or pass api_key parameter."
            )
        self._fred = Fred(api_key=self.api_key)

        logger.info("FRED Client initialized")

    # ─────────────────────────────────────────────────────
    # Public methods
    # ────────────────────────────────────────────────────
    @retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception(_should_retry),
    reraise=True,
    )
    def fetch_series(
            self,
            series_id: str,
            start_date : DateLike = None,
            end_date : DateLike = None,

    ) -> pd.Series :
        """
        Fetch a single time series from FRED

        Args:
            series_id: The FRED series identifier (e.g., "GDP", "UNRATE")
            start_date: Optional start date (str, datetime, or Timestamp)
            end_date: Optional end date (str, datetime, or Timestamp)
        
        Returns:
            A pandas Series indexed by date.
        
        Raises:
            SeriesNotFoundError: If the series doesn't exist
            FREDAPIError: For other API errors

        Example:
            >>> client = FREDClient()
            >>> gdp = client.fetch_series("GDP", start_date="2010-01-01")
            >>> print(f"Got {len(gdp)} data points")
        
        """
        logger.info(
            "Fetching FRED series {} (from={}, to={})",
            series_id, start_date, end_date,
        )

        try:
            series = self._fred.get_series(
                series_id,
                observation_start=start_date,
                observation_end=end_date,
            )
        except ValueError as e:
            # fredapi raises ValueError when series not found
            logger.error("Series {} not found: {}", series_id, e)
            raise SeriesNotFoundError(
                f"Series '{series_id}' not found on FRED"
            ) from e
        except Exception as e:
            logger.error("Error fetching series {}: {}", series_id, e)
            raise FREDAPIError(
                f"Failed to fetch series '{series_id}': {e}"
            ) from e
        # Convert to Series with proper name
        series.name = series_id
        
        logger.success(
            "Fetched series {} | {} data points | range: {} to {}",
            series_id,
            len(series),
            series.index.min().date() if len(series) > 0 else "N/A",
            series.index.max().date() if len(series) > 0 else "N/A",
        )
        
        return series

    def fetch_multiple_series(
        self,
        series_ids: list[str],
        start_date: DateLike = None,
        end_date: DateLike = None,
        skip_errors: bool = False,
    ) -> pd.DataFrame:
        """
        Fetch multiple time series and return them as a DataFrame.
        
        Args:
            series_ids: List of FRED series identifiers
            start_date: Optional start date
            end_date: Optional end date
            skip_errors: If True, skip series that fail; if False, raise on first error
        
        Returns:
            A pandas DataFrame with one column per series, indexed by date.
        
        Example:
            >>> client = FREDClient()
            >>> df = client.fetch_multiple_series(["GDP", "UNRATE", "CPIAUCSL"])
            >>> print(df.head())

        """

        logger.info("Fetching {} series in bulk", len(series_ids))
        
        results = {}
        errors = []
        
        for series_id in series_ids:
            try:
                series = self.fetch_series(
                    series_id,
                    start_date=start_date,
                    end_date=end_date,
                )
                results[series_id] = series
            except (SeriesNotFoundError, FREDAPIError) as e:
                if skip_errors:
                    logger.warning("Skipping {} due to error: {}", series_id, e)
                    errors.append((series_id, str(e)))
                else:
                    raise
            if not results:
                logger.warning("No series successfully fetched")
                return pd.DataFrame()
        
        # Combine into DataFrame
        df = pd.DataFrame(results)
        
        logger.success(
            "Fetched {}/{} series | DataFrame shape: {}",
            len(results), len(series_ids), df.shape,
        )
        
        if errors:
            logger.warning("Failed to fetch {} series", len(errors))
        
        return df
    
    @retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception(_should_retry),
    reraise=True,
    )


    def search_series(
        self,
        keyword: str,
        limit: int = 10,
    ) -> pd.DataFrame:
        """
        Search for FRED series by keyword.
        
        Args:
            keyword: Search keyword (e.g., "unemployment rate")
            limit: Maximum number of results to return
        
        Returns:
            A DataFrame with columns: id, title, frequency, units, etc.
        
        Example:
            >>> client = FREDClient()
            >>> results = client.search_series("delinquency rate")
            >>> print(results[["id", "title"]].head())
        """
        logger.info("Searching FRED for '{}' (limit={})", keyword, limit)
        
        try:
            results = self._fred.search(keyword, limit=limit)
        except Exception as e:
            logger.error("Search failed: {}", e)
            raise FREDAPIError(f"Search failed: {e}") from e
        
        if results is None or len(results) == 0:
            logger.warning("No results found for '{}'", keyword)
            return pd.DataFrame()
        
        logger.success("Found {} results for '{}'", len(results), keyword)
        return results
    
    @retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception(_should_retry),
    reraise=True,
    )
    def get_series_metadata(self, series_id: str) -> pd.Series:
        """
        Get metadata for a FRED series.
        
        Args:
            series_id: The FRED series identifier
        
        Returns:
            A pandas Series with metadata fields (title, units, frequency, etc.)
        
        Raises:
            SeriesNotFoundError: If the series doesn't exist
        
        Example:
            >>> client = FREDClient()
            >>> info = client.get_series_metadata("GDP")
            >>> print(f"Title: {info['title']}")
            >>> print(f"Units: {info['units']}")
        """
        logger.info("Fetching metadata for series {}", series_id)
        
        try:
            info = self._fred.get_series_info(series_id)
        except ValueError as e:
            logger.error("Metadata for {} not found: {}", series_id, e)
            raise SeriesNotFoundError(
                f"Series '{series_id}' not found"
            ) from e
        except Exception as e:
            logger.error("Error fetching metadata for {}: {}", series_id, e)
            raise FREDAPIError(
                f"Failed to fetch metadata for '{series_id}': {e}"
            ) from e
        
        logger.success("Got metadata for {}: {}", series_id, info.get("title", "N/A"))
        return info
    
    # ─────────────────────────────────────────────────────
    # Magic methods for usability
    # ─────────────────────────────────────────────────────
    
    def __repr__(self) -> str:
        """String representation."""
        # Mask the API key for security
        masked_key = self.api_key[:4] + "..." + self.api_key[-4:]
        return f"FREDClient(api_key='{masked_key}')"