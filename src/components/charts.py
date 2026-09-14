"""
Plotly Visualizations and Analytical Charts Component.
Renders econometric footprints, regional distributions, and multi-year construction timelines.
"""

from typing import Optional
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.config import SECTOR_COLORS_HEX, PROPONENT_COLORS_HEX


def render_economic_breakdown_charts(df: pd.DataFrame):
    """Renders GDP and Employment macroeconomic breakdown charts."""
    valid_df = df.dropna(subset=["capex_millions_cad", "total_gdp_m"]).copy()
    if valid_df.empty:
        st.info("No projects with valid economic impact data in the current filter.")
        return

    # Total Sums
    total_direct_gdp = valid_df["direct_gdp_m"].sum() / 1000.0
    total_indirect_gdp = valid_df["indirect_gdp_m"].sum() / 1000.0
    total_induced_gdp = valid_df["induced_gdp_m"].sum() / 1000.0

    total_direct_jobs = valid_df["direct_jobs_fte"].sum()
    total_indirect_jobs = valid_df["indirect_jobs_fte"].sum()
    total_induced_jobs = valid_df["induced_jobs_fte"].sum()

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 💰 GDP Contribution by Channel ($B CAD)")
        fig_gdp = go.Figure(data=[
            go.Bar(
                name="Direct GDP",
                x=["Macro Footprint"],
                y=[total_direct_gdp],
                marker_color="#0D6EFD",
                text=[f"${total_direct_gdp:.2f}B"],
                textposition="inside"
            ),
            go.Bar(
                name="Indirect GDP (Supply Chain)",
                x=["Macro Footprint"],
                y=[total_indirect_gdp],
                marker_color="#20C997",
                text=[f"${total_indirect_gdp:.2f}B"],
                textposition="inside"
            ),
            go.Bar(
                name="Induced GDP (Wage Re-spending)",
                x=["Macro Footprint"],
                y=[total_induced_gdp],
                marker_color="#FFC107",
                text=[f"${total_induced_gdp:.2f}B"],
                textposition="inside"
            ),
        ])
        fig_gdp.update_layout(
            barmode="stack",
            yaxis_title="GDP Impact ($B CAD)",
            margin=dict(l=20, r=20, t=30, b=20),
            height=320,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_gdp, use_container_width=True)

    with col2:
        st.markdown("#### 👷 Total Employment Impact (FTE Job-Years)")
        fig_jobs = go.Figure(data=[
            go.Bar(
                name="Direct Construction",
                x=["Employment Footprint"],
                y=[total_direct_jobs],
                marker_color="#0D6EFD",
                text=[f"{int(round(total_direct_jobs)):,} FTEs"],
                textposition="inside"
            ),
            go.Bar(
                name="Indirect (Suppliers & Services)",
                x=["Employment Footprint"],
                y=[total_indirect_jobs],
                marker_color="#20C997",
                text=[f"{int(round(total_indirect_jobs)):,} FTEs"],
                textposition="inside"
            ),
            go.Bar(
                name="Induced (Consumer Spending)",
                x=["Employment Footprint"],
                y=[total_induced_jobs],
                marker_color="#FFC107",
                text=[f"{int(round(total_induced_jobs)):,} FTEs"],
                textposition="inside"
            ),
        ])
        fig_jobs.update_layout(
            barmode="stack",
            yaxis_title="Full-Time Equivalents (FTEs)",
            margin=dict(l=20, r=20, t=30, b=20),
            height=320,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_jobs, use_container_width=True)


def render_regional_and_sectoral_charts(df: pd.DataFrame):
    """Renders provincial breakdown and sector donut charts."""
    valid_df = df.dropna(subset=["capex_millions_cad"]).copy()
    if valid_df.empty:
        return

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 🍁 Capital Investment by Province ($B CAD)")
        prov_summary = valid_df.groupby("province", as_index=False).agg({
            "capex_millions_cad": "sum",
            "total_gdp_m": "sum",
            "project_id": "count"
        }).rename(columns={"project_id": "project_count"})
        prov_summary["capex_b"] = prov_summary["capex_millions_cad"] / 1000.0
        prov_summary["gdp_b"] = prov_summary["total_gdp_m"] / 1000.0
        prov_summary = prov_summary.sort_values("capex_b", ascending=True)

        fig_prov = go.Figure()
        fig_prov.add_trace(go.Bar(
            y=prov_summary["province"],
            x=prov_summary["capex_b"],
            name="Total CAPEX ($B)",
            orientation="h",
            marker_color="#0D6EFD"
        ))
        fig_prov.add_trace(go.Bar(
            y=prov_summary["province"],
            x=prov_summary["gdp_b"],
            name="Total GDP Impact ($B)",
            orientation="h",
            marker_color="#198754"
        ))
        fig_prov.update_layout(
            barmode="group",
            xaxis_title="$ Billions CAD",
            yaxis_title="Province / Territory",
            margin=dict(l=20, r=20, t=30, b=20),
            height=360,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_prov, use_container_width=True)

    with col2:
        st.markdown("#### ⚡ Capital Share by Economic Sector")
        sec_summary = valid_df.groupby("sector", as_index=False)["capex_millions_cad"].sum()
        sec_summary["capex_b"] = sec_summary["capex_millions_cad"] / 1000.0

        fig_sec = px.pie(
            sec_summary,
            names="sector",
            values="capex_b",
            hole=0.45,
            color="sector",
            color_discrete_map=SECTOR_COLORS_HEX
        )
        fig_sec.update_traces(
            textposition="inside",
            textinfo="percent+label",
            hoverinfo="label+value+percent",
            hovertemplate="<b>%{label}</b><br>Capital: $%{value:.1f}B CAD<br>Share: %{percent}<extra></extra>"
        )
        fig_sec.update_layout(
            margin=dict(l=20, r=20, t=30, b=20),
            height=360,
            showlegend=False
        )
        st.plotly_chart(fig_sec, use_container_width=True)


