"""
Unit tests for data cleaning, CAPEX range parsing, date sanitization, and province standardization.
"""

import pytest
import pandas as pd
import numpy as np
from src.pipeline.cleaner import clean_province, parse_capex, parse_year, clean_projects_dataframe
from src.models.schema import CapexStatus, CoordQuality


def test_clean_province():
    assert clean_province("AB") == "AB"
    assert clean_province("Alberta") == "AB"
    assert clean_province("British Columbia") == "BC"
    assert clean_province("qc") == "QC"
    assert clean_province("Ontario") == "ON"
    assert clean_province("Nova Scotia") == "NS"
    assert clean_province("InvalidProv") == "OTHER"
    assert clean_province(None) == "UNKNOWN"


def test_parse_capex():
    # Direct numeric
    val, status = parse_capex(500.0)
    assert val == 500.0
    assert status == CapexStatus.REPORTED

    # Billion format
    val, status = parse_capex("$2.5B")
    assert val == 2500.0
    assert status == CapexStatus.REPORTED

    # Range format
    val, status = parse_capex("$100M - $200M")
    assert val == 150.0
    assert status == CapexStatus.ESTIMATED_RANGE_MIDPOINT

    # Missing / TBD strings
    val, status = parse_capex("TBD")
    assert val is None
    assert status == CapexStatus.NOT_DISCLOSED

    val, status = parse_capex(None)
    assert val is None
    assert status == CapexStatus.NOT_DISCLOSED


def test_parse_year():
    assert parse_year(2024) == 2024
    assert parse_year("2025-06-01") == 2025
    assert parse_year("Q3 2027") == 2027
    assert parse_year("invalid") is None
    assert parse_year(1850) is None


def test_clean_status():
    from src.pipeline.cleaner import clean_status

    status, stage = clean_status("Under Regulatory Review", "Draft EIS")
    assert status == "Under Regulatory Review"
    assert stage == "Draft EIS"

    status, stage = clean_status("Environmental Assessment", "Planning Phase")
    assert status == "Under Regulatory Review"

    status, stage = clean_status("Under Construction", "Construction")
    assert status == "Under Construction"

    status, stage = clean_status("Completed", "Operational")
    assert status == "Completed"

    status, stage = clean_status("Announced", "Planning/Design")
    assert status == "Announced / Planning"

    status, stage = clean_status("Withdrawn", "Terminated")
    assert status == "Suspended / Cancelled"


def test_clean_projects_dataframe():
    raw_data = {
        "project_name": ["Test Project Alpha", ""],
        "proponent": ["Hydro-Québec", ""],
        "sector": ["Energy", ""],
        "province": ["Quebec", "invalid"],
        "capex": ["$1.2B", "TBD"],
        "start_year": ["2023", ""],
        "end_year": ["2026", ""],
        "latitude": [45.5, 0.0],
        "longitude": [-73.5, 0.0],
    }
    df_raw = pd.DataFrame(raw_data)
    cleaned = clean_projects_dataframe(df_raw)

    assert len(cleaned) == 2
    assert cleaned.iloc[0]["province"] == "QC"
    assert cleaned.iloc[0]["capex_millions_cad"] == 1200.0
    assert cleaned.iloc[0]["coord_quality"] == CoordQuality.EXACT_COORDINATE.value

    # Second row with 0.0 coordinates should fallback to province/other centroid
    assert cleaned.iloc[1]["coord_quality"] in [
        CoordQuality.PROVINCE_CENTROID_FALLBACK.value,
        CoordQuality.MISSING.value
    ]
    assert cleaned.iloc[1]["capex_status"] == CapexStatus.NOT_DISCLOSED.value
