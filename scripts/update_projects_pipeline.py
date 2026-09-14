"""
Automated Data Update Pipeline Script.
Fetches, cleans, categorizes, and calculates economic footprints for Canadian major projects.
Can be executed manually or scheduled via Windows Task Scheduler.
"""

import sys
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any
import pandas as pd

# Add project root to sys.path
root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from src.config import (
    RAW_DATA_DIR,
    PROCESSED_DATA_DIR,
    DEFAULT_NRCAN_DATASET,
)
from src.pipeline.ingestion import ingest_data_file
from src.pipeline.cleaner import clean_projects_dataframe
from src.pipeline.classifier import ProponentClassifier
from src.models.io_multipliers import MultiplierManager
from src.models.economic_engine import EconomicEngine


# Setup Logging
LOG_DIR = root_dir / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
log_file = LOG_DIR / "update_pipeline.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(log_file, encoding="utf-8"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("UpdatePipeline")


def run_pipeline_update() -> Dict[str, Any]:
    """
    Executes full ETL cycle:
    1. Ingests raw data (with delta checks)
    2. Cleans schema and sanitizes dates/CAPEX
    3. Categorizes proponents (Public, Private, P3/Indigenous)
    4. Computes StatCan I-O macroeconomic impacts
    5. Saves cached standardized datasets
    """
    start_time = datetime.now()
    logger.info("=" * 60)
    logger.info(f"Starting Major Projects Data Pipeline Update at {start_time.isoformat()}")

    # Ensure processed directory exists
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)

    if not DEFAULT_NRCAN_DATASET.exists():
        logger.error(f"Raw dataset file not found: {DEFAULT_NRCAN_DATASET}")
        raise FileNotFoundError(f"Missing {DEFAULT_NRCAN_DATASET}")

    # 1. Ingest
    logger.info(f"Ingesting raw project inventory from {DEFAULT_NRCAN_DATASET}...")
    raw_df = ingest_data_file(DEFAULT_NRCAN_DATASET)
    logger.info(f"Ingested {len(raw_df)} raw records.")

    # 2. Clean & Normalize
    logger.info("Running schema cleaning, coordinate validation, and CAPEX parsing...")
    cleaned_df = clean_projects_dataframe(raw_df)
    logger.info(f"Cleaned {len(cleaned_df)} records.")

    # 3. Classify Proponents
    logger.info("Executing 4-tier deterministic proponent classification engine...")
    classifier = ProponentClassifier()
    categorized_df = classifier.classify_dataframe(cleaned_df)
    
    # Classification summary
    prop_counts = categorized_df["proponent_type"].value_counts().to_dict()
    logger.info(f"Proponent Breakdown: {prop_counts}")

    # 4. Econometric Calculations
    logger.info("Computing Statistics Canada Input-Output macroeconomic impacts...")
    multiplier_mgr = MultiplierManager()
    engine = EconomicEngine(multiplier_mgr)
    enriched_df = engine.calculate_dataframe_impacts(categorized_df)

    # 5. Save Processed Cache
    output_parquet = PROCESSED_DATA_DIR / "standardized_projects.parquet"
    output_csv = PROCESSED_DATA_DIR / "standardized_projects.csv"
    
    enriched_df.to_parquet(output_parquet, index=False)
    enriched_df.to_csv(output_csv, index=False)
    logger.info(f"Successfully saved processed dataset to {output_parquet} and {output_csv}")

    # 6. Generate Summary Metrics
    valid_capex = enriched_df.dropna(subset=["capex_millions_cad"])
    total_capex = valid_capex["capex_millions_cad"].sum()
    total_gdp = valid_capex["total_gdp_m"].sum()
    total_jobs = valid_capex["total_jobs_fte"].sum()
    under_review_count = len(enriched_df[enriched_df["status"] == "Under Regulatory Review"])
    under_construction_count = len(enriched_df[enriched_df["status"] == "Under Construction"])
    indig_df = enriched_df[enriched_df["indigenous_equity_pct"].notna() & (enriched_df["indigenous_equity_pct"] > 0)]
    indig_count = len(indig_df)
    indig_capex = indig_df["capex_millions_cad"].dropna().sum()

    end_time = datetime.now()
    duration_secs = (end_time - start_time).total_seconds()

    summary = {
        "status": "SUCCESS",
        "timestamp": end_time.isoformat(),
        "duration_seconds": round(duration_secs, 2),
        "total_projects": len(enriched_df),
        "under_construction_projects": under_construction_count,
        "under_regulatory_review_projects": under_review_count,
        "indigenous_partnered_projects": indig_count,
        "indigenous_partnered_capex_m": round(indig_capex, 2),
        "total_capex_millions_cad": round(total_capex, 2),
        "total_gdp_impact_millions_cad": round(total_gdp, 2),
        "total_jobs_fte": int(round(total_jobs)),
        "proponent_breakdown": prop_counts,
    }

    report_path = LOG_DIR / "latest_update_summary.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    logger.info(f"Pipeline update completed in {duration_secs:.2f} seconds.")
    logger.info(f"Summary Report: {json.dumps(summary, indent=2)}")
    logger.info("=" * 60)

    return summary


if __name__ == "__main__":
    try:
        run_pipeline_update()
    except Exception as e:
        logger.exception(f"Pipeline update failed with error: {e}")
        sys.exit(1)
