"""
Quick exploration of downloaded FRED data.
"""
from pathlib import Path

import pandas as pd
from loguru import logger

from src.config.settings import DATA_RAW_DIR



FRED_DATA_DIR = DATA_RAW_DIR / "fred"

def explore_downloaded_series():
    """Print a summary of all downloaded series"""
    
    #load meatadata 
    metadata_file = FRED_DATA_DIR / "_metadata.parquet"

    if not metadata_file.exists():
        logger.error("Metadata file not found at {}", metadata_file)
        return
    
    metadata = pd.read_parquet(metadata_file)
    logger.info(" found {} series in metadata", len(metadata))
    # Get all parquet files (excluding metadata)
    series_files = sorted([
        f for f in FRED_DATA_DIR.glob("*.parquet")
        if f.stem!= "_metadata" ])
    
    logger.info("Found {} downloaded series files", len(series_files))
    logger.info("=" * 80)

    for file in series_files:
        series_id = file.stem.removeprefix("series_")
        df = pd.read_parquet(file)

        #Get metadata for this series
        meta_row = metadata[metadata["series_id"] == series_id]

        if not meta_row.empty:
            name = meta_row.iloc[0]["name"]
            category = meta_row.iloc[0]["category"]
            frequency = meta_row.iloc[0]["frequency"]
        else:
            name = "Unknown"
            category = "?"
            frequency = "?"

        #Print summary
        print(f"\n{'='*80}")
        print(f"SERIES   : {series_id}")
        print(f"NAME     : {name}")
        print(f"CATEGORY : {category}  |  FREQUENCY : {frequency}")
        print(f"POINTS   : {len(df)}")
        print(f"PERIOD   : {df.index.min().date()} -> {df.index.max().date()}")
        print(f"MISSING  : {df['value'].isna().sum()} ({df['value'].isna().mean():.1%})")
        print(f"STATS    : min={df['value'].min():.2f}, "
              f"max={df['value'].max():.2f}, "
              f"mean={df['value'].mean():.2f}")
        print(f"\nFIRST 3 ROWS:")
        print(df.head(3).to_string())
        print(f"\nLAST 3 ROWS:")
        print(df.tail(3).to_string())

def summary_table():
    """Print a compact summary table."""
    
    metadata = pd.read_parquet(FRED_DATA_DIR / "_metadata.parquet")
    
    rows = []
    for file in sorted(FRED_DATA_DIR.glob("*.parquet")):
        if file.stem == "_metadata":
            continue
        
        df = pd.read_parquet(file)
        series_id = file.stem.removeprefix("series_")
        meta_row = metadata[metadata["series_id"] == series_id]

        if meta_row.empty:
            continue

        rows.append({
            "series_id": series_id,
            "category": meta_row.iloc[0]["category"],
            "frequency": meta_row.iloc[0]["frequency"],
            "n_points": len(df),
            "start": df.index.min().date(),
            "end": df.index.max().date(),
            "n_missing": df["value"].isna().sum(),
        })
    
    summary = pd.DataFrame(rows)
    print("\n" + "="*100)
    print("SUMMARY TABLE")
    print("="*100)
    print(summary.to_string(index=False))
    
    # Count by category
    print("\nBY CATEGORY:")
    print(summary.groupby("category").size().to_string())
    
    # Count by frequency
    print("\nBY FREQUENCY:")
    print(summary.groupby("frequency").size().to_string())
    
if __name__ == "__main__":
    summary_table()
    print("\n" + "="*80)
    print("Run with --detailed for full details per series")
    print("="*80)
    
    import sys
    if "--detailed" in sys.argv:
        explore_downloaded_series()