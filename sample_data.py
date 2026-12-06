"""
sample_data.py
Starter data for Jalsathi. On the very first run (empty database) the app
inserts these water sources plus 7 days of generated readings so the
dashboard has something to show.

All values are made up for demonstration purposes.
"""

import random
from datetime import datetime, timedelta

# name, type, location, and the typical (base) reading for that source
SEED_SOURCES = [
    {"name": "Hirakud Reservoir", "type": "Reservoir", "location": "Sambalpur, Odisha",
     "base": {"level_pct": 72, "ph": 7.6, "turbidity": 3.0, "tds": 240, "temperature": 24}},
    {"name": "Ganga - Haridwar", "type": "River", "location": "Haridwar, Uttarakhand",
     "base": {"level_pct": 58, "ph": 7.9, "turbidity": 6.5, "tds": 310, "temperature": 21}},
    {"name": "Dal Lake", "type": "Lake", "location": "Srinagar, Jammu & Kashmir",
     "base": {"level_pct": 47, "ph": 8.3, "turbidity": 8.5, "tds": 520, "temperature": 18}},
    {"name": "Village Well - Ramgarh", "type": "Well", "location": "Ramgarh, Rajasthan",
     "base": {"level_pct": 24, "ph": 7.2, "turbidity": 2.0, "tds": 1450, "temperature": 27}},
    {"name": "Bore Well - Sector 9", "type": "Borewell", "location": "Nagpur, Maharashtra",
     "base": {"level_pct": 15, "ph": 6.2, "turbidity": 12.0, "tds": 2300, "temperature": 28}},
    {"name": "Kaveri - Mysuru Intake", "type": "River", "location": "Mysuru, Karnataka",
     "base": {"level_pct": 81, "ph": 7.4, "turbidity": 2.5, "tds": 190, "temperature": 25}},
]

# How much each value may wobble from day to day
_NOISE = {"level_pct": 4.0, "ph": 0.15, "turbidity": 0.8, "tds": 25, "temperature": 1.0}


def generate_readings(base, days=7, seed=None):
    """Return a list of reading dicts (oldest first) around the base values."""
    rng = random.Random(seed)
    now = datetime.now().replace(minute=0, second=0, microsecond=0)
    readings = []
    for d in range(days - 1, -1, -1):
        when = now - timedelta(days=d)
        r = {"recorded_at": when}
        for key, noise in _NOISE.items():
            value = base[key] + rng.uniform(-noise, noise)
            if key == "level_pct":
                value = max(0.0, min(100.0, value))
            elif key in ("turbidity", "tds"):
                value = max(0.0, value)
            r[key] = round(value, 2 if key == "ph" else 1)
        readings.append(r)
    return readings
