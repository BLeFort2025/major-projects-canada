"""
Data Table and Export Engine Component.
Renders interactive searchable table and provides one-click downloads in CSV and GeoJSON.
"""

import json
from typing import Optional
import streamlit as st
import pandas as pd
from src.utils.formatting import format_currency, format_jobs


def convert_df_to_geojson(df: pd.DataFrame) -> str:
    """Converts DataFrame records with coordinates into GeoJSON FeatureCollection format."""
    features = []
    for _, row in df.iterrows():
        lat = row.get("latitude")
        lon = row.get("longitude")
        if pd.isna(lat) or pd.isna(lon):
            continue

        feature = {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [float(lon), float(lat)]
            },
            "properties": {
                "project_id": str(row.get("project_id", "")),
                "project_name": str(row.get("project_name", "")),
                "proponent_name": str(row.get("proponent_name", "")),
                "proponent_type": str(row.get("proponent_type", "")),
                "sector": str(row.get("sector", "")),
                "subsector": str(row.get("subsector", "")),
                "province": str(row.get("province", "")),
                "capex_millions_cad": float(row.get("capex_millions_cad")) if pd.notna(row.get("capex_millions_cad")) else None,
                "status": str(row.get("status", "")),
                "start_year": int(row.get("construction_start_year")) if pd.notna(row.get("construction_start_year")) else None,
                "end_year": int(row.get("construction_end_year")) if pd.notna(row.get("construction_end_year")) else None,
                "total_gdp_m": float(row.get("total_gdp_m")) if pd.notna(row.get("total_gdp_m")) else None,
                "total_jobs_fte": float(row.get("total_jobs_fte")) if pd.notna(row.get("total_jobs_fte")) else None,
            }
        }
        features.append(feature)

    geojson_obj = {
        "type": "FeatureCollection",
        "features": features
    }
    return json.dumps(geojson_obj, indent=2)


def render_project_table(df: pd.DataFrame):
    """Renders formatted table and export buttons."""
    st.markdown("### 📋 Major Projects Registry")

    # Search box
    search_query = st.text_input(
        "🔎 Search Projects by Name, Proponent, or Keyword",
        placeholder="Type to filter e.g. 'Hydrogen', 'Hydro-Québec', 'Lithium', 'Pipeline'..."
    )

    table_df = df.copy()
    if search_query:
        mask = (
            table_df["project_name"].str.contains(search_query, case=False, na=False) |
            table_df["proponent_name"].str.contains(search_query, case=False, na=False) |
            table_df["subsector"].str.contains(search_query, case=False, na=False) |
            table_df["description"].str.contains(search_query, case=False, na=False)
        )
        table_df = table_df[mask]

    st.write(f"Showing **{len(table_df)}** projects")

    # Format display columns
    from src.utils.url_resolver import resolve_verified_project_link

    urls = []
    for _, r in table_df.iterrows():
        u, _, _ = resolve_verified_project_link(r)
        urls.append(u)
    table_df["registry_url"] = urls

    display_df = table_df[[
        "project_name",
        "proponent_name",
        "proponent_type",
        "sector",
        "subsector",
        "province",
        "capex_millions_cad",
        "total_gdp_m",
        "total_jobs_fte",
        "status",
        "stage",
        "registry_url",
        "construction_start_year",
        "construction_end_year",
    ]].copy()

    display_df.columns = [
        "Project Name",
        "Proponent",
        "Proponent Type",
        "Sector",
        "Sub-Sector",
        "Prov",
        "CAPEX ($M CAD)",
        "Est. GDP ($M CAD)",
        "Est. Jobs (FTE)",
        "Status",
        "Stage / Milestone",
        "Official Docket / File",
        "Start Year",
        "End Year",
    ]

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "CAPEX ($M CAD)": st.column_config.NumberColumn(format="$%.1f M"),
            "Est. GDP ($M CAD)": st.column_config.NumberColumn(format="$%.1f M"),
            "Est. Jobs (FTE)": st.column_config.NumberColumn(format="%.0f FTE"),
            "Official Docket / File": st.column_config.LinkColumn(
                display_text="🔗 View Official File",
                help="Official federal regulatory public registry docket or corporate investor portal."
            ),
        }
    )

    # Export Section
    st.markdown("---")
    st.markdown("#### 📥 Data Export Center")
    exp_col1, exp_col2, exp_col3 = st.columns([2, 2, 3])

    with exp_col1:
        csv_data = table_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Download Filtered CSV",
            data=csv_data,
            file_name="canadian_major_projects_filtered.csv",
            mime="text/csv",
            help="Export currently filtered project dataset as CSV."
        )

    with exp_col2:
        geojson_str = convert_df_to_geojson(table_df)
        st.download_button(
            label="🗺️ Download GeoJSON (GIS)",
            data=geojson_str,
            file_name="canadian_major_projects.geojson",
            mime="application/geo+json",
            help="Export geospatial layer in GeoJSON format for QGIS, ArcGIS, or Mapbox."
        )

    with exp_col3:
        st.caption("ℹ️ Exports include full schema attributes, proponent classifications, and econometric footprint metrics.")
