"""
Sidebar Filters and Control Component.
Provides multi-select and slider controls for dynamic dashboard filtering.
"""

from typing import Tuple, Dict, Any, List
import streamlit as st
import pandas as pd
from src.config import PROVINCES_TERRITORIES, STANDARD_SECTORS
from src.models.schema import DisbursementType


def render_sidebar_filters(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Renders filter controls in Streamlit sidebar and returns filtered DataFrame and filter metadata.
    """
    st.sidebar.markdown("## 🔍 Project Filters & Quick Jump")

    # 1. Quick Geographic Preset
    geo_presets = {
        "🇨🇦 All Canada (National)": sorted(list(df["province"].dropna().unique())),
        "📍 Ontario (ON)": ["ON"],
        "📍 British Columbia (BC)": ["BC"],
        "📍 Alberta (AB)": ["AB"],
        "📍 Quebec (QC)": ["QC"],
        "📍 Saskatchewan (SK)": ["SK"],
        "📍 Manitoba (MB)": ["MB"],
        "📍 Atlantic Canada (NB, NS, NL, PE)": ["NB", "NS", "NL", "PE"],
        "📍 Northern Territories (YT, NT, NU)": ["YT", "NT", "NU"],
        "⚙️ Custom Selection": None,
    }

    selected_preset = st.sidebar.selectbox(
        "⚡ Quick Region Focus",
        options=list(geo_presets.keys()),
        index=0,
        help="Quickly filter the entire dashboard to a single province or region in 1 click."
    )

    available_provinces = sorted(list(df["province"].dropna().unique()))
    default_provs = geo_presets[selected_preset] if geo_presets[selected_preset] is not None else available_provinces
    # Intersect with available provinces to prevent KeyError
    default_provs = [p for p in default_provs if p in available_provinces]

    # Province / Territory Multi-Select (auto-filled by preset)
    selected_provinces = st.sidebar.multiselect(
        "Selected Province / Territory",
        options=available_provinces,
        default=default_provs,
        help="Customize specific provinces included in the active view."
    )

    # 2. Sector Quick Preset & Multi-Select
    available_sectors = sorted(list(df["sector"].dropna().unique()))
    selected_sectors = st.sidebar.multiselect(
        "Sector",
        options=available_sectors,
        default=available_sectors,
        help="Filter projects by major economic sector."
    )

    # 3. Proponent Type Multi-Select
    available_proponent_types = sorted(list(df["proponent_type"].dropna().unique()))
    selected_proponent_types = st.sidebar.multiselect(
        "Proponent Type",
        options=available_proponent_types,
        default=available_proponent_types,
        format_func=lambda x: {
            "PUBLIC": "🏛️ Public (Crown / Agency)",
            "PRIVATE": "🏢 Private Corporation",
            "P3_INDIGENOUS": "🤝 P3 / Indigenous Equity",
            "UNKNOWN": "❓ Unclassified",
        }.get(x, x),
        help="Filter by lead entity classification."
    )

    # Specific Proponent Name Search / Multi-Select
    available_proponents = sorted(list(df["proponent_name"].dropna().unique()))
    selected_proponents = st.sidebar.multiselect(
        "Specific Proponent / Company (Optional)",
        options=available_proponents,
        default=[],
        help="Filter for specific organizations (e.g. 'Hydro-Québec', 'Metrolinx', 'BHP', 'Maple Leaf Foods'). Leave empty to include all."
    )

    # 4. Status Multi-Select
    available_statuses = sorted(list(df["status"].dropna().unique()))
    selected_statuses = st.sidebar.multiselect(
        "Project Status & Regulatory Pipeline",
        options=available_statuses,
        default=available_statuses,
        format_func=lambda x: {
            "Under Regulatory Review": "⚖️ Under Regulatory Review (Submitted)",
            "Under Construction": "🚧 Under Construction",
            "Announced / Planning": "📢 Announced / Planning",
            "Completed": "✅ Completed",
            "Suspended / Cancelled": "🛑 Suspended / Cancelled",
        }.get(x, x),
        help="Filter by lifecycle stage, including projects formally submitted for regulatory and environmental review."
    )

    # 5. CAPEX Range Slider
    valid_capex = df["capex_millions_cad"].dropna()
    min_capex = float(valid_capex.min()) if not valid_capex.empty else 0.0
    max_capex = float(valid_capex.max()) if not valid_capex.empty else 50000.0

    capex_range = st.sidebar.slider(
        "Capital Cost Range ($M CAD)",
        min_value=0.0,
        max_value=max(1000.0, max_capex),
        value=(0.0, max(1000.0, max_capex)),
        step=50.0,
        format="$%dM",
        help="Filter by estimated project capital expenditure."
    )

    # 6. Indigenous Equity & Partnership Filter
    only_indigenous = st.sidebar.checkbox(
        "🤝 Indigenous Equity & Partnerships Only",
        value=False,
        help="Filter to show only major capital projects with verified First Nations or Inuit equity ownership or formal joint-venture partnerships."
    )

    # 7. Include Projects with Undisclosed CAPEX
    include_undisclosed = st.sidebar.checkbox(
        "Include Undisclosed CAPEX Projects",
        value=True,
        help="Show projects that do not have published cost figures."
    )

    # 8. Macro Scenario & Multi-Year Disbursement Mode
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📈 Economic & Scenario Modeling")
    
    scenario_mode = st.sidebar.selectbox(
        "⚡ Macro Scenario (TD Supercycle)",
        options=[
            "Target Outlook",
            "Baseline (Committed Only)",
            "Investment Supercycle (High Growth)"
        ],
        index=0,
        help="Model economic realization scenarios based on TD Economics Supercycle framework: Baseline (100% committed Under Construction), Target (balanced pipeline), or Supercycle (maximum conversion)."
    )

    disbursement_mode_str = st.sidebar.selectbox(
        "Disbursement S-Curve Profile",
        options=["S-Curve (Beta Distribution)", "Uniform Distribution"],
        index=0,
        help="Select construction expenditure distribution profile across multi-year project durations."
    )
    disbursement_type = (
        DisbursementType.S_CURVE
        if "Beta" in disbursement_mode_str
        else DisbursementType.UNIFORM
    )

    # Apply Filters
    df_filtered = df.copy()

    if only_indigenous:
        df_filtered = df_filtered[
            (df_filtered["proponent_type"] == "P3_INDIGENOUS") |
            (df_filtered["indigenous_equity_pct"].notna() & (df_filtered["indigenous_equity_pct"] > 0)) |
            (df_filtered["indigenous_partner"].notna() & (df_filtered["indigenous_partner"] != ""))
        ]

    if selected_provinces:
        df_filtered = df_filtered[df_filtered["province"].isin(selected_provinces)]

    if selected_sectors:
        df_filtered = df_filtered[df_filtered["sector"].isin(selected_sectors)]

    if selected_proponent_types:
        df_filtered = df_filtered[df_filtered["proponent_type"].isin(selected_proponent_types)]

    if selected_proponents:
        df_filtered = df_filtered[df_filtered["proponent_name"].isin(selected_proponents)]

    if selected_statuses:
        df_filtered = df_filtered[df_filtered["status"].isin(selected_statuses)]

    if include_undisclosed:
        df_filtered = df_filtered[
            (df_filtered["capex_millions_cad"].isna()) |
            (
                (df_filtered["capex_millions_cad"] >= capex_range[0]) &
                (df_filtered["capex_millions_cad"] <= capex_range[1])
            )
        ]
    else:
        df_filtered = df_filtered[
            (df_filtered["capex_millions_cad"].notna()) &
            (df_filtered["capex_millions_cad"] >= capex_range[0]) &
            (df_filtered["capex_millions_cad"] <= capex_range[1])
        ]

    filter_meta = {
        "selected_provinces": selected_provinces,
        "selected_sectors": selected_sectors,
        "selected_proponent_types": selected_proponent_types,
        "selected_statuses": selected_statuses,
        "capex_range": capex_range,
        "only_indigenous": only_indigenous,
        "scenario_mode": scenario_mode,
        "disbursement_type": disbursement_type,
    }

    return df_filtered, filter_meta
