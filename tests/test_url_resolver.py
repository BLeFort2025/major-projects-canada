"""
Unit test for URL Resolver ensuring zero speculative URLs and 100% verifiable schemes.
"""

import pytest
import pandas as pd
from src.utils.url_resolver import resolve_verified_project_link, VERIFIED_PROPONENT_URLS


def test_iaac_url_resolution():
    row = pd.Series({
        "project_name": "LNG Canada Phase 1 & 2",
        "proponent_name": "LNG Canada Development Inc.",
        "iaac_registry_id": "IAAC-80038"
    })
    url, label, is_iaac = resolve_verified_project_link(row)
    assert is_iaac is True
    assert url == "https://iaac-aeic.gc.ca/050/evaluations/proj/80038?culture=en-CA"
    assert "80038" in label


def test_corporate_proponent_url_resolution():
    row = pd.Series({
        "project_name": "Maple Leaf Foods London Poultry Processing Complex",
        "proponent_name": "Maple Leaf Foods Inc.",
        "iaac_registry_id": ""
    })
    url, label, is_iaac = resolve_verified_project_link(row)
    assert is_iaac is False
    assert url == "https://www.mapleleaffoods.com"
    assert "Maple Leaf Foods" in label


def test_fgf_brands_url_resolution():
    row = pd.Series({
        "project_name": "FGF Brands Advanced Bakery",
        "proponent_name": "FGF Brands Inc.",
        "iaac_registry_id": ""
    })
    url, label, is_iaac = resolve_verified_project_link(row)
    assert is_iaac is False
    assert url == "https://www.fgfbrands.com"


def test_fallback_url_resolution():
    row = pd.Series({
        "project_name": "Unknown Local Project",
        "proponent_name": "Unknown Local Entity",
        "iaac_registry_id": ""
    })
    url, label, is_iaac = resolve_verified_project_link(row)
    assert is_iaac is False
    assert url == "https://iaac-aeic.gc.ca/050/evaluations/index?culture=en-CA"
