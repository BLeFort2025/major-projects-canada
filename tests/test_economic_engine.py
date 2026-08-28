"""
Unit tests for Economic Modeling Engine and Input-Output Multipliers.
"""

import pytest
import pandas as pd
import numpy as np
from src.models.io_multipliers import MultiplierManager
from src.models.economic_engine import EconomicEngine
from src.models.schema import DisbursementType


@pytest.fixture
def engine():
    mgr = MultiplierManager()
    return EconomicEngine(mgr)


def test_multiplier_calculations(engine):
    row = pd.Series({
        "project_id": "TEST-001",
        "project_name": "Test Hydroelectric Dam",
        "province": "QC",
        "sector": "Energy",
        "subsector": "Hydroelectric Power Generation",
        "capex_millions_cad": 1000.0,
    })

    impact = engine.calculate_project_impact(row)
    assert impact is not None
    assert impact.capex_millions_cad == 1000.0

    # Verify GDP calculations
    assert impact.direct_gdp_m > 0
    assert impact.indirect_gdp_m > 0
    assert impact.induced_gdp_m > 0
    assert np.isclose(impact.total_gdp_m, impact.direct_gdp_m + impact.indirect_gdp_m + impact.induced_gdp_m, atol=0.05)

    # Verify Employment calculations
    assert impact.direct_jobs_fte > 0
    assert impact.indirect_jobs_fte > 0
    assert impact.induced_jobs_fte > 0
    assert np.isclose(impact.total_jobs_fte, impact.direct_jobs_fte + impact.indirect_jobs_fte + impact.induced_jobs_fte, atol=0.2)

    # Verify Tax calculations
    assert impact.fed_tax_m > 0
    assert impact.prov_tax_m > 0
    assert np.isclose(impact.total_tax_m, impact.fed_tax_m + impact.prov_tax_m, atol=0.05)


def test_missing_capex_returns_none(engine):
    row = pd.Series({
        "project_id": "TEST-002",
        "capex_millions_cad": None,
        "province": "ON",
        "sector": "Mining",
    })
    impact = engine.calculate_project_impact(row)
    assert impact is None


def test_annual_trajectory_disbursement(engine):
    df = pd.DataFrame([{
        "project_id": "TEST-003",
        "project_name": "Multi-Year Transit Line",
        "province": "ON",
        "sector": "Infrastructure",
        "capex_millions_cad": 1000.0,
        "total_gdp_m": 1080.0,
        "total_jobs_fte": 8400.0,
        "total_tax_m": 220.0,
        "construction_start_year": 2025,
        "construction_end_year": 2029,  # 5 years
    }])

    traj_scurve = engine.calculate_annual_trajectory(df, disbursement_type=DisbursementType.S_CURVE)
    assert len(traj_scurve) == 5
    # Total sum of annual capex across 5 years must equal exactly 1000.0
    assert np.isclose(traj_scurve["annual_capex_m"].sum(), 1000.0, atol=0.01)
    assert np.isclose(traj_scurve["annual_gdp_m"].sum(), 1080.0, atol=0.01)

    traj_uniform = engine.calculate_annual_trajectory(df, disbursement_type=DisbursementType.UNIFORM)
    assert len(traj_uniform) == 5
    assert np.isclose(traj_uniform["annual_capex_m"].sum(), 1000.0, atol=0.01)
    assert all(np.isclose(traj_uniform["annual_capex_m"], 200.0, atol=0.01))


def test_missing_start_year_omitted_from_trajectory(engine):
    # Projects without verifiable start years must be strictly excluded from calendar timelines
    df = pd.DataFrame([{
        "project_id": "TEST-004",
        "project_name": "Undated Project",
        "province": "BC",
        "sector": "Clean Technology",
        "capex_millions_cad": 500.0,
        "total_gdp_m": 450.0,
        "total_jobs_fte": 3000.0,
        "total_tax_m": 95.0,
        "construction_start_year": None,
        "construction_end_year": None,
    }])

    traj = engine.calculate_annual_trajectory(df, disbursement_type=DisbursementType.S_CURVE)
    assert traj.empty


def test_s_curve_various_durations(engine):
    for duration in [1, 2, 4, 7, 10, 15]:
        df = pd.DataFrame([{
            "project_id": f"TEST-DUR-{duration}",
            "project_name": f"Duration {duration} Project",
            "province": "AB",
            "sector": "Energy",
            "capex_millions_cad": 1000.0,
            "total_gdp_m": 1000.0,
            "total_jobs_fte": 5000.0,
            "total_tax_m": 200.0,
            "construction_start_year": 2020,
            "construction_end_year": 2020 + duration - 1,
        }])
        traj = engine.calculate_annual_trajectory(df, disbursement_type=DisbursementType.S_CURVE)
        assert len(traj) == duration
        assert np.isclose(traj["annual_capex_m"].sum(), 1000.0, atol=0.001)
        assert np.isclose(traj["annual_gdp_m"].sum(), 1000.0, atol=0.001)

