"""
Canada Major Projects Economic Impact & Geospatial Intelligence Dashboard.
Main Streamlit application entry point.
"""

import sys
from pathlib import Path
import streamlit as st
import pandas as pd

# Add project root to sys.path
root_dir = Path(__file__).resolve().parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from src.config import DEFAULT_NRCAN_DATASET, NATIONAL_MULTIPLIERS_PATH, PROVINCIAL_MULTIPLIERS_PATH
from src.pipeline.ingestion import ingest_data_file
from src.pipeline.cleaner import clean_projects_dataframe
from src.pipeline.classifier import ProponentClassifier
from src.models.io_multipliers import MultiplierManager
from src.models.economic_engine import EconomicEngine
from src.components.kpi_cards import render_kpi_cards
from src.components.filters import render_sidebar_filters
from src.components.map_deck import render_map_view
from src.components.charts import (
    render_economic_breakdown_charts,
    render_regional_and_sectoral_charts,
    render_proponent_deepdive_charts,
    render_timeline_trajectory_chart,
    render_project_gantt_chart,
    render_project_timeline_inspector,
    render_active_projects_by_year_view,
    render_provincial_spotlight_view,
    render_sector_spotlight_view,
    render_proponent_spotlight_view,
    render_supercycle_scenario_analysis,
    render_indigenous_reconciliation_spotlight,
)
from src.components.tables import render_project_table


