"""
Unit tests for Scenario Modeling Engine (TD Supercycle Framework) and Indigenous Equity tracking.
"""

import pytest
import pandas as pd
from src.config import SCENARIO_WEIGHTS, STANDARD_SECTORS
from src.models.economic_engine import EconomicEngine
from src.models.io_multipliers import MultiplierManager
from src.pipeline.ingestion import ingest_data_file
from src.pipeline.cleaner import clean_projects_dataframe


def test_standard_sectors_contain_defence_and_ai():
    assert "Defence & Security Infrastructure" in STANDARD_SECTORS
    assert "AI & Digital Infrastructure" in STANDARD_SECTORS


def test_scenario_weights_coverage():
    scenarios = ["Baseline (Committed Only)", "Target Outlook", "Investment Supercycle (High Growth)"]
    for sc in scenarios:
        assert sc in SCENARIO_WEIGHTS
        weights = SCENARIO_WEIGHTS[sc]
        assert "Under Construction" in weights
        assert "Under Regulatory Review" in weights
        assert "Announced / Planning" in weights


def test_baseline_scenario_omits_uncommitted():
    engine = EconomicEngine()
    test_df = pd.DataFrame([
        {"status": "Under Construction", "capex_millions_cad": 1000.0, "total_gdp_m": 1200.0, "total_jobs_fte": 5000.0},
        {"status": "Under Regulatory Review", "capex_millions_cad": 2000.0, "total_gdp_m": 2400.0, "total_jobs_fte": 10000.0},
        {"status": "Announced / Planning", "capex_millions_cad": 3000.0, "total_gdp_m": 3600.0, "total_jobs_fte": 15000.0},
    ])
    weighted = engine.apply_scenario_weights(test_df, "Baseline (Committed Only)")
    
    assert weighted.loc[0, "scenario_weight"] == 1.0
    assert weighted.loc[0, "scenario_capex_m"] == 1000.0
    assert weighted.loc[1, "scenario_weight"] == 0.0
    assert weighted.loc[1, "scenario_capex_m"] == 0.0
    assert weighted.loc[2, "scenario_weight"] == 0.0
    assert weighted.loc[2, "scenario_capex_m"] == 0.0


def test_supercycle_scenario_realizes_review_capital():
    engine = EconomicEngine()
    test_df = pd.DataFrame([
        {"status": "Under Construction", "capex_millions_cad": 1000.0},
        {"status": "Under Regulatory Review", "capex_millions_cad": 2000.0},
    ])
    weighted = engine.apply_scenario_weights(test_df, "Investment Supercycle (High Growth)")
    
    assert weighted.loc[0, "scenario_capex_m"] == 1000.0
    assert weighted.loc[1, "scenario_capex_m"] == 2000.0


def test_indigenous_equity_fields_parsed_cleanly():
    raw_sample = pd.DataFrame([{
        "Project Name": "Cedar LNG Floating Liquefaction Facility",
        "Proponent": "Haisla Nation & Pembina Pipeline",
        "Sector": "Energy",
        "Sub-sector": "Liquefied Natural Gas (LNG) Export Facilities",
        "Province/Territory": "BC",
        "Estimated Cost ($M)": 4000.0,
        "Status": "Under Construction",
        "Stage": "Construction",
        "Construction Start": 2024,
        "Construction End": 2028,
        "Latitude": 54.0,
        "Longitude": -128.7,
        "Description": "Haisla-led floating LNG facility.",
        "IAAC Registry ID": "IAAC-80038",
        "Indigenous Partner": "Haisla Nation",
        "Indigenous Equity (%)": "50.1%",
    }])
    
    cleaned = clean_projects_dataframe(raw_sample)
    assert cleaned.loc[0, "indigenous_partner"] == "Haisla Nation"
    assert cleaned.loc[0, "indigenous_equity_pct"] == 50.1


def test_defence_and_ai_multipliers_resolve():
    mgr = MultiplierManager()
    
    # Defence in Ontario
    mults_def, is_prov_fallback, is_nat_fallback = mgr.get_multipliers(
        province="ON",
        sector="Defence & Security Infrastructure",
        ioic_code="BS230100"
    )
    assert mults_def["direct_gdp_multiplier"] > 0
    assert mults_def["direct_jobs_per_million"] > 0

    # AI Data Center in Quebec
    mults_ai, _, _ = mgr.get_multipliers(
        province="QC",
        sector="AI & Digital Infrastructure",
        ioic_code="BS230200"
    )
    assert mults_ai["direct_gdp_multiplier"] > 0
    assert mults_ai["direct_jobs_per_million"] > 0