def render_proponent_deepdive_charts(df: pd.DataFrame):
    """Renders charts showing proponent ownership dynamics and top corporate actors."""
    valid_df = df.dropna(subset=["capex_millions_cad"]).copy()
    if valid_df.empty:
        return

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 🏛️ Public vs. Private Capital Allocation")
        prop_summary = valid_df.groupby("proponent_type", as_index=False).agg({
            "capex_millions_cad": "sum",
            "project_id": "count"
        })
        prop_summary["capex_b"] = prop_summary["capex_millions_cad"] / 1000.0

        label_map = {
            "PUBLIC": "Public (Crown & Agencies)",
            "PRIVATE": "Private Sector",
            "P3_INDIGENOUS": "P3 / Indigenous Partnerships",
            "UNKNOWN": "Unclassified",
        }
        prop_summary["label"] = prop_summary["proponent_type"].map(lambda x: label_map.get(x, x))

        fig_prop = px.pie(
            prop_summary,
            names="label",
            values="capex_b",
            hole=0.45,
            color="proponent_type",
            color_discrete_map=PROPONENT_COLORS_HEX
        )
        fig_prop.update_traces(
            textposition="inside",
            textinfo="percent+label",
            hovertemplate="<b>%{label}</b><br>Capital: $%{value:.1f}B CAD<br>Share: %{percent}<extra></extra>"
        )
        fig_prop.update_layout(
            margin=dict(l=20, r=20, t=30, b=20),
            height=360,
            showlegend=False
        )
        st.plotly_chart(fig_prop, use_container_width=True)

    with col2:
        st.markdown("#### 🏆 Top 10 Proponents by Mobilized Capital")
        top_proponents = valid_df.groupby(["proponent_name", "proponent_type"], as_index=False)["capex_millions_cad"].sum()
        top_proponents["capex_b"] = top_proponents["capex_millions_cad"] / 1000.0
        top_proponents = top_proponents.sort_values("capex_b", ascending=True).tail(10)

        fig_top = px.bar(
            top_proponents,
            x="capex_b",
            y="proponent_name",
            orientation="h",
            color="proponent_type",
            color_discrete_map=PROPONENT_COLORS_HEX,
            labels={"capex_b": "Capital ($B CAD)", "proponent_name": "Proponent"}
        )
        fig_top.update_layout(
            margin=dict(l=20, r=20, t=30, b=20),
            height=360,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_top, use_container_width=True)


def render_timeline_trajectory_chart(trajectory_df: pd.DataFrame):
    """Renders multi-year time-series trajectory of capital disbursement and annual GDP."""
    if trajectory_df.empty:
        st.info("No projects with verified construction schedules available in the current filter selection.")
        return

    st.markdown("#### 📅 Aggregate Construction Expenditure & Annualized GDP Trajectory")
    st.caption("Calculated strictly across projects with verified construction start and completion schedules.")
    
    fig = go.Figure()

    # Annual CAPEX bar
    fig.add_trace(go.Bar(
        x=trajectory_df["year"],
        y=trajectory_df["annual_capex_m"] / 1000.0,
        name="Annual CAPEX Disbursed ($B CAD)",
        marker_color="#0D6EFD",
        opacity=0.8
    ))

    # Annual GDP line
    fig.add_trace(go.Scatter(
        x=trajectory_df["year"],
        y=trajectory_df["annual_gdp_m"] / 1000.0,
        name="Annual Total GDP Generated ($B CAD)",
        line=dict(color="#198754", width=3),
        mode="lines+markers"
    ))

    # Annual Taxes line
    fig.add_trace(go.Scatter(
        x=trajectory_df["year"],
        y=trajectory_df["annual_tax_m"] / 1000.0,
        name="Annual Tax Receipts ($B CAD)",
        line=dict(color="#FD7E14", width=2, dash="dash"),
        mode="lines+markers"
    ))

    fig.update_layout(
        xaxis=dict(title="Calendar Year", dtick=1),
        yaxis=dict(title="$ Billions CAD"),
        margin=dict(l=20, r=20, t=30, b=20),
        height=380,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified"
    )
    st.plotly_chart(fig, use_container_width=True)


