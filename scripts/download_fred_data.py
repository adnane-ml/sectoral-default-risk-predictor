"""
Download all FRED series from the catalog and save locally as Parquet.

Usage:
    python scripts/download_fred_data.py
    
Output:
    data/raw/fred/<series_id>.parquet
    data/raw/fred/_metadata.parquet  (catalog with metadata)
"""

from pathlib import Path
from datetime import datetime

import pandas as pd
from loguru import logger

from src.data.fred_client import FREDClient, SeriesNotFoundError, FREDAPIError
from src.data.fred_catalog import FRED_SERIES_CATALOG, get_catalog_summary
from src.config.settings import DATA_RAW_DIR


# destination directory for FRED data 
FRED_DATA_DIR = DATA_RAW_DIR / "fred"
FRED_DATA_DIR.mkdir(parents=True, exist_ok=True)

def download_all_series(
        start_date : str = "2010-01-01",
        end_date : str | None = None,
        skip_existing : bool = True
) -> dict[str,str]:
    """
    Download all series from the catalog.
    
    Args:
        start_date: Start date for all series
        end_date: End date (None = today)
        skip_existing: If True, skip series already on disk
    
    Returns:
        Dict mapping series_id to status ("success", "skipped", "error")
    """

    client = FREDClient()
    statuses = {}

    total = len(FRED_SERIES_CATALOG)
    logger.info("Downloading {} series from FRED", total)
    logger.info("Catalog summary: {}", get_catalog_summary())

    
    for idx, (series_id,info) in enumerate(FRED_SERIES_CATALOG.items(),1):
        output_file = FRED_DATA_DIR / f"series_{series_id}.parquet"

        #skip if already exists
        if skip_existing and output_file.exists():
            logger.info("[{}/{}] skipping {} already exists",idx,total,series_id)
            statuses[series_id] = "skipped"
            continue
        logger.info("[{}/{}] Downloading {} ({})",idx,total,series_id,info["name"])

        try :
            series = client.fetch_series(series_id,
                                         start_date=start_date,
                                         end_date=end_date)
            #Convert to dataFrame and save to parquet
            df = series.to_frame(name="value")
            df.index.name = "date"
            df.to_parquet(output_file)

            logger.success(
                "Saved {} | {} points | {} -> {}",
                series_id,
                len(df),
                df.index.min().date(),
                df.index.max().date(),
            )
            statuses[series_id] = "success"
        except SeriesNotFoundError as e:
            logger.warning("Series {} not found {}",series_id,e)
            statuses[series_id] = "not_found"
        except FREDAPIError as e:
            logger.error("API error for {}: {}",series_id,e)
            statuses[series_id] = "error"
        except Exception as e:
            logger.exception("Unexpected error for {}: {}",series_id,e)
            statuses[series_id] = "error"
    return statuses

def save_metadata():
    """Save metadata catalog as a parquet file for reference."""
    metadata_records = [{
        "series_id":series_id,
        "name":info["name"],
        "category":info["category"],
        "frequency":info["frequency"],
        "description":info["description"],

    }
    for series_id,info in FRED_SERIES_CATALOG.items()
    ]

    df_metadata = pd.DataFrame(metadata_records)
    metadata_file = FRED_DATA_DIR / "_metadata.parquet"
    df_metadata.to_parquet(metadata_file,index=False)

    logger.success("Saved metadata to {}", metadata_file)

def print_summary(statuses : dict[str,str]):
    """Print a summary of download results."""
    from collections import Counter

    counts = Counter(statuses.values())

    logger.info("=" * 60)
    logger.info("DOWNLOAD SUMMARY:")
    logger.info("="*60)
    logger.info("Total series  : {}", len(statuses))
    logger.info("Success       : {}", counts.get("success", 0))
    logger.info("Skipped       : {}", counts.get("skipped", 0))
    logger.info("Not found     : {}", counts.get("not_found", 0))
    logger.info("Errors        : {}", counts.get("error", 0))
    logger.info("=" * 60)

    # List errors
    errors = [sid for sid, status in statuses.items() if status == "error"]
    if errors:
        logger.warning("Failed series (retry later):")
        for sid in errors:
            logger.warning("  - {}", sid)
    
if __name__ == "__main__":
    logger.info("Starting FRED data download")
    
    # Save metadata first (always, even if no data downloaded)
    save_metadata()
    
    # Download series
    statuses = download_all_series(
        start_date="2010-01-01",
        skip_existing=True,
    )
    
    # Summary
    print_summary(statuses)
    
    logger.success("FRED data download complete")
