"""
Data Ingestion Pipeline.
Loads raw datasets from CSV, XLSX, or JSON/GeoJSON with automatic column mapping.
"""

from pathlib import Path
from typing import Union, Optional
import pandas as pd
import io


# Common column name aliases for flexible ingestion
COLUMN_ALIASES = {
    "project_name": ["project name", "project_name", "project title", "title", "name", "project"],
    "proponent": ["proponent", "proponent name", "proponent_name", "company", "operator", "owner"],
    "sector": ["sector", "primary sector", "industry", "sector name"],
    "subsector": ["sub-sector", "subsector", "sub sector", "commodity", "type"],
    "province": ["province/territory", "province", "prov_terr", "prov", "territory", "jurisdiction", "location"],
    "capex": ["estimated cost ($m)", "estimated cost", "capex", "capital cost", "cost ($m)", "cost", "estimated cost ($cad m)"],
    "status": ["status", "project status", "stage/status", "current status"],
    "stage": ["stage", "project stage", "phase"],
    "start_year": ["construction start", "start year", "start date", "start", "start_year"],
    "end_year": ["construction end", "completion year", "completion date", "end", "end_year"],
    "latitude": ["latitude", "lat", "y", "latitude_dd"],
    "longitude": ["longitude", "long", "lon", "x", "longitude_dd"],
    "description": ["description", "summary", "project description", "details"],
    "iaac_id": ["iaac registry id", "iaac id", "registry id", "ceaa id", "iaac_id"],
    "indigenous_partner": ["indigenous partner", "first nation partner", "indigenous nation", "indigenous_partner", "indigenous community"],
    "indigenous_equity_pct": ["indigenous equity (%)", "indigenous equity", "equity %", "first nations equity", "indigenous_equity_pct", "indigenous equity pct"],
}


def match_column_name(col_name: str) -> Optional[str]:
    """Maps a raw column header string to a standardized canonical key."""
    clean_col = col_name.strip().lower().replace("_", " ").replace("-", " ")
    for canonical_key, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if clean_col == alias:
                return canonical_key
    return None


def ingest_data_file(
    file_source: Union[str, Path, io.BytesIO],
    file_extension: Optional[str] = None
) -> pd.DataFrame:
    """
    Ingests data from a file path or uploaded bytes buffer and standardizes column names.
    Supports CSV and XLSX formats.
    """
    if isinstance(file_source, (str, Path)):
        path = Path(file_source)
        ext = path.suffix.lower()
        if ext in [".xlsx", ".xls"]:
            df = pd.read_excel(path)
        else:
            df = pd.read_csv(path)
    else:
        # File buffer / BytesIO from Streamlit uploader
        if file_extension in [".xlsx", ".xls", "xlsx", "xls"]:
            df = pd.read_excel(file_source)
        else:
            df = pd.read_csv(file_source)

    # Rename recognized columns
    rename_dict = {}
    for col in df.columns:
        canonical = match_column_name(str(col))
        if canonical:
            rename_dict[col] = canonical

    df = df.rename(columns=rename_dict)
    return df