def render_project_gantt_chart(df: pd.DataFrame):
    """
    Renders an interactive Gantt chart of individual project construction schedules.
    """
    st.markdown("#### ⏱️ Project-by-Project Construction Schedules (Gantt View)")
    
    # Filter projects with verified schedule
    schedule_df = df.dropna(subset=["construction_start_year", "construction_end_year"]).copy()
    if schedule_df.empty:
        st.warning("⚠️ No projects with verified start and completion years in the current filter.")
        return

    schedule_df["start_year"] = schedule_df["construction_start_year"].astype(int)
    schedule_df["end_year"] = schedule_df["construction_end_year"].astype(int)
    schedule_df["duration_years"] = schedule_df["end_year"] - schedule_df["start_year"] + 1

    # Options
    gantt_col1, gantt_col2, gantt_col3 = st.columns([2, 2, 2])
    with gantt_col1:
        color_by = st.selectbox(
            "Color Schedule By",
            options=["Sector", "Proponent Type", "Status"],
            key="gantt_color_by"
        )
    with gantt_col2:
        sort_by = st.selectbox(
            "Sort Schedule By",
            options=["Start Year (Chronological)", "CAPEX (Descending)", "Duration (Descending)"],
            key="gantt_sort_by"
        )
    with gantt_col3:
        max_projects = st.slider(
            "Max Projects to Display",
            min_value=10,
            max_value=min(60, len(schedule_df)),
            value=min(25, len(schedule_df)),
            key="gantt_max_projects"
        )

    # Sort
    if sort_by == "Start Year (Chronological)":
        schedule_df = schedule_df.sort_values(["start_year", "end_year"], ascending=[True, True])
    elif sort_by == "CAPEX (Descending)":
        schedule_df = schedule_df.sort_values("capex_millions_cad", ascending=False)
    else:
        schedule_df = schedule_df.sort_values("duration_years", ascending=False)

    display_subset = schedule_df.head(max_projects).copy()
    # Reverse so top projects appear at top of horizontal bar chart
    display_subset = display_subset.iloc[::-1]

    color_col_map = {
        "Sector": "sector",
        "Proponent Type": "proponent_type",
        "Status": "status",
    }
    target_color_col = color_col_map[color_by]

    fig = go.Figure()

    for _, row in display_subset.iterrows():
        p_name = row["project_name"]
        start = row["start_year"]
        duration = row["duration_years"]
        capex = row.get("capex_millions_cad")
        capex_str = f"${capex:,.1f}M CAD" if pd.notna(capex) else "Not Disclosed"
        prop = row["proponent_name"]
        sec = row["sector"]
        status = row["status"]
        stage = row.get("stage", status)

        # Base color
        if color_by == "Sector":
            color = SECTOR_COLORS_HEX.get(sec, "#7F7F7F")
        elif color_by == "Proponent Type":
            color = PROPONENT_COLORS_HEX.get(row.get("proponent_type"), "#6C757D")
        else:
            status_colors = {
                "Under Construction": "#0D6EFD",
                "Announced": "#FD7E14",
                "Completed": "#198754",
                "Suspended/Cancelled": "#DC3545",
            }
            color = status_colors.get(status, "#6C757D")

        hover_text = (
            f"<b>{p_name}</b><br>"
            f"Proponent: {prop}<br>"
            f"Sector: {sec}<br>"
            f"Status: {status} ({stage})<br>"
            f"Schedule: {start} – {row['end_year']} ({duration} yrs)<br>"
            f"CAPEX: {capex_str}"
        )

        fig.add_trace(go.Bar(
            y=[p_name],
            x=[duration],
            base=[start],
            orientation="h",
            name=str(row[target_color_col]),
            marker_color=color,
            hovertemplate=hover_text + "<extra></extra>",
            showlegend=False
        ))

    min_yr = int(display_subset["start_year"].min()) - 1
    max_yr = int(display_subset["end_year"].max()) + 1

    fig.update_layout(
        barmode="overlay",
        xaxis=dict(
            title="Timeline (Calendar Year)",
            range=[min_yr, max_yr],
            dtick=1,
            gridcolor="#e2e8f0"
        ),
        yaxis=dict(
            title="",
            tickfont=dict(size=11)
        ),
        margin=dict(l=20, r=20, t=30, b=20),
        height=max(400, max_projects * 22),
    )
    st.plotly_chart(fig, use_container_width=True)


