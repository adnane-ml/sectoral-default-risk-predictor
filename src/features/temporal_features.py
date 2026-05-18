"""
Temporal feature engineering for time series.

This module transforms raw time series into ML-ready features:
    - Lags (past values)
    - Rolling statistics
    - Differences and percentage changes
    - Cyclical encoding for seasonality
"""

from typing import Optional

import numpy as np
import pandas as pd

from src.utils.logger import logger

# ─────────────────────────────────────────────────────────
# Resampling
# ─────────────────────────────────────────────────────────

def resample_to_monthly(series: pd.Series, method: str = "mean") -> pd.Series:
    """
    Resample a series to monthly frequency.
    
    Args:
        series: Input series with DatetimeIndex
        method: Aggregation method:
            - "last" : last value of the month (for cumulative indicators)
            - "mean" : average of the month (for daily indicators)
            - "first": first value of the month
    
    Returns:
        Monthly-frequency series
    
    Example:
        Daily VIX → monthly average
        Quarterly GDP → monthly forward-filled
    """
    if not isinstance(series.index, pd.DatetimeIndex):
        raise ValueError("Series must have a DatetimeIndex")
    
    # Determine resampling rule
    if method == "last":
        monthly = series.resample("MS").last()
    elif method == "mean":
        monthly = series.resample("MS").mean()
    elif method == "first":
        monthly = series.resample("MS").first()
    else:
        raise ValueError(f"Unknown method: {method}")
    
    # Forward-fill for periods between observations
    # (useful when going from quarterly → monthly)
    monthly = monthly.ffill()
    
    return monthly

def align_series_to_monthly(
    series_dict: dict[str, pd.Series],
    methods: Optional[dict[str, str]] = None,
) -> pd.DataFrame:
    """
    Align multiple series to a common monthly DataFrame.
    
    Args:
        series_dict: {series_id: pd.Series}
        methods: Optional {series_id: method} for custom resampling
                 Default: "mean" for daily series, "last" for others
    
    Returns:
        DataFrame with one column per series, indexed by month
    """
    if methods is None:
        methods = {}
    
    aligned = {}

    for sid, series in series_dict.items():
        # Determine method automatically if not specified
        if sid not in methods:
            # Infer frequency
            inferred_freq = pd.infer_freq(series.dropna().index)
            if inferred_freq and inferred_freq.startswith("D"):
                method = "mean"   # Daily → monthly average
            else:
                method = "last"   # Monthly/Quarterly → last value
        else:
            method = methods[sid]
        
        aligned[sid] = resample_to_monthly(series, method=method)
        logger.debug("Resampled {} to monthly using '{}'", sid, method)
    
    df = pd.DataFrame(aligned)
    df.index.name = "date"
    
    logger.success(
        "Aligned {} series to monthly | DataFrame shape: {}",
        len(series_dict), df.shape,
    )
    
    return df

# ─────────────────────────────────────────────────────────
# Lag features
# ─────────────────────────────────────────────────────────

def add_lags(
    df: pd.DataFrame,
    columns: list[str],
    lags: list[int],
) -> pd.DataFrame:
    """
    Add lag features for specified columns.
    
    Args:
        df: Input DataFrame
        columns: List of columns to create lags for
        lags: List of lag values (in periods, here months)
    
    Returns:
        DataFrame with additional lag columns
    
    Example:
        add_lags(df, ["GDP", "UNRATE"], [1, 3, 6, 12])
        → Creates GDP_lag1, GDP_lag3, ..., UNRATE_lag12
    """
    df = df.copy()
    
    for col in columns:
        if col not in df.columns:
            logger.warning("Column {} not found, skipping", col)
            continue
        
        for lag in lags:
            new_col = f"{col}_lag{lag}"
            df[new_col] = df[col].shift(lag)
    
    logger.info(
        "Added {} lag features ({} cols × {} lags)",
        len(columns) * len(lags), len(columns), len(lags),
    )
    
    return df

# ─────────────────────────────────────────────────────────
# Rolling statistics
# ─────────────────────────────────────────────────────────

def add_rolling_stats(
    df: pd.DataFrame,
    columns: list[str],
    windows: list[int],
    stats: list[str] = ["mean", "std"],
) -> pd.DataFrame:
    """
    Add rolling statistics features.
    
    Args:
        df: Input DataFrame
        columns: Columns to compute rolling stats for
        windows: Window sizes (in periods)
        stats: Statistics to compute ('mean', 'std', 'min', 'max')
    
    Example:
        add_rolling_stats(df, ["GDP"], [3, 6], ["mean", "std"])
        → Creates GDP_roll3_mean, GDP_roll3_std, GDP_roll6_mean, GDP_roll6_std
    """
    df = df.copy()
    
    for col in columns:
        if col not in df.columns:
            continue
        
        for window in windows:
            rolling = df[col].rolling(window=window, min_periods=1)
            
            for stat in stats:
                new_col = f"{col}_roll{window}_{stat}"
                df[new_col] = getattr(rolling, stat)()
    
    logger.info(
        "Added {} rolling features",
        len(columns) * len(windows) * len(stats),
    )
    
    return df
    
# ─────────────────────────────────────────────────────────
# Differences
# ─────────────────────────────────────────────────────────

# ─────────────────────────────────────────────────────────
# Differences
# ─────────────────────────────────────────────────────────

def add_differences(
    df: pd.DataFrame,
    columns: list[str],
    periods: list[int] = [1, 12],
) -> pd.DataFrame:
    """
    Add difference and percentage change features.
    
    Args:
        df: Input DataFrame
        columns: Columns to compute differences for
        periods: List of periods for diff (1 = month-over-month, 12 = year-over-year)
    
    Example:
        Creates GDP_diff1 (MoM change) and GDP_pct12 (YoY % change)
    """
    df = df.copy()
    
    for col in columns:
        if col not in df.columns:
            continue
        
        for period in periods:
            df[f"{col}_diff{period}"] = df[col].diff(period)
            df[f"{col}_pct{period}"] = df[col].pct_change(period) * 100
    
    logger.info("Added {} difference features", len(columns) * len(periods) * 2)
    
    return df

# ─────────────────────────────────────────────────────────
# Cyclical seasonality
# ─────────────────────────────────────────────────────────

def add_seasonality(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add cyclical seasonality features (sin/cos encoding).
    
    Why cyclical encoding ?
        Month is cyclic : December (12) is close to January (1)
        Linear encoding (1-12) would say they are 11 apart, which is wrong
        sin/cos encoding makes the distance correct
    
    Returns:
        DataFrame with month_sin, month_cos, quarter_sin, quarter_cos
    """
    df = df.copy()
    
    # Month features
    month = df.index.month
    df["month_sin"] = np.sin(2 * np.pi * month / 12)
    df["month_cos"] = np.cos(2 * np.pi * month / 12)
    
    # Quarter features
    quarter = df.index.quarter
    df["quarter_sin"] = np.sin(2 * np.pi * quarter / 4)
    df["quarter_cos"] = np.cos(2 * np.pi * quarter / 4)
    
    logger.info("Added 4 seasonality features")
    
    return df