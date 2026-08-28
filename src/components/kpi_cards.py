"""
Streamlit KPI Scorecard Component.
Renders high-level metrics with clean, modern card styling.
"""

from typing import Optional
import streamlit as st
import pandas as pd
from src.utils.formatting import format_currency, format_jobs, format_number


def render_kpi_cards(df_filtered: pd.DataFrame):
    """Renders 5 top-level KPI summary cards with breakdown of committed vs regulatory pipeline capital."""
    total_projects = len(df_filtered)
    valid_capex_df = df_filtered.dropna(subset=["capex_millions_cad"])
    
    total_capex = valid_capex_df["capex_millions_cad"].sum() if not valid_capex_df.empty else 0.0
    total_gdp = valid_capex_df["total_gdp_m"].sum() if "total_gdp_m" in valid_capex_df.columns else 0.0
    total_jobs = valid_capex_df["total_jobs_fte"].sum() if "total_jobs_fte" in valid_capex_df.columns else 0.0
    total_tax = valid_capex_df["total_tax_m"].sum() if "total_tax_m" in valid_capex_df.columns else 0.0

    # Under construction vs Under regulatory review
    under_construction_capex = valid_capex_df[valid_capex_df["status"] == "Under Construction"]["capex_millions_cad"].sum()
    under_review_capex = valid_capex_df[valid_capex_df["status"] == "Under Regulatory Review"]["capex_millions_cad"].sum()

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.metric(
            label="Total Mobilized Capital",
            value=format_currency(total_capex),
            help="Cumulative reported capital expenditures (CAPEX) for filtered projects."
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
            label="Total GDP Contribution",
            value=format_currency(total_gdp),
            help="Total macroeconomic Gross Value Added footprint (Direct + Indirect + Induced GDP)."
        )

    with col5:
        st.metric(
            label="Total Employment Footprint",
            value=f"{int(round(total_jobs)):,} FTEs",
            help="Full-Time Equivalent (FTE) job-years generated across construction, supply chain, and consumer spending."
        )

