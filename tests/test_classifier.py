"""
Unit tests for Proponent Classification Engine.
Validates exact dictionary lookup, regex pattern matching, and confidence scoring.
"""

import pytest
from src.pipeline.classifier import ProponentClassifier
from src.models.schema import ProponentType, ClassificationConfidence


@pytest.fixture
def classifier():
    return ProponentClassifier()


def test_exact_dictionary_matches(classifier):
    # Public Crown Corp
    ptype, conf, _ = classifier.classify_proponent("BC Hydro")
    assert ptype == ProponentType.PUBLIC
    assert conf == ClassificationConfidence.EXACT_DICTIONARY

    # Private Corporation
    ptype, conf, _ = classifier.classify_proponent("TC Energy")
    assert ptype == ProponentType.PRIVATE
    assert conf == ClassificationConfidence.EXACT_DICTIONARY

    # P3 / Indigenous Equity
    ptype, conf, _ = classifier.classify_proponent("Cedar LNG Partners LP")
    assert ptype == ProponentType.P3_INDIGENOUS
    assert conf == ClassificationConfidence.EXACT_DICTIONARY


def test_regex_pattern_matches(classifier):
    # Government Body
    ptype, conf, _ = classifier.classify_proponent("Ministry of Transportation of Ontario")
    assert ptype == ProponentType.PUBLIC
    assert conf == ClassificationConfidence.REGEX_RULE

    # Indigenous Nation Development
    ptype, conf, _ = classifier.classify_proponent("Kwanlin Dün First Nation Development Corp")
    assert ptype == ProponentType.P3_INDIGENOUS
    assert conf == ClassificationConfidence.REGEX_RULE

    # P3 Consortium
    ptype, conf, _ = classifier.classify_proponent("Great Lakes Transit Solutions Consortium")
    assert ptype == ProponentType.P3_INDIGENOUS
    assert conf == ClassificationConfidence.REGEX_RULE


def test_corporate_heuristic_matches(classifier):
    # Generic Private Corp not in seed dictionary
    ptype, conf, _ = classifier.classify_proponent("Acme Industrial Holdings Ltd.")
    assert ptype == ProponentType.PRIVATE
    assert conf == ClassificationConfidence.HEURISTIC


def test_empty_and_unknown(classifier):
    ptype, conf, _ = classifier.classify_proponent("")
    assert ptype == ProponentType.UNKNOWN

    ptype, conf, _ = classifier.classify_proponent("RandomXYZ123")
    assert ptype == ProponentType.UNKNOWN
