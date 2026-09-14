"""
Streamlit KPI Scorecard Component.
Renders high-level metrics with clean, modern card styling.
"""

from typing import Optional
import streamlit as st
import pandas as pd
from src.utils.formatting import format_currency, format_jobs, format_number


def render_kpi_cards(df_filtered: pd.DataFrame, scenario_mode: str = "Target Outlook"):
    """Renders 5 top-level KPI summary cards with breakdown of committed vs regulatory pipeline capital and scenario impacts."""
    from src.config import SCENARIO_WEIGHTS
    
    total_projects = len(df_filtered)
    valid_capex_df = df_filtered.dropna(subset=["capex_millions_cad"])
    
    total_capex = valid_capex_df["capex_millions_cad"].sum() if not valid_capex_df.empty else 0.0
    total_gdp = valid_capex_df["total_gdp_m"].sum() if "total_gdp_m" in valid_capex_df.columns else 0.0
    total_jobs = valid_capex_df["total_jobs_fte"].sum() if "total_jobs_fte" in valid_capex_df.columns else 0.0

    # Under construction vs Under regulatory review
    under_construction_capex = valid_capex_df[valid_capex_df["status"] == "Under Construction"]["capex_millions_cad"].sum()
    under_review_capex = valid_capex_df[valid_capex_df["status"] == "Under Regulatory Review"]["capex_millions_cad"].sum()

    # Indigenous Partnered Capital
    indig_mask = (
        (df_filtered["proponent_type"] == "P3_INDIGENOUS") |
        (df_filtered["indigenous_equity_pct"].notna() & (df_filtered["indigenous_equity_pct"] > 0)) |
        (df_filtered["indigenous_partner"].notna() & (df_filtered["indigenous_partner"] != ""))
    )
    indig_capex = valid_capex_df[valid_capex_df["project_id"].isin(df_filtered[indig_mask]["project_id"])]["capex_millions_cad"].sum()
    indig_count = len(df_filtered[indig_mask])

    # Scenario Realization Weighting
    weights_dict = SCENARIO_WEIGHTS.get(scenario_mode, SCENARIO_WEIGHTS["Target Outlook"])
    scenario_capex = sum(
        row["capex_millions_cad"] * weights_dict.get(str(row["status"]), 0.5)
        for _, row in valid_capex_df.iterrows()
    )

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.metric(
            label="Total Mobilized Capital",
            value=format_currency(total_capex),
            delta=f"{format_currency(scenario_capex)} ({scenario_mode.split()[0]} Realized)",
            help=f"Cumulative reported CAPEX for filtered projects. Subtitle shows probability-adjusted capital under '{scenario_mode}'."
        )

    with col2:
        st.metric(
            label="Under Construction (Committed)",
            value=format_currency(under_construction_capex),
            delta=f"{len(df_filtered[df_filtered['status'] == 'Under Construction'])} active projects",
            help="Capital currently deployed in active ground construction."
        )

    with col3:
        st.metric(
            label="Under Regulatory Review (EA)",
            value=format_currency(under_review_capex),
            delta=f"{len(df_filtered[df_filtered['status'] == 'Under Regulatory Review'])} in review",
            delta_color="off",
            help="Prospective capital formally submitted for federal/provincial environmental assessment and regulatory review."
        )

    with col4:
        st.metric(
            label="Indigenous Equity Capital",
            value=format_currency(indig_capex),
            delta=f"{indig_count} partnered projects",
            help="Total capital in projects with verified First Nations or Inuit equity ownership, co-ownership, or joint-venture governance."
        )

    with col5:
        st.metric(
            label="Total Employment Footprint",
            value=f"{int(round(total_jobs)):,} FTEs",
            delta=f"{format_currency(total_gdp)} GDP Footprint",
            help="Full-Time Equivalent (FTE) job-years and Gross Value Added generated across direct, indirect, and induced channels."
        )