def render_project_timeline_inspector(df: pd.DataFrame, engine, disbursement_type):
    """
    Provides a deep drilldown inspector for individual project schedules and annual disbursements.
    """
    st.markdown("#### 🔍 Project-Level Schedule & Disbursement Inspector")

    valid_schedule = df.dropna(subset=["construction_start_year", "construction_end_year"]).copy()
    if valid_schedule.empty:
        st.info("No projects with verified schedules available.")
        return

    project_list = sorted(valid_schedule["project_name"].unique())
    selected_project_name = st.selectbox(
        "Select Project to Inspect Detailed Schedule & Annual Disbursed Impact",
        options=project_list,
        index=0
    )

    proj_row = valid_schedule[valid_schedule["project_name"] == selected_project_name].iloc[0]

    start_yr = int(proj_row["construction_start_year"])
    end_yr = int(proj_row["construction_end_year"])
    duration = max(1, end_yr - start_yr + 1)
    capex = proj_row.get("capex_millions_cad")
    tot_gdp = proj_row.get("total_gdp_m")
    tot_jobs = proj_row.get("total_jobs_fte")
    tot_tax = proj_row.get("total_tax_m")

    # Metadata cards
    pcol1, pcol2, pcol3, pcol4 = st.columns(4)
    with pcol1:
        st.metric("Construction Schedule", f"{start_yr} – {end_yr}", f"{duration} Years Duration")
    with pcol2:
        st.metric("Total Project CAPEX", f"${capex:,.1f}M CAD" if pd.notna(capex) else "Not Disclosed")
    with pcol3:
        st.metric("Total GDP Contribution", f"${tot_gdp:,.1f}M CAD" if pd.notna(tot_gdp) else "N/A")
    with pcol4:
        st.metric("Total FTE Employment", f"{int(round(tot_jobs)):,} FTEs" if pd.notna(tot_jobs) else "N/A")

    # Project Description & Proponent
    st.markdown(f"""
    * **Lead Proponent:** `{proj_row['proponent_name']}` ({proj_row['proponent_type']})
    * **Sector / Subsector:** `{proj_row['sector']}` / `{proj_row['subsector']}`
    * **Jurisdiction:** `{proj_row['province']}` | **Current Stage:** `{proj_row.get('stage', proj_row['status'])}`
    * **Project Scope:** {proj_row.get('description', 'No narrative scope available.')}
    """)

    # Year-by-year breakdown calculation
    years = list(range(start_yr, end_yr + 1))
    if duration == 1 or disbursement_type.value == "Uniform":
        weights = [1.0 / duration] * duration
    else:
        weights = []
        for k in range(1, duration + 1):
            u0 = (k - 1) / duration
            u1 = k / duration
            cdf0 = 3 * (u0 ** 2) - 2 * (u0 ** 3)
            cdf1 = 3 * (u1 ** 2) - 2 * (u1 ** 3)
            weights.append(cdf1 - cdf0)

    annual_data = []
    for yr, w in zip(years, weights):
        ann_capex = capex * w if pd.notna(capex) else 0.0
        ann_gdp = tot_gdp * w if pd.notna(tot_gdp) else 0.0
        ann_jobs = tot_jobs * w if pd.notna(tot_jobs) else 0.0
        ann_tax = tot_tax * w if pd.notna(tot_tax) else 0.0

        annual_data.append({
            "Calendar Year": yr,
            "Disbursement Weight (%)": f"{w * 100:.1f}%",
            "Annual CAPEX ($M CAD)": ann_capex,
            "Annual GDP Impact ($M CAD)": ann_gdp,
            "Annual Employment (FTE)": int(round(ann_jobs)),
            "Annual Tax Receipts ($M CAD)": ann_tax,
        })

    annual_df = pd.DataFrame(annual_data)

    split_c1, split_c2 = st.columns([3, 2])
    with split_c1:
        st.markdown("##### 📊 Annualized Economic Contribution Schedule")
        st.dataframe(
            annual_df,
            hide_index=True,
            use_container_width=True,
            column_config={
                "Annual CAPEX ($M CAD)": st.column_config.NumberColumn(format="$%.1f M"),
                "Annual GDP Impact ($M CAD)": st.column_config.NumberColumn(format="$%.1f M"),
                "Annual Tax Receipts ($M CAD)": st.column_config.NumberColumn(format="$%.1f M"),
            }
        )

    with split_c2:
        st.markdown("##### 📈 Annual Capital Disbursement Profile")
        fig_ann = go.Figure()
        fig_ann.add_trace(go.Bar(
            x=annual_df["Calendar Year"],
            y=annual_df["Annual CAPEX ($M CAD)"],
            name="Annual CAPEX ($M)",
            marker_color="#0D6EFD"
        ))
        fig_ann.add_trace(go.Scatter(
            x=annual_df["Calendar Year"],
            y=annual_df["Annual GDP Impact ($M CAD)"],
            name="Annual GDP ($M)",
            line=dict(color="#198754", width=2)
        ))
        fig_ann.update_layout(
            margin=dict(l=20, r=20, t=30, b=20),
            height=260,
            xaxis=dict(dtick=1),
            yaxis_title="$ Millions CAD",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_ann, use_container_width=True)


