"""
Catalog of FRED series for the project.

Each series is categorized and documented for clarity.
"""
from typing import TypedDict

class SeriesInfo(TypedDict):
    """Metadata for a FRED series."""
    name: str
    category: str
    frequency: str
    description: str


# ─────────────────────────────────────────────────────────
# Catalog of series to fetch
# ─────────────────────────────────────────────────────────

FRED_SERIES_CATALOG: dict[str, SeriesInfo] = {
    
    # ── DEFAULT INDICATORS (potential targets/proxies) ──
    "DRBLACBS": {
        "name": "Delinquency Rate, Business Loans",
        "category": "default_indicators",
        "frequency": "quarterly",
        "description": "Delinquency rate on business loans, all commercial banks. "
                       "Direct proxy for corporate default risk."
    },
    "DRCLACBS": {
        "name": "Delinquency Rate, All Loans",
        "category": "default_indicators",
        "frequency": "quarterly",
        "description": "Aggregate delinquency rate. General lending stress."
    },
    "CORBLACBS": {
        "name": "Charge-Off Rate, All Loans",
        "category": "default_indicators",
        "frequency": "quarterly",
        "description": "Banks writing off bad loans. Confirms persistent defaults."
    },
    "DRCRELEXFACBS": {
        "name": "Delinquency Rate, Commercial Real Estate",
        "category": "default_indicators",
        "frequency": "quarterly",
        "description": "Commercial real estate delinquencies. Proxy for BTP sector."
    },
    
    # ── US MACRO INDICATORS ──
    "GDP": {
        "name": "US Gross Domestic Product",
        "category": "macro_us",
        "frequency": "quarterly",
        "description": "Total US economic output. Main business cycle indicator."
    },
    "CPIAUCSL": {
        "name": "Consumer Price Index",
        "category": "macro_us",
        "frequency": "monthly",
        "description": "US inflation indicator. Affects purchasing power."
    },
    "UNRATE": {
        "name": "US Unemployment Rate",
        "category": "macro_us",
        "frequency": "monthly",
        "description": "Most direct indicator of consumer default capacity."
    },
    "FEDFUNDS": {
        "name": "Federal Funds Rate",
        "category": "macro_us",
        "frequency": "monthly",
        "description": "Fed policy rate. Drives borrowing costs."
    },
    "INDPRO": {
        "name": "Industrial Production Index",
        "category": "macro_us",
        "frequency": "monthly",
        "description": "Manufacturing activity. Leading economic indicator."
    },
    
    # ── FINANCIAL STRESS INDICATORS ──
    "VIXCLS": {
        "name": "VIX Volatility Index",
        "category": "stress",
        "frequency": "daily",
        "description": "Fear gauge. Anticipates market stress."
    },
    "T10Y2Y": {
        "name": "Yield Curve Spread 10Y-2Y",
        "category": "stress",
        "frequency": "daily",
        "description": "THE recession predictor. Inversion = recession in 6-18 months."
    },
    "STLFSI4": {
        "name": "St. Louis Fed Financial Stress Index (v4)",
        "category": "stress",
        "frequency": "weekly",
        "description": "Composite financial stress measure. New methodology since 2022."
    },
    "BAA10Y": {
        "name": "BAA Corporate Bond Spread",
        "category": "stress",
        "frequency": "daily",
        "description": "Corporate credit risk premium."
    },
    
    # ── COMMODITY PRICES ──
    "DCOILWTICO": {
        "name": "WTI Crude Oil Price",
        "category": "commodities",
        "frequency": "daily",
        "description": "Oil price. Critical for transport and energy sectors."
    },
    "PCOPPUSDM": {
        "name": "Copper Price",
        "category": "commodities",
        "frequency": "monthly",
        "description": "Dr. Copper. Industrial demand proxy."
    },
    
    # ── EUROZONE INDICATORS (Morocco's main partner) ──
    "CLVMNACSCAB1GQEA19": {
        "name": "Eurozone GDP",
        "category": "macro_eu",
        "frequency": "quarterly",
        "description": "EU GDP. 60% of Morocco exports go to EU."
    },
    "CP0000EZ19M086NEST": {
        "name": "Eurozone HICP Inflation",
        "category": "macro_eu",
        "frequency": "monthly",
        "description": "Eurozone inflation."
    },
   "LRHUTTTTEZM156S": {
        "name": "Eurozone Unemployment Rate (legacy, ends 2023)",
        "category": "macro_eu",
        "frequency": "monthly",
        "description": "EU unemployment proxy. KEEP for historical analysis but won't predict recent."
    },
    
    # ── CONFIDENCE INDICATORS ──
    "UMCSENT": {
        "name": "Consumer Sentiment",
        "category": "confidence",
        "frequency": "monthly",
        "description": "Consumer confidence. Leading indicator."
    },
    "CFNAI": {
        "name": "Chicago Fed National Activity Index",
        "category": "confidence",
        "frequency": "monthly",
        "description": "Composite of 85 economic indicators."
    },
}


# ─────────────────────────────────────────────────────────
# Helper functions
# ─────────────────────────────────────────────────────────

def get_series_by_category(category: str) -> list[str]:
    """Get all series IDs for a given category."""
    return [
        sid for sid, info in FRED_SERIES_CATALOG.items()
        if info["category"] == category
    ]


def get_all_categories() -> list[str]:
    """Get list of unique categories."""
    return sorted(set(info["category"] for info in FRED_SERIES_CATALOG.values()))


def get_catalog_summary() -> dict[str, int]:
    """Get count of series per category."""
    from collections import Counter
    return dict(Counter(info["category"] for info in FRED_SERIES_CATALOG.values()))