# Set Streamlit Page Configuration
st.set_page_config(
    page_title="Canada Major Projects Intelligence",
    page_icon="🍁",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(show_spinner="Running Ingestion, Cleaning & Economic Multipliers Engine...")
def load_and_process_data(uploaded_file=None) -> pd.DataFrame:
    """Loads, cleans, categorizes, and calculates economic footprints."""
    if uploaded_file is not None:
        raw_df = ingest_data_file(uploaded_file, file_extension=uploaded_file.name.split(".")[-1])
    else:
        raw_df = ingest_data_file(DEFAULT_NRCAN_DATASET)

    # 1. Clean schema
    cleaned_df = clean_projects_dataframe(raw_df)

    # 2. Categorize proponents
    classifier = ProponentClassifier()
    categorized_df = classifier.classify_dataframe(cleaned_df)

    # 3. Compute econometric impacts
    multiplier_mgr = MultiplierManager()
    engine = EconomicEngine(multiplier_mgr)
    enriched_df = engine.calculate_dataframe_impacts(categorized_df)

    return enriched_df


def main():
    st.title("🍁 Canada Major Projects Intelligence & Economic Impact Platform")
    st.markdown(
        "Ingesting, spatially mapping, and assessing the macroeconomic footprint of major capital investments across Canada."
    )

    # Custom Data Upload Expander in Sidebar
    with st.sidebar.expander("📁 Upload Custom Dataset (CSV/XLSX)", expanded=False):
        uploaded_file = st.file_uploader(
            "Upload project inventory",
            type=["csv", "xlsx"],
            help="Upload an updated NRCan, IAAC, or custom capital project dataset."
        )

    # Sync Data Pipeline Button
    if st.sidebar.button("🔄 Sync & Refresh Live Data", help="Re-runs ingestion, cleaning, and economic calculations across all sources."):
        st.cache_data.clear()
        try:
            from scripts.update_projects_pipeline import run_pipeline_update
            summary = run_pipeline_update()
            st.sidebar.success(f"Synced {summary['total_projects']} projects in {summary['duration_seconds']}s!")
        except Exception as e:
            st.sidebar.warning(f"Cache cleared: {e}")
        st.rerun()

    # Load and process data
    try:
        df_processed = load_and_process_data(uploaded_file)
    except Exception as e:
        st.error(f"Error processing dataset: {e}")
        st.stop()

    # Sidebar Filters
    df_filtered, filter_meta = render_sidebar_filters(df_processed)
    scenario_mode = filter_meta.get("scenario_mode", "Target Outlook")

    # Top KPI Metrics Cards (Enhanced with Scenario Realization & Indigenous Capital)
    render_kpi_cards(df_filtered, scenario_mode=scenario_mode)
    st.markdown("---")

    # Navigation Tabs
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "🗺️ Spatial Intelligence",
        "📊 Macroeconomic Impact",
        "⏱️ Project Timelines & Schedules",
        "📍 Provincial, Sector & Proponent Spotlights",
        "📋 Project Registry & Export",
        "📖 Methodology & Multipliers"
    ])

    # TAB 1: Geospatial Intelligence
    with tab1:
        render_map_view(df_filtered)
        st.markdown("---")
        render_regional_and_sectoral_charts(df_filtered)

    # TAB 2: Macroeconomic Impact Analysis
    with tab2:
        st.markdown("### 📈 Macroeconomic Footprint & Multipliers")
        st.caption(
            "Grounded in Statistics Canada Input-Output (I-O) Multipliers (Table 36-10-0013-01 / Supply-Use Tables)."
        )
        render_economic_breakdown_charts(df_filtered)
        st.markdown("---")
        
        # Supercycle Scenario Realization Analysis (TD Framework)
        render_supercycle_scenario_analysis(df_filtered, scenario_mode=scenario_mode)
        st.markdown("---")

        # Calculate Multi-Year Trajectory
        multiplier_mgr = MultiplierManager()
        engine = EconomicEngine(multiplier_mgr)
        trajectory_df = engine.calculate_annual_trajectory(
            df_filtered,
            disbursement_type=filter_meta["disbursement_type"],
            scenario_name=scenario_mode
        )
        render_timeline_trajectory_chart(trajectory_df)

    # TAB 3: Project Timelines & Schedules Deep-Dive
    with tab3:
        st.markdown("### ⏱️ Construction Schedule & Timeline Intelligence")
        st.caption("Chronological project lifecycles, Gantt chart, annual spending curves, and active portfolio analysis.")
        
        multiplier_mgr = MultiplierManager()
        engine = EconomicEngine(multiplier_mgr)
        
        # 1. Gantt Chart
        render_project_gantt_chart(df_filtered)
        st.markdown("---")
        
        # 2. Active Projects by Year Slider
        render_active_projects_by_year_view(df_filtered)
        st.markdown("---")
        
        # 3. Individual Project Timeline Inspector
        render_project_timeline_inspector(
            df_filtered,
            engine=engine,
            disbursement_type=filter_meta["disbursement_type"]
        )

    # TAB 4: Provincial, Sector, Proponent & Indigenous Spotlights
    with tab4:
        st.markdown("### 📍 Targeted Intelligence Spotlight Hub")
        st.caption("Drill down into specific Canadian provinces, economic sectors, corporate/public lead organizations, and Indigenous equity partnerships.")

        subtab_prov, subtab_sec, subtab_prop, subtab_indig, subtab_owner = st.tabs([
            "🍁 Provincial Spotlight (e.g. All Ontario Projects)",
            "⚡ Sector Spotlight",
            "🏢 Proponent Spotlight",
            "🤝 Indigenous Equity & Reconciliation",
            "📊 Macro Ownership Breakdown",
        ])

        with subtab_prov:
            render_provincial_spotlight_view(df_filtered)

        with subtab_sec:
            render_sector_spotlight_view(df_filtered)

        with subtab_prop:
            render_proponent_spotlight_view(df_filtered)

        with subtab_indig:
            render_indigenous_reconciliation_spotlight(df_filtered)

        with subtab_owner:
            render_proponent_deepdive_charts(df_filtered)

    # TAB 5: Project Registry & Data Table
    with tab5:
        render_project_table(df_filtered)

    # TAB 6: Methodology & Evidence-Based Multipliers
    with tab6:
        st.markdown("### 📖 Empirical Methodology & Data Grounding")
        st.markdown("""
        #### 1. Econometric Multipliers Grounding
        This platform translates capital expenditure (CAPEX) into macroeconomic value using **Statistics Canada Input-Output (I-O) Models (Table 36-10-0013-01 / Supply-Use Multipliers)**:
        * **Direct GDP & Jobs:** Generated on-site by prime contractors, engineering firms, and direct project construction labour.
        * **Indirect GDP & Jobs:** Generated upstream through inter-industry supply chains (e.g. Canadian steel, cement, specialized machinery, freight logistics, and professional services).
        * **Induced GDP & Jobs:** Generated when direct and indirect workers spend their earned wages in the broader retail, housing, and consumer economy.
        * **Tax Revenues:** Calculated via direct fiscal yield factors for federal income tax, provincial income tax, GST/HST, and corporate levies.

        #### 2. Multi-Year Construction S-Curve Formulation
        For capital projects spanning multiple years ($T = Y_{\\text{end}} - Y_{\\text{start}} + 1$), annual disbursement $w(t)$ is modeled using a standard construction Beta S-curve ($\alpha=2, \beta=2$):
        $$w(t) = \\int_{\\frac{t-1}{T}}^{\\frac{t}{T}} \\frac{u^{\\alpha-1}(1-u)^{\\beta-1}}{\\text{B}(\\alpha, \\beta)} du = 3\\left(\\frac{t}{T}\\right)^2 - 2\\left(\\frac{t}{T}\\right)^3 - \\left[3\\left(\\frac{t-1}{T}\\right)^2 - 2\\left(\\frac{t-1}{T}\\right)^3\\right]$$
        This accurately captures the engineering reality of early civil mobilization, peak structural construction, and late-stage commissioning.

        #### 3. Proponent Categorization Rules & Precision
        Entities are classified via a 4-tier hierarchy:
        1. **Curated Seed Dictionary (400+ Canadian Entities):** Exact string matching against known federal/provincial Crown corporations, publicly traded entities, and verified Indigenous equity partnerships (Confidence: 1.0).
        2. **Normalized Name Matching:** Punctuation and legal suffix-agnostic matching (Confidence: 0.98).
        3. **Deterministic Regex Rules:** Target patterns for government bodies, transit agencies, utilities, First Nation councils, and P3 consortia (Confidence: 0.85 - 0.95).
        4. **Corporate Form Heuristics:** Standard corporate suffixes (Corp, Inc, Ltd) (Confidence: 0.70).
        """)

        st.markdown("#### Reference Statistics Canada National Multipliers Benchmark")
        if NATIONAL_MULTIPLIERS_PATH.exists():
            nat_df = pd.read_csv(NATIONAL_MULTIPLIERS_PATH)
            st.dataframe(nat_df, use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
