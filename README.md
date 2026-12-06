# Jalsathi - Water Resources Monitoring System

A Python mini-project that tracks water sources (rivers, lakes, reservoirs,
wells, borewells) and flags unsafe water quality or low water levels.
Built with Tkinter and MySQL.

## Features
- Dashboard with Total / Safe / Caution / Critical counters
- Colour-coded table of each source's latest reading
- Automatic alerts listing which parameter is out of range
- Add readings (water level, pH, turbidity, TDS, temperature) with instant status
- History table plus a water-level trend chart (drawn with Tkinter Canvas)
- Add and delete water sources
- 6 sample sources with 7 days of readings loaded on first run

## Requirements
- Python 3.8+ (Tkinter ships with Python on Windows/macOS;
  on Linux: `sudo apt install python3-tk`)
- A running MySQL server
- `pip install mysql-connector-python`

## Setup
1. Start your MySQL server.
2. Open `db.py` and set your password in `DB_CONFIG`:
   ```python
   DB_CONFIG = {"host": "localhost", "user": "root", "password": "your_password"}
   ```
3. Run `python main.py`. The `jalsathi` database, tables and sample data
   are created automatically on first launch.

## Project Structure
```
jalsathi/
├── main.py         # Tkinter GUI (entry point)
├── analyzer.py     # Safe / Caution / Critical logic
├── db.py           # MySQL storage
├── sample_data.py  # Starter sources + generated readings
└── README.md
```

## Status Rules (analyzer.py)
| Parameter     | Safe        | Caution         | Critical      |
|---------------|-------------|-----------------|---------------|
| Water level   | >= 40 %     | 20 - 40 %       | < 20 %        |
| pH            | 6.5 - 8.5   | 6.0 - 9.0       | outside that  |
| Turbidity     | <= 5 NTU    | 5 - 10 NTU      | > 10 NTU      |
| TDS           | <= 500 mg/L | 500 - 2000 mg/L | > 2000 mg/L   |

A source's overall status is the worst of its four parameters.

## Database (MySQL: `jalsathi`)
- `sources(id, name, type, location)`
- `readings(id, source_id, recorded_at, level_pct, ph, turbidity, tds, temperature)`
  with `ON DELETE CASCADE` so deleting a source removes its readings.

## Disclaimer
Thresholds are simplified demo values for a college project and must not be
used for real public-health or water-safety decisions.
