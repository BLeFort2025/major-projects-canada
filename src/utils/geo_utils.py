"""
Geospatial Utilities and Coordinate Validation.
Ensures coordinates lie within Canadian boundaries and provides robust fallback logic.
"""

from typing import Tuple, Optional
from src.config import CANADA_GEO_BOUNDS, PROVINCES_TERRITORIES
from src.models.schema import CoordQuality


def is_valid_canadian_coord(lat: Optional[float], lon: Optional[float]) -> bool:
    """Checks whether the latitude and longitude lie inside Canada's territorial bounding box."""
    if lat is None or lon is None:
        return False
    try:
        lat_f = float(lat)
        lon_f = float(lon)
    except (ValueError, TypeError):
        return False

    # Check for invalid zero coordinates
    if abs(lat_f) < 0.001 and abs(lon_f) < 0.001:
        return False

    return (
        CANADA_GEO_BOUNDS["min_lat"] <= lat_f <= CANADA_GEO_BOUNDS["max_lat"]
        and CANADA_GEO_BOUNDS["min_lon"] <= lon_f <= CANADA_GEO_BOUNDS["max_lon"]
    )


def resolve_coordinates(
    lat: Optional[float],
    lon: Optional[float],
    province: str
) -> Tuple[Optional[float], Optional[float], CoordQuality]:
    """
    Validates coordinates. If invalid or missing, falls back to the geographic centroid
    of the reported province/territory and flags as PROVINCE_CENTROID_FALLBACK.
    """
    if is_valid_canadian_coord(lat, lon):
        return float(lat), float(lon), CoordQuality.EXACT_COORDINATE

    # Fallback to Province Centroid
    prov_key = str(province).strip().upper()
    if prov_key in PROVINCES_TERRITORIES:
        centroid = PROVINCES_TERRITORIES[prov_key]
        return centroid["lat"], centroid["lon"], CoordQuality.PROVINCE_CENTROID_FALLBACK

    return None, None, CoordQuality.MISSING
