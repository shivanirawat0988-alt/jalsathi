"""
analyzer.py
Water-quality / water-level analysis for Jalsathi.

Pure Python (no database or GUI needed). Takes one reading and decides
whether the source is SAFE, CAUTION or CRITICAL, and lists the reasons.

Thresholds are simplified, drinking-water style limits (loosely based on
BIS IS 10500) meant for a college demo, not for real public-health use.
"""

SAFE, CAUTION, CRITICAL = "Safe", "Caution", "Critical"
_RANK = {SAFE: 0, CAUTION: 1, CRITICAL: 2}

# parameter -> (label, unit)
PARAMS = {
    "level_pct": ("Water level", "%"),
    "ph": ("pH", ""),
    "turbidity": ("Turbidity", "NTU"),
    "tds": ("TDS", "mg/L"),
}


def _worst(a, b):
    return a if _RANK[a] >= _RANK[b] else b


def check_level(pct):
    """Water level as a percentage of the source's capacity."""
    if pct >= 40:
        return SAFE
    if pct >= 20:
        return CAUTION
    return CRITICAL


def check_ph(ph):
    if 6.5 <= ph <= 8.5:
        return SAFE
    if 6.0 <= ph <= 9.0:
        return CAUTION
    return CRITICAL


def check_turbidity(ntu):
    if ntu <= 5:
        return SAFE
    if ntu <= 10:
        return CAUTION
    return CRITICAL


def check_tds(mgl):
    if mgl <= 500:
        return SAFE
    if mgl <= 2000:
        return CAUTION
    return CRITICAL


_CHECKS = {
    "level_pct": check_level,
    "ph": check_ph,
    "turbidity": check_turbidity,
    "tds": check_tds,
}


def evaluate(reading):
    """
    Evaluate a reading dict with keys level_pct, ph, turbidity, tds.
    Returns (overall_status, issues) where issues is a list of readable
    strings for every parameter that is not SAFE.
    """
    overall = SAFE
    issues = []
    for key, check in _CHECKS.items():
        value = reading.get(key)
        if value is None:
            continue
        status = check(float(value))
        overall = _worst(overall, status)
        if status != SAFE:
            label, unit = PARAMS[key]
            issues.append(f"{label} {value:g}{(' ' + unit) if unit else ''} - {status}")
    return overall, issues
