"""
Formatting and presentation helpers for currency, job-years, and numbers.
"""

from typing import Optional, Union


def format_currency(value_m: Optional[Union[float, int]], precision: int = 1) -> str:
    """Formats values in CAD Millions ($M) or CAD Billions ($B)."""
    if value_m is None or value_m != value_m:  # NaN check
        return "Not Disclosed"
    
    val = float(value_m)
    if val >= 1000:
        return f"${val / 1000:.{precision}f}B"
    return f"${val:.{precision}f}M"


def format_jobs(jobs: Optional[Union[float, int]]) -> str:
    """Formats FTE job-years with thousands separators."""
    if jobs is None or jobs != jobs:
        return "N/A"
    return f"{int(round(float(jobs))):,} FTEs"


def format_number(val: Optional[Union[float, int]], decimals: int = 1) -> str:
    """Standard number formatter."""
    if val is None or val != val:
        return "N/A"
    return f"{float(val):,.{decimals}f}"