def render_active_projects_by_year_view(df: pd.DataFrame):
    """
    Renders an interactive explorer to see all active projects under construction in any specific year.
    """
    st.markdown("#### 📅 Active Construction Portfolio by Calendar Year")

    valid_schedule = df.dropna(subset=["construction_start_year", "construction_end_year"]).copy()
    if valid_schedule.empty:
        return

    min_yr = int(valid_schedule["construction_start_year"].min())
    max_yr = int(valid_schedule["construction_end_year"].max())

    selected_year = st.slider(
        "Select Target Calendar Year to Inspect Active Projects",
        min_value=min_yr,
        max_value=max_yr,
        value=2025,
        step=1,
        help="Inspect all projects that are under active construction or execution in this specific calendar year."
    )

    # Active projects in selected_year
    active_in_year = valid_schedule[
        (valid_schedule["construction_start_year"].astype(int) <= selected_year) &
        (valid_schedule["construction_end_year"].astype(int) >= selected_year)
    ].copy()

    active_count = len(active_in_year)
    active_capex = active_in_year["capex_millions_cad"].sum()

    st.markdown(f"In **{selected_year}**, there are **{active_count}** active major capital projects representing **${active_capex / 1000.0:.2f} Billion CAD** in cumulative mobilized capital.")

    if not active_in_year.empty:
        active_display = active_in_year[[
            "project_name",
            "proponent_name",
            "sector",
            "province",
            "capex_millions_cad",
            "status",
            "construction_start_year",
            "construction_end_year",
        ]].copy()
        active_display.columns = [
            "Project Name",
            "Proponent",
            "Sector",
            "Province",
            "Total CAPEX ($M CAD)",
            "Status",
            "Start Year",
            "End Year",
        ]
        st.dataframe(
            active_display,
            hide_index=True,
            use_container_width=True,
            column_config={
                "Total CAPEX ($M CAD)": st.column_config.NumberColumn(format="$%.1f M"),
            }
        )


def render_provincial_spotlight_view(df: pd.DataFrame):
    """
    Renders an in-depth Provincial & Territorial Dossier for any selected Canadian jurisdiction.
    """
    st.markdown("#### 📍 Provincial & Territorial Intelligence Dossier")

    prov_list = sorted(list(df["province"].dropna().unique()))
    prov_names = {
        "AB": "Alberta (AB)",
        "BC": "British Columbia (BC)",
        "MB": "Manitoba (MB)",
        "NB": "New Brunswick (NB)",
        "NL": "Newfoundland and Labrador (NL)",
        "NS": "Nova Scotia (NS)",
        "NT": "Northwest Territories (NT)",
        "NU": "Nunavut (NU)",
        "ON": "Ontario (ON)",
        "PE": "Prince Edward Island (PE)",
        "QC": "Quebec (QC)",
        "SK": "Saskatchewan (SK)",
        "YT": "Yukon (YT)",
    }

    # Find index of ON if available
    default_idx = prov_list.index("ON") if "ON" in prov_list else 0

    selected_prov = st.selectbox(
        "Select Province / Territory to Drill Down",
        options=prov_list,
        index=default_idx,
        format_func=lambda x: prov_names.get(x, x),
        key="spotlight_prov_select"
    )

    prov_df = df[df["province"] == selected_prov].copy()
    if prov_df.empty:
        st.info(f"No projects found in {prov_names.get(selected_prov, selected_prov)}.")
        return

    valid_capex = prov_df.dropna(subset=["capex_millions_cad"])
    total_capex = valid_capex["capex_millions_cad"].sum()
    total_gdp = valid_capex["total_gdp_m"].sum()
    total_jobs = valid_capex["total_jobs_fte"].sum()
    total_tax = valid_capex["total_tax_m"].sum()
    prov_tax = valid_capex["prov_tax_m"].sum()

    st.markdown(f"### 🇨🇦 {prov_names.get(selected_prov, selected_prov)} Capital Portfolio")

    # Metrics
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric("Total Mobilized Capital", f"${total_capex / 1000.0:.2f}B CAD", f"{len(prov_df)} Projects")
    with k2:
        st.metric("Total GDP Contribution", f"${total_gdp / 1000.0:.2f}B CAD")
    with k3:
        st.metric("Total Jobs Generated", f"{int(round(total_jobs)):,} FTEs")
    with k4:
        st.metric("Provincial Tax Yield", f"${prov_tax:.1f}M CAD", f"Total Taxes: ${total_tax:.1f}M")

    # Split: Sector distribution and Status breakdown
    sc1, sc2 = st.columns(2)
    with sc1:
        st.markdown("##### ⚡ Sector Breakdown in " + selected_prov)
        sec_agg = valid_capex.groupby("sector", as_index=False)["capex_millions_cad"].sum()
        sec_agg["capex_b"] = sec_agg["capex_millions_cad"] / 1000.0
        fig_p_sec = px.pie(
            sec_agg,
            names="sector",
            values="capex_b",
            hole=0.4,
            color="sector",
            color_discrete_map=SECTOR_COLORS_HEX
        )
        fig_p_sec.update_layout(margin=dict(l=10, r=10, t=25, b=10), height=280)
        st.plotly_chart(fig_p_sec, use_container_width=True)

    with sc2:
        st.markdown("##### 🚦 Project Lifecycle Status in " + selected_prov)
        status_agg = prov_df.groupby("status", as_index=False)["project_id"].count().rename(columns={"project_id": "count"})
        fig_p_stat = px.bar(
            status_agg,
            x="status",
            y="count",
            color="status",
            labels={"count": "Number of Projects", "status": "Status"},
            color_discrete_map={
                "Under Construction": "#0D6EFD",
                "Under Regulatory Review": "#6F42C1",
                "Announced / Planning": "#FD7E14",
                "Completed": "#198754",
            }
        )
        fig_p_stat.update_layout(margin=dict(l=10, r=10, t=25, b=10), height=280, showlegend=False)
        st.plotly_chart(fig_p_stat, use_container_width=True)

    # Detailed Table for this Province
    st.markdown(f"##### 📋 Projects Located in {prov_names.get(selected_prov, selected_prov)}")
    prov_display = prov_df[[
        "project_name",
        "proponent_name",
        "proponent_type",
        "sector",
        "subsector",
        "capex_millions_cad",
        "status",
        "stage",
        "construction_start_year",
        "construction_end_year",
    ]].copy()
    prov_display.columns = [
        "Project Name",
        "Proponent",
        "Proponent Type",
        "Sector",
        "Sub-Sector",
        "CAPEX ($M CAD)",
        "Status",
        "Stage",
        "Start Year",
        "End Year",
    ]
    st.dataframe(
        prov_display,
        hide_index=True,
        use_container_width=True,
        column_config={
            "CAPEX ($M CAD)": st.column_config.NumberColumn(format="$%.1f M"),
        }
    )


