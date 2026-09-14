"""
Data Models and Schema Definitions.
Defines Pydantic models and Enums for strict validation across ingestion, classification, and economic impact.
"""

from enum import Enum
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, field_validator


class ProponentType(str, Enum):
    PUBLIC = "PUBLIC"
    PRIVATE = "PRIVATE"
    P3_INDIGENOUS = "P3_INDIGENOUS"
    UNKNOWN = "UNKNOWN"


class ClassificationConfidence(str, Enum):
    EXACT_DICTIONARY = "EXACT_DICTIONARY"
    REGEX_RULE = "REGEX_RULE"
    HEURISTIC = "HEURISTIC"
    MANUAL = "MANUAL"
    UNKNOWN = "UNKNOWN"


class CoordQuality(str, Enum):
    EXACT_COORDINATE = "EXACT_COORDINATE"
    MUNICIPAL_GEOCODE = "MUNICIPAL_GEOCODE"
    PROVINCE_CENTROID_FALLBACK = "PROVINCE_CENTROID_FALLBACK"
    MISSING = "MISSING"


class CapexStatus(str, Enum):
    REPORTED = "REPORTED"
    ESTIMATED_RANGE_MIDPOINT = "ESTIMATED_RANGE_MIDPOINT"
    NOT_DISCLOSED = "NOT_DISCLOSED"


class ProjectStatus(str, Enum):
    UNDER_REGULATORY_REVIEW = "Under Regulatory Review"
    UNDER_CONSTRUCTION = "Under Construction"
    ANNOUNCED = "Announced / Planning"
    COMPLETED = "Completed"
    SUSPENDED_CANCELLED = "Suspended / Cancelled"
    OTHER = "Other"


class DisbursementType(str, Enum):
    UNIFORM = "Uniform"
    S_CURVE = "S-Curve (Beta)"


class ScenarioMode(str, Enum):
    BASELINE = "Baseline (Committed Only)"
    TARGET = "Target Outlook"
    SUPERCYCLE = "Investment Supercycle (High Growth)"


class MajorProject(BaseModel):
    project_id: str
    project_name: str
    proponent_name: str
    proponent_type: ProponentType = ProponentType.UNKNOWN
    classification_confidence: ClassificationConfidence = ClassificationConfidence.UNKNOWN
    classification_rule: Optional[str] = None
    sector: str
    subsector: Optional[str] = None
    ioic_code: Optional[str] = None
    province: str
    capex_millions_cad: Optional[float] = None
    capex_status: CapexStatus = CapexStatus.REPORTED
    status: str = "Announced"
    stage: Optional[str] = None
    construction_start_year: Optional[int] = None
    construction_end_year: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    coord_quality: CoordQuality = CoordQuality.EXACT_COORDINATE
    description: Optional[str] = None
    iaac_registry_id: Optional[str] = None
    indigenous_equity_pct: Optional[float] = None
    indigenous_partner: Optional[str] = None
    scenario_weight: Optional[float] = 1.0

    @property
    def duration_years(self) -> int:
        if self.construction_start_year and self.construction_end_year:
            return max(1, self.construction_end_year - self.construction_start_year + 1)
        return 1


class EconomicImpact(BaseModel):
    project_id: str
    project_name: str
    capex_millions_cad: float
    province: str
    sector: str
    ioic_code: str
    
    # GDP Contributions ($M CAD)
    direct_gdp_m: float
    indirect_gdp_m: float
    induced_gdp_m: float
    total_gdp_m: float

    # Employment (FTE Job-Years)
    direct_jobs_fte: float
    indirect_jobs_fte: float
    induced_jobs_fte: float
    total_jobs_fte: float

    # Tax Revenues ($M CAD)
    fed_tax_m: float
    prov_tax_m: float
    total_tax_m: float

    # Fallback indicator
    is_provincial_fallback: bool = False
    is_national_fallback: bool = False


class MultiYearDisbursement(BaseModel):
    project_id: str
    year: int
    capex_m: float
    total_gdp_m: float
    total_jobs_fte: float
    total_tax_m: float
