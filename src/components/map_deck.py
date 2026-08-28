"""
PyDeck Geospatial Visualization Component.
Renders interactive 2D/3D map layers with project scaling, proponent color encodings, and rich tooltips.
"""

from typing import Dict, Any
import math
import streamlit as st
import pandas as pd
import pydeck as pdk

from src.config import PROPONENT_COLORS_RGB, SECTOR_COLORS_HEX
from src.utils.url_resolver import resolve_verified_project_link


def hex_to_rgb(hex_str: str, alpha: int = 200) -> list:
    """Converts a hex color string to [R, G, B, A]."""
    hex_str = hex_str.lstrip("#")
    r = int(hex_str[0:2], 16)
    g = int(hex_str[2:4], 16)
    b = int(hex_str[4:6], 16)
    return [r, g, b, alpha]


def render_map_view(df: pd.DataFrame):
    """Renders the interactive PyDeck map container with controls and tooltips."""
    st.markdown("### 🗺️ Geospatial Project Distribution")

    # Map options bar
    map_col1, map_col2, map_col3 = st.columns([2, 2, 2])
    with map_col1:
        color_mode = st.selectbox(
            "Color Points By",
            options=["Proponent Type", "Sector"],
            index=0
        )
    with map_col2:
        layer_mode = st.selectbox(
            "Map Layer View",
            options=["Project Markers (Scatter)", "Capital Density (Hexagon Grid)"],
            index=0
        )
    with map_col3:
        map_style = st.selectbox(
            "Map Theme",
            options=["Carto Positron (Light)", "Dark", "Satellite"],
            index=0
        )

    # Filter out records without valid coordinates
    map_df = df.dropna(subset=["latitude", "longitude"]).copy()
    if map_df.empty:
        st.warning("⚠️ No valid geospatial coordinates found for current filter selection.")
        return

    # Calculate radius and RGB colors for each point
    radii = []
    colors = []
    formatted_capex = []
    formatted_gdp = []
    formatted_jobs = []

    for _, row in map_df.iterrows():
        capex = row.get("capex_millions_cad")
        if pd.notna(capex) and float(capex) > 0:
            # Scaled radius between 15,000m and 80,000m based on sqrt(capex)
            r = min(85000, max(18000, math.sqrt(float(capex)) * 1200))
            formatted_capex.append(f"${float(capex):,.1f}M CAD")
        else:
            r = 15000
            formatted_capex.append("Not Disclosed")

        radii.append(r)

        # Color encoding
        if color_mode == "Proponent Type":
            ptype = str(row.get("proponent_type", "UNKNOWN"))
            rgb = PROPONENT_COLORS_RGB.get(ptype, [108, 117, 125, 200])
        else:
            sec = str(row.get("sector", "Other"))
            hex_c = SECTOR_COLORS_HEX.get(sec, "#7F7F7F")
            rgb = hex_to_rgb(hex_c, 200)

        colors.append(rgb)

        # Tooltip format strings
        gdp_val = row.get("total_gdp_m")
        if pd.notna(gdp_val):
            formatted_gdp.append(f"${float(gdp_val):,.1f}M CAD")
        else:
            formatted_gdp.append("N/A")

        jobs_val = row.get("total_jobs_fte")
        if pd.notna(jobs_val):
            formatted_jobs.append(f"{int(round(float(jobs_val))):,} FTEs")
        else:
            formatted_jobs.append("N/A")

    map_df["radius"] = radii
    map_df["color"] = colors
    map_df["capex_str"] = formatted_capex
    map_df["gdp_str"] = formatted_gdp
    map_df["jobs_str"] = formatted_jobs

    # Construct verified registry info
    map_df["registry_info"] = map_df["iaac_registry_id"].apply(
        lambda x: f"IAAC Registry ({x})" if pd.notna(x) and str(x).strip() != "" else "Provincial / Industry Docket"
    )

    # Dynamic camera positioning based on filtered geography
    unique_provs = map_df["province"].unique()
    if len(unique_provs) == 1 and len(map_df) > 0:
        center_lat = float(map_df["latitude"].mean())
        center_lon = float(map_df["longitude"].mean())
        # Tighter zoom for single province focus
        zoom_level = 5.2 if unique_provs[0] in ["ON", "QC", "BC", "AB"] else 5.8
    elif len(map_df) <= 4 and len(map_df) > 0:
        center_lat = float(map_df["latitude"].mean())
        center_lon = float(map_df["longitude"].mean())
        zoom_level = 4.8
    else:
        center_lat = 55.0
        center_lon = -96.0
        zoom_level = 3.4

    # View state centered dynamically
    view_state = pdk.ViewState(
        latitude=center_lat,
        longitude=center_lon,
        zoom=zoom_level,
        min_zoom=2.5,
        max_zoom=14.0,
        pitch=25,
        bearing=0,
    )

    layers = []

    if layer_mode == "Project Markers (Scatter)":
        scatter_layer = pdk.Layer(
            "ScatterplotLayer",
            data=map_df,
            get_position=["longitude", "latitude"],
            get_color="color",
            get_radius="radius",
            pickable=True,
            opacity=0.85,
            stroked=True,
            filled=True,
            radius_min_pixels=6,
            radius_max_pixels=40,
            line_width_min_pixels=1,
            get_line_color=[255, 255, 255, 220],
        )
        layers.append(scatter_layer)
    else:
        hex_layer = pdk.Layer(
            "HexagonLayer",
            data=map_df,
            get_position=["longitude", "latitude"],
            get_weight="capex_millions_cad",
            radius=60000,
            elevation_scale=50,
            elevation_range=[0, 3000],
            pickable=True,
            extruded=True,
            coverage=0.9,
        )
        layers.append(hex_layer)

    # Theme style map
    style_map = {
        "Carto Positron (Light)": "https://basemaps.cartocdn.com/gl/positron-gl-style/style.json",
        "Dark": "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
        "Satellite": "satellite",
    }
    selected_style = style_map.get(map_style, "https://basemaps.cartocdn.com/gl/positron-gl-style/style.json")

    # Tooltip configuration
    tooltip = {
        "html": """
        <div style="background-color: #1E293B; color: #F8FAFC; padding: 12px 16px; border-radius: 8px; font-family: sans-serif; font-size: 12px; box-shadow: 0 4px 10px rgba(0,0,0,0.4); border: 1px solid #334155; min-width: 260px;">
            <div style="font-size: 14px; font-weight: bold; color: #38BDF8; margin-bottom: 4px;">{project_name}</div>
            <div><b>Proponent:</b> {proponent_name}</div>
            <div><b>Classification:</b> {proponent_type}</div>
            <div><b>Sector:</b> {sector} ({subsector})</div>
            <div><b>Location:</b> {province} ({latitude}, {longitude})</div>
            <div><b>Status:</b> {status}</div>
            <div><b>Milestone / Stage:</b> {stage}</div>
            <div><b>Registry File:</b> <span style="color: #38BDF8; font-weight: bold;">{registry_info}</span></div>
            <hr style="border-color: #475569; margin: 6px 0;">
            <div><b>Capital Cost:</b> <span style="color: #4ADE80; font-weight: bold;">{capex_str}</span></div>
            <div><b>Est. GDP Impact:</b> {gdp_str}</div>
            <div><b>Est. Employment:</b> {jobs_str}</div>
        </div>
        """,
        "style": {"zIndex": 1000}
    }

    deck = pdk.Deck(
        layers=layers,
        initial_view_state=view_state,
        map_style=selected_style,
        tooltip=tooltip,
    )

    st.pydeck_chart(deck, use_container_width=True, height=520)

    # Legend Display
    st.markdown("""
    <div style="display: flex; gap: 20px; font-size: 13px; margin-top: -10px; margin-bottom: 16px; align-items: center; justify-content: center; background: #f1f5f9; padding: 8px 16px; border-radius: 8px;">
        <span style="font-weight: bold; color: #475569;">Proponent Legend:</span>
        <span><span style="color: #0D6EFD; font-size: 16px;">●</span> Public (Crown/Agency)</span>
        <span><span style="color: #DC3545; font-size: 16px;">●</span> Private Corporation</span>
        <span><span style="color: #198754; font-size: 16px;">●</span> P3 / Indigenous Equity</span>
        <span><span style="color: #6C757D; font-size: 16px;">●</span> Unclassified</span>
    </div>
    """, unsafe_allow_html=True)

    # 📌 Interactive Project Inspector Card directly below Map
    st.markdown("#### 📌 Selected Map Project: Verified File & Dossier")

    project_options = sorted(list(map_df["project_name"].unique()))
    selected_project = st.selectbox(
        "🔍 Select any Project displayed on the map to access verified links & file:",
        options=project_options,
        index=0,
        help="Select any project currently visible on the map to inspect its verified official docket link and full economic breakdown."
    )

    proj_row = map_df[map_df["project_name"] == selected_project].iloc[0]
    verified_url, link_label, is_iaac = resolve_verified_project_link(proj_row)

    with st.container():
        st.markdown(
            f"""
            <div style="background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 8px; padding: 16px; margin-bottom: 20px;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                    <div>
                        <h4 style="margin: 0; color: #0f172a;">{proj_row['project_name']}</h4>
                        <span style="font-size: 13px; color: #64748b;"><b>Proponent:</b> {proj_row['proponent_name']} ({proj_row['proponent_type']}) | <b>Sector:</b> {proj_row['sector']} ({proj_row['subsector']})</span>
                    </div>
                    <div>
                        <a href="{verified_url}" target="_blank" style="background-color: #0284c7; color: white; padding: 8px 16px; border-radius: 6px; text-decoration: none; font-weight: bold; font-size: 13px; display: inline-block; box-shadow: 0 1px 3px rgba(0,0,0,0.1);">
                            {link_label} ↗
                        </a>
                    </div>
                </div>
                <div style="font-size: 13px; color: #334155; margin-top: 8px; line-height: 1.5;">
                    <b>Description:</b> {proj_row.get('description', 'N/A')}<br>
                    <b>Location:</b> {proj_row['province']} ({proj_row['latitude']:.4f}, {proj_row['longitude']:.4f}) | <b>Schedule:</b> {int(proj_row['construction_start_year']) if pd.notna(proj_row['construction_start_year']) else 'N/A'} – {int(proj_row['construction_end_year']) if pd.notna(proj_row['construction_end_year']) else 'N/A'} | <b>Stage:</b> {proj_row.get('stage', 'N/A')}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