def render_sector_spotlight_view(df: pd.DataFrame):
    """
    Renders an in-depth Sector Dossier for any selected economic sector.
    """
    st.markdown("#### ⚡ Economic Sector Intelligence Dossier")

    sec_list = sorted(list(df["sector"].dropna().unique()))
    selected_sec = st.selectbox(
        "Select Sector to Drill Down",
        options=sec_list,
        index=0,
        key="spotlight_sector_select"
    )

    sec_df = df[df["sector"] == selected_sec].copy()
    if sec_df.empty:
        st.info(f"No projects found in {selected_sec}.")
        return

    valid_capex = sec_df.dropna(subset=["capex_millions_cad"])
    total_capex = valid_capex["capex_millions_cad"].sum()
    total_gdp = valid_capex["total_gdp_m"].sum()
    total_jobs = valid_capex["total_jobs_fte"].sum()

    st.markdown(f"### 🏭 {selected_sec} Capital & Economic Footprint")

    # Metrics
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric("Total Mobilized Capital", f"${total_capex / 1000.0:.2f}B CAD", f"{len(sec_df)} Projects")
    with k2:
        st.metric("Total GDP Contribution", f"${total_gdp / 1000.0:.2f}B CAD")
    with k3:
        st.metric("Total Jobs Generated", f"{int(round(total_jobs)):,} FTEs")
    with k4:
        st.metric("Average Project Size", f"${(total_capex / len(valid_capex)):.1f}M CAD" if len(valid_capex) > 0 else "N/A")

    # Split: Geographic distribution of this sector across provinces
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("##### 🍁 Provincial Distribution of " + selected_sec)
        prov_agg = valid_capex.groupby("province", as_index=False)["capex_millions_cad"].sum()
        prov_agg["capex_b"] = prov_agg["capex_millions_cad"] / 1000.0
        fig_sec_prov = px.bar(
            prov_agg.sort_values("capex_b", ascending=True),
            x="capex_b",
            y="province",
            orientation="h",
            labels={"capex_b": "Capital ($B CAD)", "province": "Province"}
        )
        fig_sec_prov.update_layout(margin=dict(l=10, r=10, t=25, b=10), height=280)
        st.plotly_chart(fig_sec_prov, use_container_width=True)

    with c2:
        st.markdown("##### 🏢 Proponent Type Share in " + selected_sec)
        prop_agg = valid_capex.groupby("proponent_type", as_index=False)["capex_millions_cad"].sum()
        prop_agg["capex_b"] = prop_agg["capex_millions_cad"] / 1000.0
        fig_sec_prop = px.pie(
            prop_agg,
            names="proponent_type",
            values="capex_b",
            hole=0.4,
            color="proponent_type",
            color_discrete_map=PROPONENT_COLORS_HEX
        )
        fig_sec_prop.update_layout(margin=dict(l=10, r=10, t=25, b=10), height=280)
        st.plotly_chart(fig_sec_prop, use_container_width=True)


