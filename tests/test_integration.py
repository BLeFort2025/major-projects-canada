"""
Integration test for end-to-end pipeline execution and export utilities.
"""

import pytest
import pandas as pd
import json
from src.config import DEFAULT_NRCAN_DATASET
from src.pipeline.ingestion import ingest_data_file
from src.pipeline.cleaner import clean_projects_dataframe
from src.pipeline.classifier import ProponentClassifier
from src.models.io_multipliers import MultiplierManager
from src.models.economic_engine import EconomicEngine
from src.components.tables import convert_df_to_geojson


def test_end_to_end_pipeline():
    # 1. Ingestion
    assert DEFAULT_NRCAN_DATASET.exists()
    raw_df = ingest_data_file(DEFAULT_NRCAN_DATASET)
    assert not raw_df.empty
    assert len(raw_df) >= 50

    # 2. Cleaning & Schema Normalization
    cleaned_df = clean_projects_dataframe(raw_df)
    assert len(cleaned_df) == len(raw_df)
    assert "project_id" in cleaned_df.columns
    assert "coord_quality" in cleaned_df.columns

    # 3. Classification
    classifier = ProponentClassifier()
    categorized_df = classifier.classify_dataframe(cleaned_df)
    assert "proponent_type" in categorized_df.columns
    assert set(categorized_df["proponent_type"].unique()).issubset({"PUBLIC", "PRIVATE", "P3_INDIGENOUS", "UNKNOWN"})

    # 4. Economic Calculation
    multiplier_mgr = MultiplierManager()
    engine = EconomicEngine(multiplier_mgr)
    enriched_df = engine.calculate_dataframe_impacts(categorized_df)

    assert "total_gdp_m" in enriched_df.columns
    assert "total_jobs_fte" in enriched_df.columns
    assert "total_tax_m" in enriched_df.columns

    # Check that projects with capex have calculated positive values
    with_capex = enriched_df.dropna(subset=["capex_millions_cad"])
    assert not with_capex.empty
    assert (with_capex["total_gdp_m"] > 0).all()
    assert (with_capex["total_jobs_fte"] > 0).all()

    # 5. Multi-Year Trajectory
    trajectory_df = engine.calculate_annual_trajectory(enriched_df)
    assert not trajectory_df.empty
    assert "annual_capex_m" in trajectory_df.columns
    assert "annual_gdp_m" in trajectory_df.columns

    # 6. GeoJSON Export
    geojson_str = convert_df_to_geojson(enriched_df)
    geojson_obj = json.loads(geojson_str)
    assert geojson_obj["type"] == "FeatureCollection"
    assert len(geojson_obj["features"]) > 0
    assert "coordinates" in geojson_obj["features"][0]["geometry"]
