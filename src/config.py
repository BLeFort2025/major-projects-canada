"""
Application Configuration and System Constants.
Defines paths, provincial metadata, color mappings, and calculation parameters.
"""

from pathlib import Path
from typing import Dict, Any

# Root Directories
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
LOOKUPS_DIR = DATA_DIR / "lookups"
MULTIPLIERS_DIR = DATA_DIR / "multipliers"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

# File Paths
DEFAULT_NRCAN_DATASET = RAW_DATA_DIR / "nrcan_major_projects.csv"
PROPONENT_DICT_PATH = LOOKUPS_DIR / "proponent_dictionary.json"
PROPONENT_PATTERNS_PATH = LOOKUPS_DIR / "proponent_patterns.yaml"
NAICS_IOIC_CROSSWALK_PATH = LOOKUPS_DIR / "naics_ioic_crosswalk.csv"
NATIONAL_MULTIPLIERS_PATH = MULTIPLIERS_DIR / "statcan_io_multipliers_national.csv"
PROVINCIAL_MULTIPLIERS_PATH = MULTIPLIERS_DIR / "statcan_io_multipliers_provincial.csv"

# Canadian Provinces and Territories
PROVINCES_TERRITORIES: Dict[str, Dict[str, Any]] = {
    "AB": {"name": "Alberta", "lat": 53.9333, "lon": -116.5765, "region": "Prairies"},
    "BC": {"name": "British Columbia", "lat": 53.7267, "lon": -127.6476, "region": "West Coast"},
    "MB": {"name": "Manitoba", "lat": 53.7609, "lon": -98.8139, "region": "Prairies"},
    "NB": {"name": "New Brunswick", "lat": 46.5653, "lon": -66.4619, "region": "Atlantic"},
    "NL": {"name": "Newfoundland and Labrador", "lat": 53.1355, "lon": -57.6604, "region": "Atlantic"},
    "NS": {"name": "Nova Scotia", "lat": 44.6820, "lon": -63.7443, "region": "Atlantic"},
    "NT": {"name": "Northwest Territories", "lat": 64.8255, "lon": -124.8457, "region": "North"},
    "NU": {"name": "Nunavut", "lat": 70.2998, "lon": -83.1076, "region": "North"},
    "ON": {"name": "Ontario", "lat": 51.2538, "lon": -85.3232, "region": "Central"},
    "PE": {"name": "Prince Edward Island", "lat": 46.5107, "lon": -63.4168, "region": "Atlantic"},
    "QC": {"name": "Quebec", "lat": 52.9399, "lon": -73.5491, "region": "Central"},
    "SK": {"name": "Saskatchewan", "lat": 52.9399, "lon": -106.4509, "region": "Prairies"},
    "YT": {"name": "Yukon", "lat": 64.2823, "lon": -135.0000, "region": "North"},
}

# Canadian Geospatial Bounding Box
CANADA_GEO_BOUNDS = {
    "min_lat": 41.0,
    "max_lat": 84.0,
    "min_lon": -141.5,
    "max_lon": -52.0,
}

# Standard Sectors
STANDARD_SECTORS = [
    "Energy",
    "Mining",
    "Infrastructure",
    "Clean Technology",
    "Forestry",
    "Agri-Food",
    "Defence & Security Infrastructure",
    "AI & Digital Infrastructure",
    "Other",
]

# Color Palettes (Hex) for PyDeck and Plotly
PROPONENT_COLORS_RGB = {
    "PUBLIC": [13, 110, 253, 200],       # Solid Blue
    "PRIVATE": [220, 53, 69, 200],      # Solid Red
    "P3_INDIGENOUS": [25, 135, 84, 200], # Solid Green
    "UNKNOWN": [108, 117, 125, 180],    # Grey
}

PROPONENT_COLORS_HEX = {
    "PUBLIC": "#0D6EFD",
    "PRIVATE": "#DC3545",
    "P3_INDIGENOUS": "#198754",
    "UNKNOWN": "#6C757D",
}

SECTOR_COLORS_HEX = {
    "Energy": "#FF7F0E",
    "Mining": "#8C564B",
    "Infrastructure": "#1F77B4",
    "Clean Technology": "#2CA02C",
    "Forestry": "#17BECF",
    "Agri-Food": "#E377C2",
    "Defence & Security Infrastructure": "#4B5320",
    "AI & Digital Infrastructure": "#9467BD",
    "Other": "#7F7F7F",
}

# Macroeconomic Realization Scenarios (TD Supercycle Framework)
SCENARIO_WEIGHTS = {
    "Baseline (Committed Only)": {
        "Under Construction": 1.0,
        "Under Regulatory Review": 0.0,
        "Announced / Planning": 0.0,
        "Completed": 1.0,
        "Suspended / Cancelled": 0.0,
    },
    "Target Outlook": {
        "Under Construction": 1.0,
        "Under Regulatory Review": 0.65,
        "Announced / Planning": 0.35,
        "Completed": 1.0,
        "Suspended / Cancelled": 0.0,
    },
    "Investment Supercycle (High Growth)": {
        "Under Construction": 1.0,
        "Under Regulatory Review": 1.0,
        "Announced / Planning": 0.85,
        "Completed": 1.0,
        "Suspended / Cancelled": 0.0,
    },
}