def render_proponent_spotlight_view(df: pd.DataFrame):
    """
    Renders an in-depth Proponent Dossier for any selected lead organization.
    """
    st.markdown("#### 🏢 Proponent & Corporate Investor Dossier")

    prop_list = sorted(list(df["proponent_name"].dropna().unique()))
    selected_prop = st.selectbox(
        "Select Lead Organization / Proponent",
        options=prop_list,
        index=0,
        key="spotlight_proponent_select"
    )

    prop_df = df[df["proponent_name"] == selected_prop].copy()
    if prop_df.empty:
        return

    valid_capex = prop_df.dropna(subset=["capex_millions_cad"])
    total_capex = valid_capex["capex_millions_cad"].sum()
    total_gdp = valid_capex["total_gdp_m"].sum()
    total_jobs = valid_capex["total_jobs_fte"].sum()
    ptype = prop_df.iloc[0]["proponent_type"]

    st.markdown(f"### 🏢 {selected_prop} (`{ptype}`)")

    pk1, pk2, pk3, pk4 = st.columns(4)
    with pk1:
        st.metric("Total Capital Mobilized", f"${total_capex / 1000.0:.2f}B CAD" if total_capex >= 1000 else f"${total_capex:.1f}M CAD")
    with pk2:
        st.metric("Total Projects", f"{len(prop_df)} Projects")
    with pk3:
        st.metric("Est. Total GDP Footprint", f"${total_gdp / 1000.0:.2f}B CAD" if total_gdp >= 1000 else f"${total_gdp:.1f}M CAD")
    with pk4:
        st.metric("Est. Total Employment", f"{int(round(total_jobs)):,} FTEs")

    st.markdown("##### 📋 Projects Owned / Operated by " + selected_prop)
    prop_display = prop_df[[
        "project_name",
        "sector",
        "subsector",
        "province",
        "capex_millions_cad",
        "status",
        "stage",
        "construction_start_year",
        "construction_end_year",
    ]].copy()
    prop_display.columns = [
        "Project Name",
        "Sector",
        "Sub-Sector",
        "Province",
        "CAPEX ($M CAD)",
        "Status",
        "Stage",
        "Start Year",
        "End Year",
    ]
    st.dataframe(
        prop_display,
        hide_index=True,
        use_container_width=True,
        column_config={
            "CAPEX ($M CAD)": st.column_config.NumberColumn(format="$%.1f M"),
        }
    )


