"""
Quantitative Economic Impact Modeling Engine.
Translates project CAPEX into macroeconomic contributions (GDP, FTE Job-Years, Tax Revenues)
using Statistics Canada Input-Output multipliers and multi-year disbursement curves.
"""

from typing import List, Dict, Any, Optional, Tuple
import numpy as np
import pandas as pd

from src.models.schema import (
    EconomicImpact,
    MultiYearDisbursement,
    DisbursementType,
    ScenarioMode,
)
from src.models.io_multipliers import MultiplierManager
from src.config import SCENARIO_WEIGHTS


class EconomicEngine:
    """
    Computes macroeconomic impacts and multi-year distributions.
    Supports TD Economics Supercycle scenario realization weighting.
    """

    def __init__(self, multiplier_manager: Optional[MultiplierManager] = None):
        self.manager = multiplier_manager or MultiplierManager()

    def apply_scenario_weights(
        self,
        df: pd.DataFrame,
        scenario_name: str = "Target Outlook"
    ) -> pd.DataFrame:
        """
        Applies empirical realization probability weights based on the TD Economics Supercycle framework.
        Adjusts CAPEX, GDP, Jobs, and Taxes by status-contingent realization rates.
        """
        weights_dict = SCENARIO_WEIGHTS.get(scenario_name, SCENARIO_WEIGHTS["Target Outlook"])
        df_out = df.copy()

        def get_weight(status):
            return weights_dict.get(str(status), 0.5)

        df_out["scenario_name"] = scenario_name
        df_out["scenario_weight"] = df_out["status"].apply(get_weight)

        # Weighted metrics
        if "capex_millions_cad" in df_out.columns:
            df_out["scenario_capex_m"] = df_out["capex_millions_cad"] * df_out["scenario_weight"]
        if "total_gdp_m" in df_out.columns:
            df_out["scenario_gdp_m"] = df_out["total_gdp_m"] * df_out["scenario_weight"]
        if "total_jobs_fte" in df_out.columns:
            df_out["scenario_jobs_fte"] = df_out["total_jobs_fte"] * df_out["scenario_weight"]
        if "total_tax_m" in df_out.columns:
            df_out["scenario_tax_m"] = df_out["total_tax_m"] * df_out["scenario_weight"]

        return df_out

    def calculate_project_impact(self, row: pd.Series) -> Optional[EconomicImpact]:
        """
        Calculates macroeconomic impact for a single project record.
        Returns None if CAPEX is missing or non-positive.
        """
        capex = row.get("capex_millions_cad")
        if pd.isna(capex) or capex is None or float(capex) <= 0:
            return None

        capex_val = float(capex)
        province = str(row.get("province", "Other")).strip()
        sector = str(row.get("sector", "Other")).strip()
        subsector = str(row.get("subsector", "")).strip()

        ioic = self.manager.resolve_ioic_code(sector, subsector)
        mults, is_prov_fallback, is_nat_fallback = self.manager.get_multipliers(
            province=province,
            sector=sector,
            ioic_code=ioic,
        )

        # GDP Calculations ($M CAD)
        dir_gdp = capex_val * mults["direct_gdp_multiplier"]
        ind_gdp = capex_val * mults["indirect_gdp_multiplier"]
        induc_gdp = capex_val * mults["induced_gdp_multiplier"]
        tot_gdp = dir_gdp + ind_gdp + induc_gdp

        # Jobs Calculations (FTE Job-Years)
        dir_jobs = capex_val * mults["direct_jobs_per_million"]
        ind_jobs = capex_val * mults["indirect_jobs_per_million"]
        induc_jobs = capex_val * mults["induced_jobs_per_million"]
        tot_jobs = dir_jobs + ind_jobs + induc_jobs

        # Tax Calculations ($M CAD)
        fed_tax = capex_val * mults["fed_tax_multiplier"]
        prov_tax = capex_val * mults["prov_tax_multiplier"]
        tot_tax = fed_tax + prov_tax

        return EconomicImpact(
            project_id=str(row.get("project_id", "")),
            project_name=str(row.get("project_name", "")),
            capex_millions_cad=capex_val,
            province=province,
            sector=sector,
            ioic_code=ioic,
            direct_gdp_m=round(dir_gdp, 2),
            indirect_gdp_m=round(ind_gdp, 2),
            induced_gdp_m=round(induc_gdp, 2),
            total_gdp_m=round(tot_gdp, 2),
            direct_jobs_fte=round(dir_jobs, 1),
            indirect_jobs_fte=round(ind_jobs, 1),
            induced_jobs_fte=round(induc_jobs, 1),
            total_jobs_fte=round(tot_jobs, 1),
            fed_tax_m=round(fed_tax, 2),
            prov_tax_m=round(prov_tax, 2),
            total_tax_m=round(tot_tax, 2),
            is_provincial_fallback=is_prov_fallback,
            is_national_fallback=is_nat_fallback,
        )

    def calculate_dataframe_impacts(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Enriches project DataFrame with economic impact columns.
        """
        df_out = df.copy()
        impact_rows = []

        for _, row in df_out.iterrows():
            impact = self.calculate_project_impact(row)
            if impact:
                impact_rows.append({
                    "project_id": impact.project_id,
                    "direct_gdp_m": impact.direct_gdp_m,
                    "indirect_gdp_m": impact.indirect_gdp_m,
                    "induced_gdp_m": impact.induced_gdp_m,
                    "total_gdp_m": impact.total_gdp_m,
                    "direct_jobs_fte": impact.direct_jobs_fte,
                    "indirect_jobs_fte": impact.indirect_jobs_fte,
                    "induced_jobs_fte": impact.induced_jobs_fte,
                    "total_jobs_fte": impact.total_jobs_fte,
                    "fed_tax_m": impact.fed_tax_m,
                    "prov_tax_m": impact.prov_tax_m,
                    "total_tax_m": impact.total_tax_m,
                    "ioic_code": impact.ioic_code,
                    "is_fallback_multiplier": impact.is_provincial_fallback or impact.is_national_fallback,
                })
            else:
                impact_rows.append({
                    "project_id": str(row.get("project_id", "")),
                    "direct_gdp_m": np.nan,
                    "indirect_gdp_m": np.nan,
                    "induced_gdp_m": np.nan,
                    "total_gdp_m": np.nan,
                    "direct_jobs_fte": np.nan,
                    "indirect_jobs_fte": np.nan,
                    "induced_jobs_fte": np.nan,
                    "total_jobs_fte": np.nan,
                    "fed_tax_m": np.nan,
                    "prov_tax_m": np.nan,
                    "total_tax_m": np.nan,
                    "ioic_code": "NOT_CALCULATED",
                    "is_fallback_multiplier": False,
                })

        impact_df = pd.DataFrame(impact_rows)
        return pd.merge(df_out, impact_df, on="project_id", how="left")

    def calculate_annual_trajectory(
        self,
        df_projects_with_impacts: pd.DataFrame,
        disbursement_type: DisbursementType = DisbursementType.S_CURVE,
        scenario_name: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Computes multi-year time-series trajectory of CAPEX disbursements,
        annualized GDP footprint, jobs, and taxes across all active projects.
        Supports scenario probability weighting (TD Supercycle framework).
        """
        yearly_records: List[Dict[str, Any]] = []
        scenario_weights_dict = SCENARIO_WEIGHTS.get(scenario_name, {}) if scenario_name else {}

        for _, row in df_projects_with_impacts.iterrows():
            capex = row.get("capex_millions_cad")
            tot_gdp = row.get("total_gdp_m")
            tot_jobs = row.get("total_jobs_fte")
            tot_tax = row.get("total_tax_m")

            if pd.isna(capex) or pd.isna(tot_gdp) or float(capex) <= 0:
                continue

            status = str(row.get("status", ""))
            scen_weight = scenario_weights_dict.get(status, 1.0) if scenario_weights_dict else 1.0
            if scen_weight <= 0:
                continue

            capex_adj = float(capex) * scen_weight
            tot_gdp_adj = float(tot_gdp) * scen_weight
            tot_jobs_adj = float(tot_jobs) * scen_weight
            tot_tax_adj = float(tot_tax) * scen_weight

            start_yr = row.get("construction_start_year")
            end_yr = row.get("construction_end_year")

            # Strictly require verified start year; omit projects without empirical scheduling
            if pd.isna(start_yr) or not start_yr:
                continue
            
            start_yr = int(start_yr)

            if pd.isna(end_yr) or not end_yr or int(end_yr) < start_yr:
                end_yr = start_yr
            else:
                end_yr = int(end_yr)

            duration = max(1, end_yr - start_yr + 1)
            years = list(range(start_yr, end_yr + 1))

            # Compute disbursement weights
            if disbursement_type == DisbursementType.UNIFORM or duration == 1:
                weights = [1.0 / duration] * duration
            else:
                # S-Curve using Beta(2, 2) CDF: I_u(2, 2) = 3u^2 - 2u^3
                weights = []
                for k in range(1, duration + 1):
                    u0 = (k - 1) / duration
                    u1 = k / duration
                    cdf0 = 3 * (u0 ** 2) - 2 * (u0 ** 3)
                    cdf1 = 3 * (u1 ** 2) - 2 * (u1 ** 3)
                    weights.append(cdf1 - cdf0)

            for yr, w in zip(years, weights):
                yearly_records.append({
                    "year": yr,
                    "project_id": row.get("project_id"),
                    "project_name": row.get("project_name"),
                    "sector": row.get("sector"),
                    "province": row.get("province"),
                    "annual_capex_m": capex_adj * w,
                    "annual_gdp_m": tot_gdp_adj * w,
                    "annual_jobs_fte": tot_jobs_adj * w,
                    "annual_tax_m": tot_tax_adj * w,
                })

        if not yearly_records:
            return pd.DataFrame(columns=["year", "annual_capex_m", "annual_gdp_m", "annual_jobs_fte", "annual_tax_m"])

        df_yearly = pd.DataFrame(yearly_records)
        aggregated = df_yearly.groupby("year", as_index=False).agg({
            "annual_capex_m": "sum",
            "annual_gdp_m": "sum",
            "annual_jobs_fte": "sum",
            "annual_tax_m": "sum",
        }).sort_values("year")

        return aggregated
