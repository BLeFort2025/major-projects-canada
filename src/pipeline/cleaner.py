"""
Data Cleaning and Schema Normalization Pipeline.
Performs rigorous parsing of CAPEX figures, coordinates, dates, and province codes.
"""

import re
import uuid
from typing import Tuple, Optional, Any
import pandas as pd
import numpy as np

from src.config import PROVINCES_TERRITORIES, STANDARD_SECTORS
from src.models.schema import MajorProject, CapexStatus, CoordQuality
from src.utils.geo_utils import resolve_coordinates


def clean_province(prov_raw: Any) -> str:
    """Standardizes province strings into standard 2-letter Canadian postal codes."""
    if pd.isna(prov_raw) or not str(prov_raw).strip():
        return "UNKNOWN"
    
    val = str(prov_raw).strip().upper()
    if val in PROVINCES_TERRITORIES:
        return val

    # Lookup by full province name
    name_map = {
        "ALBERTA": "AB",
        "BRITISH COLUMBIA": "BC",
        "MANITOBA": "MB",
        "NEW BRUNSWICK": "NB",
        "NEWFOUNDLAND AND LABRADOR": "NL",
        "NEWFOUNDLAND": "NL",
        "LABRADOR": "NL",
        "NOVA SCOTIA": "NS",
        "NORTHWEST TERRITORIES": "NT",
        "NUNAVUT": "NU",
        "ONTARIO": "ON",
        "PRINCE EDWARD ISLAND": "PE",
        "QUEBEC": "QC",
        "QUÉBEC": "QC",
        "SASKATCHEWAN": "SK",
        "YUKON": "YT",
    }
    return name_map.get(val, "OTHER")


def parse_capex(capex_raw: Any) -> Tuple[Optional[float], CapexStatus]:
    """
    Parses dirty CAPEX strings into millions CAD and returns the status.
    Handles numeric floats, ranges (e.g. '$100M - $200M'), billions ('$2.5B'), and missing strings.
    """
    if pd.isna(capex_raw):
        return None, CapexStatus.NOT_DISCLOSED
    
    # If already a number
    if isinstance(capex_raw, (int, float)):
        val = float(capex_raw)
        if np.isnan(val) or val <= 0:
            return None, CapexStatus.NOT_DISCLOSED
        return val, CapexStatus.REPORTED

    text = str(capex_raw).strip()
    if not text or text.lower() in ["tbd", "n/a", "unknown", "confidential", "not disclosed", "none"]:
        return None, CapexStatus.NOT_DISCLOSED

    # Check for range: e.g. "$100M - $200M", "100 to 200", "$1.2B - $1.5B"
    range_match = re.search(
        r"(\d+(?:\.\d+)?)\s*(?:m|million|b|billion|k)?\s*(?:-|to)\s*(?:\$)?\s*(\d+(?:\.\d+)?)\s*(m|million|b|billion|k)?",
        text,
        re.IGNORECASE
    )
    if range_match:
        try:
            low = float(range_match.group(1))
            high = float(range_match.group(2))
            # Handle billions indicator
            if "b" in text.lower() or "billion" in text.lower():
                low *= 1000.0
                high *= 1000.0
            midpoint = (low + high) / 2.0
            return midpoint, CapexStatus.ESTIMATED_RANGE_MIDPOINT
        except (ValueError, TypeError):
            pass

    # Check for Billions indicator: e.g. "$1.5B" or "1.5 Billion"
    billion_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:b|billion)", text, re.IGNORECASE)
    if billion_match:
        try:
            val = float(billion_match.group(1)) * 1000.0
            return val, CapexStatus.REPORTED
        except (ValueError, TypeError):
            pass

    # Extract first general numeric sequence
    num_match = re.search(r"(\d+(?:,\d+)*(?:\.\d+)?)", text)
    if num_match:
        try:
            cleaned_num_str = num_match.group(1).replace(",", "")
            val = float(cleaned_num_str)
            if val <= 0:
                return None, CapexStatus.NOT_DISCLOSED
            return val, CapexStatus.REPORTED
        except (ValueError, TypeError):
            pass

    return None, CapexStatus.NOT_DISCLOSED


def parse_year(year_raw: Any) -> Optional[int]:
    """Extracts a valid 4-digit calendar year (1950 - 2060)."""
    if pd.isna(year_raw):
        return None
    
    if isinstance(year_raw, (int, float)):
        val = int(year_raw)
        if 1950 <= val <= 2060:
            return val
        return None

    text = str(year_raw).strip()
    match = re.search(r"\b(19\d{2}|20\d{2})\b", text)
    if match:
        return int(match.group(1))
    return None