def render_supercycle_scenario_analysis(df: pd.DataFrame, scenario_mode: str = "Target Outlook"):
    """
    Renders macroeconomic comparison chart inspired by TD Economics Supercycle Report.
    Compares Baseline, Target, and High Investment Supercycle realization wedges.
    """
    from src.config import SCENARIO_WEIGHTS
    valid_df = df.dropna(subset=["capex_millions_cad"]).copy()
    if valid_df.empty:
        st.info("No projects with valid CAPEX data available for scenario modeling.")
        return

    st.markdown("### 🚀 Macroeconomic Scenario Analysis (TD Economics Supercycle Framework)")
    st.markdown(
        """
        *Inspired by TD Economics' August 2026 report (**'Triggering a Canadian Investment Supercycle'** by Beata Caranci & Derek Burleton).*  
        Compares Canada's **Baseline** investment trajectory (committed construction only) against the **Target Outlook** and **High Investment Supercycle** (full regulatory conversion + private capital flywheel).
        """
    )

    scenario_results = []
    for sc_name, weights in SCENARIO_WEIGHTS.items():
        w_capex = sum(row["capex_millions_cad"] * weights.get(str(row["status"]), 0.5) for _, row in valid_df.iterrows())
        w_gdp = sum(row.get("total_gdp_m", 0.0) * weights.get(str(row["status"]), 0.5) for _, row in valid_df.iterrows())
        w_jobs = sum(row.get("total_jobs_fte", 0.0) * weights.get(str(row["status"]), 0.5) for _, row in valid_df.iterrows())
        scenario_results.append({
            "Scenario": sc_name,
            "Realized CAPEX ($B)": round(w_capex / 1000.0, 1),
            "Realized GDP ($B)": round(w_gdp / 1000.0, 1),
            "FTE Employment": int(round(w_jobs)),
        })

    sc_df = pd.DataFrame(scenario_results)

    # Calculate Incremental Supercycle Upside Wedge
    baseline_gdp = sc_df.loc[sc_df["Scenario"].str.startswith("Baseline"), "Realized GDP ($B)"].values[0]
    supercycle_gdp = sc_df.loc[sc_df["Scenario"].str.startswith("Investment Supercycle"), "Realized GDP ($B)"].values[0]
    gdp_wedge = supercycle_gdp - baseline_gdp

    baseline_jobs = sc_df.loc[sc_df["Scenario"].str.startswith("Baseline"), "FTE Employment"].values[0]
    supercycle_jobs = sc_df.loc[sc_df["Scenario"].str.startswith("Investment Supercycle"), "FTE Employment"].values[0]
    jobs_wedge = supercycle_jobs - baseline_jobs

    sc1, sc2, sc3, sc4 = st.columns(4)
    with sc1:
        st.metric("Active Scenario", scenario_mode)
    with sc2:
        st.metric("Baseline GDP (Committed)", f"${baseline_gdp:.1f}B CAD")
    with sc3:
        st.metric("Supercycle GDP Upside", f"${supercycle_gdp:.1f}B CAD", delta=f"+${gdp_wedge:.1f}B Wedge")
    with sc4:
        st.metric("Supercycle Job Creation Wedge", f"{supercycle_jobs:,} FTEs", delta=f"+{jobs_wedge:,} Jobs")

    # Grouped Bar Chart of Scenarios
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=sc_df["Scenario"],
        y=sc_df["Realized CAPEX ($B)"],
        name="Realized CAPEX ($B CAD)",
        marker_color="#0D6EFD",
        text=[f"${v:.1f}B" for v in sc_df["Realized CAPEX ($B)"]],
        textposition="outside"
    ))
    fig.add_trace(go.Bar(
        x=sc_df["Scenario"],
        y=sc_df["Realized GDP ($B)"],
        name="Macroeconomic GDP Contribution ($B CAD)",
        marker_color="#198754",
        text=[f"${v:.1f}B" for v in sc_df["Realized GDP ($B)"]],
        textposition="outside"
    ))

    fig.update_layout(
        title="<b>Macro Scenario Realization: Capital Mobilization vs. GDP Yield ($B CAD)</b>",
        barmode="group",
        yaxis_title="Billions of $CAD",
        height=400,
        margin=dict(l=20, r=20, t=50, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig, use_container_width=True)


def render_indigenous_reconciliation_spotlight(df: pd.DataFrame):
    """
    Renders dedicated spotlight analysis on Indigenous equity ownership, First Nations partnerships,
    and economic reconciliation across major Canadian projects.
    """
    indig_mask = (
        (df["proponent_type"] == "P3_INDIGENOUS") |
        (df["indigenous_equity_pct"].notna() & (df["indigenous_equity_pct"] > 0)) |
        (df["indigenous_partner"].notna() & (df["indigenous_partner"] != ""))
    )
    indig_df = df[indig_mask].copy()

    if indig_df.empty:
        st.info("No projects matching Indigenous equity criteria found in current filters.")
        return

    st.markdown("### 🤝 Indigenous Equity & Economic Reconciliation Spotlight")
    st.markdown(
        """
        *Tracking verified First Nations and Inuit equity ownership, co-ownership, and joint governance partnerships across Canada's capital asset portfolio.*  
        As highlighted by economists and policy leaders, **direct Indigenous equity participation** has become the defining prerequisite for major infrastructure and resource project realization.
        """
    )

    valid_capex = indig_df.dropna(subset=["capex_millions_cad"])
    total_capex = valid_capex["capex_millions_cad"].sum()
    total_gdp = valid_capex["total_gdp_m"].sum() if "total_gdp_m" in valid_capex.columns else 0.0
    total_jobs = valid_capex["total_jobs_fte"].sum() if "total_jobs_fte" in valid_capex.columns else 0.0

    known_equity = indig_df.dropna(subset=["indigenous_equity_pct"])
    avg_equity = known_equity["indigenous_equity_pct"].mean() if not known_equity.empty else 0.0

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric("Indigenous Capital Mobilized", f"${total_capex / 1000.0:.2f}B CAD" if total_capex >= 1000 else f"${total_capex:.1f}M CAD")
    with k2:
        st.metric("Partnered Mega-Projects", f"{len(indig_df)} Projects")
    with k3:
        st.metric("Avg First Nations Equity Stake", f"{avg_equity:.1f}%")
    with k4:
        st.metric("FTE Employment Generated", f"{int(round(total_jobs)):,} FTEs")

    # Chart of Indigenous Equity Stakes (%)
    col_chart, col_sec = st.columns([3, 2])

    with col_chart:
        st.markdown("##### 📊 Documented Indigenous Equity Ownership (%)")
        chart_df = known_equity.sort_values("indigenous_equity_pct", ascending=True)
        if not chart_df.empty:
            fig_eq = go.Figure()
            fig_eq.add_trace(go.Bar(
                y=chart_df["project_name"].apply(lambda x: x[:35] + ("..." if len(x) > 35 else "")),
                x=chart_df["indigenous_equity_pct"],
                orientation="h",
                marker_color="#198754",
                text=[f"{pct:.1f}%" for pct in chart_df["indigenous_equity_pct"]],
                textposition="outside"
            ))
            fig_eq.update_layout(
                xaxis_title="Indigenous Equity Stake (%)",
                xaxis=dict(range=[0, 115]),
                height=340,
                margin=dict(l=10, r=20, t=20, b=20)
            )
            st.plotly_chart(fig_eq, use_container_width=True)

    with col_sec:
        st.markdown("##### 🥧 Indigenous Capital by Sector")
        sec_agg = valid_capex.groupby("sector", as_index=False)["capex_millions_cad"].sum()
        fig_pie = go.Figure(data=[go.Pie(
            labels=sec_agg["sector"],
            values=sec_agg["capex_millions_cad"],
            hole=0.45,
            marker_colors=["#2CA02C", "#1F77B4", "#FF7F0E", "#9467BD", "#8C564B"]
        )])
        fig_pie.update_layout(
            height=340,
            margin=dict(l=10, r=10, t=20, b=20),
            legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5)
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    # Detailed Indigenous Project Roster
    st.markdown("##### 📜 Verified Indigenous Partnerships & Equity Dossier")
    display_cols = [
        "project_name",
        "indigenous_partner",
        "indigenous_equity_pct",
        "province",
        "sector",
        "capex_millions_cad",
        "status",
        "stage",
    ]
    avail_cols = [c for c in display_cols if c in indig_df.columns]
    table_view = indig_df[avail_cols].copy()
    table_view.columns = [
        "Project Name",
        "First Nation / Inuit Partner",
        "Indigenous Equity (%)",
        "Prov",
        "Sector",
        "CAPEX ($M CAD)",
        "Status",
        "Stage",
    ]

    st.dataframe(
        table_view,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Indigenous Equity (%)": st.column_config.NumberColumn(format="%.1f%%"),
            "CAPEX ($M CAD)": st.column_config.NumberColumn(format="$%.1f M"),
        }
    )



