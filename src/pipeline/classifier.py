"""
Proponent Classification Engine.
Implements a 4-tier deterministic categorization pipeline to classify entities into
PUBLIC, PRIVATE, or P3_INDIGENOUS with strict confidence scoring.
"""

import json
import re
from pathlib import Path
from typing import Dict, Tuple, Optional, List, Any
import yaml
import pandas as pd

from src.config import PROPONENT_DICT_PATH, PROPONENT_PATTERNS_PATH
from src.models.schema import ProponentType, ClassificationConfidence


class ProponentClassifier:
    """
    Categorizes proponents using a deterministic multi-stage hierarchy:
    1. Exact Curated Dictionary Lookup (Score: 1.0)
    2. Normalized Name Dictionary Lookup (Score: 0.98)
    3. Compiled Regex Rule Matrix (Score: 0.85 - 0.95)
    4. Heuristic Corporate Form Indicators (Score: 0.70)
    5. Unknown Fallback (Score: 0.0)
    """

    def __init__(
        self,
        dict_path: Optional[Path] = None,
        patterns_path: Optional[Path] = None
    ):
        self.dict_path = dict_path or PROPONENT_DICT_PATH
        self.patterns_path = patterns_path or PROPONENT_PATTERNS_PATH
        self.exact_dict: Dict[str, str] = {}
        self.normalized_dict: Dict[str, str] = {}
        self.public_rules: List[Dict[str, Any]] = []
        self.p3_rules: List[Dict[str, Any]] = []
        self.private_rules: List[Dict[str, Any]] = []

        self._load_dictionary()
        self._load_patterns()

    def _normalize_string(self, text: str) -> str:
        """Strips punctuation, legal suffixes, and normalizes whitespace for fuzzy comparison."""
        cleaned = text.lower().strip()
        # Remove common legal suffixes
        cleaned = re.sub(r"\b(inc|corp|corporation|ltd|limited|llc|ulc|g\.p\.|lp|l\.p\.|co)\b\.?", "", cleaned)
        cleaned = re.sub(r"[^\w\s]", " ", cleaned)
        return " ".join(cleaned.split())

    def _load_dictionary(self):
        """Loads curated exact lookup dictionary."""
        if self.dict_path.exists():
            with open(self.dict_path, "r", encoding="utf-8") as f:
                raw_dict = json.load(f)
                self.exact_dict = {k.strip(): v.strip() for k, v in raw_dict.items()}
                for k, v in self.exact_dict.items():
                    norm_k = self._normalize_string(k)
                    if norm_k:
                        self.normalized_dict[norm_k] = v

    def _load_patterns(self):
        """Loads and compiles regex pattern definitions from YAML."""
        if self.patterns_path.exists():
            with open(self.patterns_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
                self.public_rules = [
                    {"name": r["name"], "regex": re.compile(r["pattern"]), "confidence": r.get("confidence", 0.95)}
                    for r in data.get("public_patterns", [])
                ]
                self.p3_rules = [
                    {"name": r["name"], "regex": re.compile(r["pattern"]), "confidence": r.get("confidence", 0.90)}
                    for r in data.get("p3_indigenous_patterns", [])
                ]
                self.private_rules = [
                    {"name": r["name"], "regex": re.compile(r["pattern"]), "confidence": r.get("confidence", 0.75)}
                    for r in data.get("private_patterns", [])
                ]

    def classify_proponent(self, proponent_name: str) -> Tuple[ProponentType, ClassificationConfidence, str]:
        """
        Classifies a proponent name string.
        Returns (ProponentType, ClassificationConfidence, RuleDescription).
        """
        if not proponent_name or not proponent_name.strip():
            return ProponentType.UNKNOWN, ClassificationConfidence.UNKNOWN, "Missing Proponent Name"

        raw_name = proponent_name.strip()

        # Step 1: Exact Match in Curated Dictionary
        if raw_name in self.exact_dict:
            cat_str = self.exact_dict[raw_name]
            return ProponentType(cat_str), ClassificationConfidence.EXACT_DICTIONARY, f"Exact match: {raw_name}"

        # Case-insensitive direct check
        for k, v in self.exact_dict.items():
            if raw_name.lower() == k.lower():
                return ProponentType(v), ClassificationConfidence.EXACT_DICTIONARY, f"Direct match: {k}"

        # Step 2: Normalized Match
        norm_name = self._normalize_string(raw_name)
        if norm_name in self.normalized_dict:
            cat_str = self.normalized_dict[norm_name]
            return ProponentType(cat_str), ClassificationConfidence.EXACT_DICTIONARY, f"Normalized dictionary match: {norm_name}"

        # Step 3: Check P3 & Indigenous Pattern Rules
        for rule in self.p3_rules:
            if rule["regex"].search(raw_name):
                return ProponentType.P3_INDIGENOUS, ClassificationConfidence.REGEX_RULE, f"Rule matched: {rule['name']}"

        # Step 4: Check Public & Government Rules
        for rule in self.public_rules:
            if rule["regex"].search(raw_name):
                return ProponentType.PUBLIC, ClassificationConfidence.REGEX_RULE, f"Rule matched: {rule['name']}"

        # Step 5: Check Private Rules
        for rule in self.private_rules:
            if rule["regex"].search(raw_name):
                return ProponentType.PRIVATE, ClassificationConfidence.HEURISTIC, f"Rule matched: {rule['name']}"

        # Step 6: Fallback to UNKNOWN
        return ProponentType.UNKNOWN, ClassificationConfidence.UNKNOWN, "No matching classification rule found"

    def classify_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Applies classification to an entire DataFrame of projects."""
        df_out = df.copy()
        
        types = []
        confidences = []
        rules = []

        for _, row in df_out.iterrows():
            prop_name = str(row.get("proponent_name", ""))
            prop_type, conf, rule_desc = self.classify_proponent(prop_name)
            types.append(prop_type.value)
            confidences.append(conf.value)
            rules.append(rule_desc)

        df_out["proponent_type"] = types
        df_out["classification_confidence"] = confidences
        df_out["classification_rule"] = rules
        return df_out
