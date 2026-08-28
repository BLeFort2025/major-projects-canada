"""
Unit tests for geospatial utility functions.
"""

import pytest
from src.utils.geo_utils import is_valid_canadian_coord, resolve_coordinates
from src.models.schema import CoordQuality


def test_is_valid_canadian_coord():
    # Valid Canadian coordinates
    assert is_valid_canadian_coord(45.5017, -73.5673) is True  # Montreal
    assert is_valid_canadian_coord(49.2827, -123.1207) is True  # Vancouver
    assert is_valid_canadian_coord(62.4540, -114.3718) is True  # Yellowknife

    # Invalid coordinates
    assert is_valid_canadian_coord(0.0, 0.0) is False
    assert is_valid_canadian_coord(None, -120.0) is False
    assert is_valid_canadian_coord(10.0, 20.0) is False  # Outside Canada
    assert is_valid_canadian_coord("invalid", "invalid") is False


def test_resolve_coordinates():
    # Valid exact coordinate
    lat, lon, quality = resolve_coordinates(51.0447, -114.0719, "AB")
    assert lat == 51.0447
    assert lon == -114.0719
    assert quality == CoordQuality.EXACT_COORDINATE

    # Missing coordinate with valid province -> Fallback to province centroid
    lat, lon, quality = resolve_coordinates(None, None, "AB")
    assert lat is not None
    assert lon is not None
    assert quality == CoordQuality.PROVINCE_CENTROID_FALLBACK

    # Missing coordinate with invalid province
    lat, lon, quality = resolve_coordinates(None, None, "InvalidProv")
    assert lat is None
    assert lon is None
    assert quality == CoordQuality.MISSING
