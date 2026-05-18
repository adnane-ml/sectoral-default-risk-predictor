"""
Unit tests for the FRED client.

Note: These tests make REAL API calls to FRED. They require:
    - A valid FRED_API_KEY in .env
    - Internet connection

For pure unit tests without API calls, we would use mocking.
For this learning project, we test against the real API for realism.
"""
import pandas as pd
import pytest

from src.data.fred_client import (
    FREDClient,
    FREDClientError,
    SeriesNotFoundError,
    FREDAPIError,
)


# ─────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def client():
    """Create a FREDClient instance (shared across tests in module)."""
    return FREDClient()


# ─────────────────────────────────────────────────────────
# Test class: Initialization
# ─────────────────────────────────────────────────────────

class TestFREDClientInit:
    """Test the initialization of FREDClient."""
    
    def test_init_with_default_api_key(self):
        """Client should initialize with settings API key."""
        client = FREDClient()
        assert client.api_key is not None
        assert len(client.api_key) >= 16
    
    def test_init_with_custom_api_key(self):
        """Client should accept a custom API key."""
        # Note: using settings key to avoid validation error,
        # but in real test we'd use a fake key with proper format
        from src.config.settings import settings
        client = FREDClient(api_key=settings.FRED_API_KEY)
        assert client.api_key == settings.FRED_API_KEY
    
    def test_init_with_empty_api_key_raises(self):
        """Client should raise if API key is empty."""
        with pytest.raises(FREDClientError):
            FREDClient(api_key="")
    
    def test_repr_masks_api_key(self):
        """__repr__ should mask the API key for security."""
        client = FREDClient()
        repr_str = repr(client)
        assert "FREDClient" in repr_str
        assert "..." in repr_str
        # The full key should NOT appear in repr
        assert client.api_key not in repr_str


# ─────────────────────────────────────────────────────────
# Test class: fetch_series
# ─────────────────────────────────────────────────────────

class TestFetchSeries:
    """Test the fetch_series method."""
    
    def test_fetch_gdp_series(self, client):
        """Should fetch the US GDP series successfully."""
        gdp = client.fetch_series("GDP")
        
        assert isinstance(gdp, pd.Series)
        assert len(gdp) > 0
        assert gdp.name == "GDP"
    
    def test_fetch_with_date_range(self, client):
        """Should respect start_date and end_date parameters."""
        data = client.fetch_series(
            "UNRATE",
            start_date="2020-01-01",
            end_date="2020-12-31",
        )
        
        assert isinstance(data, pd.Series)
        assert len(data) > 0
        # All dates should be in 2020
        assert data.index.min() >= pd.Timestamp("2020-01-01")
        assert data.index.max() <= pd.Timestamp("2020-12-31")
    
    def test_fetch_invalid_series_raises_not_found(self, client):
        """Should raise SeriesNotFoundError for invalid series ID."""
        with pytest.raises(SeriesNotFoundError):
            client.fetch_series("INVALID_SERIES_ID_XYZ_12345")
    
    def test_fetch_returns_series_with_correct_name(self, client):
        """Returned Series should have series_id as name."""
        cpi = client.fetch_series("CPIAUCSL", start_date="2023-01-01")
        assert cpi.name == "CPIAUCSL"
    
    def test_fetch_returns_datetime_index(self, client):
        """Returned Series should have a DatetimeIndex."""
        unrate = client.fetch_series("UNRATE", start_date="2023-01-01")
        assert isinstance(unrate.index, pd.DatetimeIndex)


# ─────────────────────────────────────────────────────────
# Test class: fetch_multiple_series
# ─────────────────────────────────────────────────────────

class TestFetchMultipleSeries:
    """Test the fetch_multiple_series method."""
    
    def test_fetch_multiple_valid_series(self, client):
        """Should fetch multiple series and return DataFrame."""
        series_ids = ["GDP", "UNRATE", "CPIAUCSL"]
        df = client.fetch_multiple_series(
            series_ids,
            start_date="2022-01-01",
            end_date="2023-12-31",
        )
        
        assert isinstance(df, pd.DataFrame)
        assert df.shape[1] == 3   # 3 columns
        assert set(df.columns) == set(series_ids)
    
    def test_fetch_with_skip_errors(self, client):
        """skip_errors=True should skip invalid series."""
        series_ids = ["GDP", "INVALID_XYZ", "UNRATE"]
        df = client.fetch_multiple_series(
            series_ids,
            skip_errors=True,
        )
        
        # Should have 2 valid series, INVALID_XYZ skipped
        assert df.shape[1] == 2
        assert "INVALID_XYZ" not in df.columns
    
    def test_fetch_without_skip_errors_raises(self, client):
        """skip_errors=False should raise on first invalid series."""
        series_ids = ["GDP", "INVALID_XYZ"]
        with pytest.raises(SeriesNotFoundError):
            client.fetch_multiple_series(series_ids, skip_errors=False)
    
    def test_fetch_empty_list_returns_empty_df(self, client):
        """Empty input should return empty DataFrame."""
        df = client.fetch_multiple_series([])
        assert isinstance(df, pd.DataFrame)
        assert df.empty


# ─────────────────────────────────────────────────────────
# Test class: search_series
# ─────────────────────────────────────────────────────────

class TestSearchSeries:
    """Test the search_series method."""
    
    def test_search_returns_results(self, client):
        """Search should return matching series."""
        results = client.search_series("unemployment", limit=5)
        
        assert isinstance(results, pd.DataFrame)
        assert len(results) > 0
        assert len(results) <= 5
    
    def test_search_respects_limit(self, client):
        """Search should respect the limit parameter."""
        results = client.search_series("inflation", limit=3)
        assert len(results) <= 3
    
    def test_search_returns_metadata_columns(self, client):
        """Search results should have expected columns."""
        results = client.search_series("GDP", limit=5)
        # Common columns returned by FRED search
        expected_columns = {"id", "title"}
        assert expected_columns.issubset(set(results.columns))


# ─────────────────────────────────────────────────────────
# Test class: get_series_metadata
# ─────────────────────────────────────────────────────────

class TestGetSeriesMetadata:
    """Test the get_series_metadata method."""
    
    def test_get_metadata_for_gdp(self, client):
        """Should return metadata for GDP series."""
        info = client.get_series_metadata("GDP")
        
        assert isinstance(info, pd.Series)
        assert "title" in info
        assert "units" in info
        assert "frequency" in info
    
    def test_get_metadata_invalid_series_raises(self, client):
        """Should raise SeriesNotFoundError for invalid series."""
        with pytest.raises(SeriesNotFoundError):
            client.get_series_metadata("INVALID_XYZ_12345")