def clean_status(status_raw: Any, stage_raw: Any = None) -> Tuple[str, str]:
    """
    Standardizes project status into canonical categories:
    - Under Regulatory Review
    - Under Construction
    - Announced / Planning
    - Completed
    - Suspended / Cancelled
    """
    raw = f"{status_raw or ''} {stage_raw or ''}".lower()

    if any(k in raw for k in ["regulatory review", "environmental assessment", "iaac", "submitted for review", "eao", "review in progress", "planning phase"]):
        return "Under Regulatory Review", str(stage_raw or status_raw or "Environmental Assessment")
    
    if any(k in raw for k in ["under construction", "construction", "early works", "commissioning", "in progress"]):
        return "Under Construction", str(stage_raw or status_raw or "Construction")

    if any(k in raw for k in ["completed", "operational"]):
        return "Completed", str(stage_raw or status_raw or "Operational")

    if any(k in raw for k in ["suspended", "cancelled", "withdrawn", "terminated"]):
        return "Suspended / Cancelled", str(stage_raw or status_raw or "Suspended")

    return "Announced / Planning", str(stage_raw or status_raw or "Planning/Design")


def clean_projects_dataframe(df_raw: pd.DataFrame) -> pd.DataFrame:
    """
    Cleans raw DataFrame and returns standardized records compliant with MajorProject schema.
    """
    cleaned_records = []

    for idx, row in df_raw.iterrows():
        # Project Name
        name = str(row.get("project_name", f"Project-{idx+1}")).strip()
        if not name or name.lower() == "nan":
            name = f"Major Project {idx+1}"

        # Proponent
        proponent = str(row.get("proponent", "Undisclosed Proponent")).strip()
        if not proponent or proponent.lower() == "nan":
            proponent = "Undisclosed Proponent"

        # Sector & Subsector
        sector = str(row.get("sector", "Other")).strip()
        if not sector or sector.lower() == "nan":
            sector = "Other"
        
        subsector = str(row.get("subsector", "")).strip()
        if not subsector or subsector.lower() == "nan":
            subsector = sector

        # Province
        prov = clean_province(row.get("province"))

        # CAPEX
        capex_val, capex_status = parse_capex(row.get("capex"))

        # Status & Stage
        status, stage = clean_status(row.get("status"), row.get("stage"))

        # Construction Start & End
        start_year = parse_year(row.get("start_year"))
        end_year = parse_year(row.get("end_year"))
        if start_year and end_year and end_year < start_year:
            # Handle inverted dates by setting end_year to start_year
            end_year = start_year

        # Coordinates
        lat_raw = row.get("latitude")
        lon_raw = row.get("longitude")
        lat, lon, coord_quality = resolve_coordinates(lat_raw, lon_raw, prov)

        # Description & Registry ID
        desc = str(row.get("description", "")).strip()
        if desc.lower() == "nan":
            desc = ""

        iaac_id = str(row.get("iaac_id", "")).strip()
        if iaac_id.lower() == "nan":
            iaac_id = ""

        # Indigenous Partner & Equity Stake
        indig_partner = row.get("indigenous_partner")
        if pd.isna(indig_partner) or not indig_partner:
            indig_partner = row.get("Indigenous Partner")
        
        if pd.isna(indig_partner) or not str(indig_partner).strip() or str(indig_partner).lower() == "nan":
            indig_partner = None
        else:
            indig_partner = str(indig_partner).strip()

        indig_equity_raw = row.get("indigenous_equity_pct")
        if pd.isna(indig_equity_raw) or indig_equity_raw is None:
            indig_equity_raw = row.get("Indigenous Equity (%)")

        indig_equity_pct = None
        if pd.notna(indig_equity_raw) and indig_equity_raw is not None:
            try:
                clean_pct_str = str(indig_equity_raw).replace("%", "").strip()
                val_pct = float(clean_pct_str)
                if 0.0 <= val_pct <= 100.0:
                    indig_equity_pct = val_pct
            except (ValueError, TypeError):
                indig_equity_pct = None

        project_id = f"CA-PRJ-{idx+1:04d}-{uuid.uuid4().hex[:6]}"

        cleaned_records.append({
            "project_id": project_id,
            "project_name": name,
            "proponent_name": proponent,
            "sector": sector,
            "subsector": subsector,
            "province": prov,
            "capex_millions_cad": capex_val,
            "capex_status": capex_status.value,
            "status": status,
            "stage": stage,
            "construction_start_year": start_year,
            "construction_end_year": end_year,
            "latitude": lat,
            "longitude": lon,
            "coord_quality": coord_quality.value,
            "description": desc,
            "iaac_registry_id": iaac_id,
            "indigenous_partner": indig_partner,
            "indigenous_equity_pct": indig_equity_pct,
        })

    return pd.DataFrame(cleaned_records)
