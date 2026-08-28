"""
Statistics Canada Input-Output Multiplier Matrix Loader and Resolver.
Loads provincial and national I-O multiplier tables and resolves industry/sector mappings.
"""

from pathlib import Path
from typing import Dict, Tuple, Optional, Any
import pandas as pd

from src.config import (
    NAICS_IOIC_CROSSWALK_PATH,
    NATIONAL_MULTIPLIERS_PATH,
    PROVINCIAL_MULTIPLIERS_PATH,
)


class MultiplierManager:
    """
    Manages Statistics Canada Input-Output multipliers with cascading fallback hierarchy:
    1. Provincial Specific Multiplier
    2. Provincial Sector Aggregate
    3. National Sector Multiplier
    4. National Global Benchmark
    """

    def __init__(
        self,
        crosswalk_path: Optional[Path] = None,
        provincial_path: Optional[Path] = None,
        national_path: Optional[Path] = None,
    ):
        self.crosswalk_path = crosswalk_path or NAICS_IOIC_CROSSWALK_PATH
        self.provincial_path = provincial_path or PROVINCIAL_MULTIPLIERS_PATH
        self.national_path = national_path or NATIONAL_MULTIPLIERS_PATH

        self.crosswalk_df = pd.DataFrame()
        self.provincial_df = pd.DataFrame()
        self.national_df = pd.DataFrame()
        self.national_by_sector: Dict[str, Dict[str, float]] = {}
        self.national_by_ioic: Dict[str, Dict[str, float]] = {}

        self._load_tables()

    def _load_tables(self):
        """Loads multiplier and crosswalk tables into indexed data structures."""
        if self.crosswalk_path.exists():
            self.crosswalk_df = pd.read_csv(self.crosswalk_path)

        if self.provincial_path.exists():
            self.provincial_df = pd.read_csv(self.provincial_path)

        if self.national_path.exists():
            self.national_df = pd.read_csv(self.national_path)
            for _, row in self.national_df.iterrows():
                row_dict = row.to_dict()
                sec = str(row.get("sector", "")).strip()
                ioic = str(row.get("ioic_code", "")).strip()
                if sec:
                    self.national_by_sector[sec] = row_dict
                if ioic:
                    self.national_by_ioic[ioic] = row_dict

    def resolve_ioic_code(self, sector: str, subsector: Optional[str] = None) -> str:
        """Resolves the IOIC code for a given sector and subsector."""
        if not self.crosswalk_df.empty and subsector:
            match = self.crosswalk_df[
                (self.crosswalk_df["sector"].str.lower() == sector.strip().lower()) &
                (self.crosswalk_df["subsector"].str.lower() == subsector.strip().lower())
            ]
            if not match.empty:
                return str(match.iloc[0]["ioic_code"])

        # Fallback to sector-level match in crosswalk
        if not self.crosswalk_df.empty:
            match = self.crosswalk_df[self.crosswalk_df["sector"].str.lower() == sector.strip().lower()]
            if not match.empty:
                return str(match.iloc[0]["ioic_code"])

        return "DEFAULT"

    def get_multipliers(
        self,
        province: str,
        sector: str,
        ioic_code: Optional[str] = None
    ) -> Tuple[Dict[str, float], bool, bool]:
        """
        Retrieves multiplier row.
        Returns: (multiplier_dict, is_provincial_fallback, is_national_fallback)
        """
        prov_clean = str(province).strip().upper()
        sector_clean = str(sector).strip()

        # Step 1: Provincial Exact Lookup
        if not self.provincial_df.empty:
            match = self.provincial_df[
                (self.provincial_df["province"] == prov_clean) &
                (self.provincial_df["sector"].str.lower() == sector_clean.lower())
            ]
            if not match.empty:
                row = match.iloc[0].to_dict()
                return self._clean_numeric_row(row), False, False

            # Check Other within same province
            fallback_prov = self.provincial_df[
                (self.provincial_df["province"] == prov_clean) &
                (self.provincial_df["sector"] == "Other")
            ]
            if not fallback_prov.empty:
                row = fallback_prov.iloc[0].to_dict()
                return self._clean_numeric_row(row), True, False

        # Step 2: National Sector Lookup
        if sector_clean in self.national_by_sector:
            row = self.national_by_sector[sector_clean]
            return self._clean_numeric_row(row), False, True

        # Step 3: National IOIC Lookup
        if ioic_code and ioic_code in self.national_by_ioic:
            row = self.national_by_ioic[ioic_code]
            return self._clean_numeric_row(row), False, True

        # Step 4: Global Default Benchmark
        default_row = self.national_by_sector.get("Other", {
            "direct_gdp_multiplier": 0.46,
            "indirect_gdp_multiplier": 0.32,
            "induced_gdp_multiplier": 0.18,
            "direct_jobs_per_million": 3.0,
            "indirect_jobs_per_million": 2.5,
            "induced_jobs_per_million": 1.4,
            "fed_tax_multiplier": 0.11,
            "prov_tax_multiplier": 0.08,
        })
        return self._clean_numeric_row(default_row), True, True

    def _clean_numeric_row(self, row: Dict[str, Any]) -> Dict[str, float]:
        """Extracts required numeric multiplier keys."""
        return {
            "direct_gdp_multiplier": float(row.get("direct_gdp_multiplier", 0.46)),
            "indirect_gdp_multiplier": float(row.get("indirect_gdp_multiplier", 0.32)),
            "induced_gdp_multiplier": float(row.get("induced_gdp_multiplier", 0.18)),
            "direct_jobs_per_million": float(row.get("direct_jobs_per_million", 3.0)),
            "indirect_jobs_per_million": float(row.get("indirect_jobs_per_million", 2.5)),
            "induced_jobs_per_million": float(row.get("induced_jobs_per_million", 1.4)),
            "fed_tax_multiplier": float(row.get("fed_tax_multiplier", 0.11)),
            "prov_tax_multiplier": float(row.get("prov_tax_multiplier", 0.08)),
        }
