"""
db.py
MySQL storage for Jalsathi (water sources and their readings).

Requires a running MySQL server and the mysql-connector-python package:
    pip install mysql-connector-python

Edit DB_CONFIG below to match your MySQL login before running.
"""

from datetime import datetime

import mysql.connector

from sample_data import SEED_SOURCES, generate_readings

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "shivi23",
}
DB_NAME = "jalsathi"


def _connect(with_database=True):
    config = dict(DB_CONFIG)
    if with_database:
        config["database"] = DB_NAME
    return mysql.connector.connect(**config)


def _run(sql, params=(), fetch=None, many=False):
    """Run one statement and return rows / lastrowid. Keeps code below short."""
    conn = _connect()
    cur = conn.cursor(dictionary=True)
    try:
        if many:
            cur.executemany(sql, params)
        else:
            cur.execute(sql, params)
        result = None
        if fetch == "all":
            result = cur.fetchall()
        elif fetch == "one":
            result = cur.fetchone()
        elif fetch == "id":
            result = cur.lastrowid
        conn.commit()
        return result
    finally:
        cur.close()
        conn.close()


def init_db():
    """Create the database and tables; seed sample data on first run."""
    conn = _connect(with_database=False)
    cur = conn.cursor()
    cur.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
    cur.close()
    conn.close()

    _run("""
        CREATE TABLE IF NOT EXISTS sources (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL UNIQUE,
            type VARCHAR(40) NOT NULL,
            location VARCHAR(150)
        )
    """)
    _run("""
        CREATE TABLE IF NOT EXISTS readings (
            id INT AUTO_INCREMENT PRIMARY KEY,
            source_id INT NOT NULL,
            recorded_at DATETIME NOT NULL,
            level_pct FLOAT NOT NULL,
            ph FLOAT NOT NULL,
            turbidity FLOAT NOT NULL,
            tds FLOAT NOT NULL,
            temperature FLOAT NOT NULL,
            FOREIGN KEY (source_id) REFERENCES sources(id) ON DELETE CASCADE
        )
    """)

    count = _run("SELECT COUNT(*) AS c FROM sources", fetch="one")["c"]
    if count == 0:
        for i, src in enumerate(SEED_SOURCES):
            sid = add_source(src["name"], src["type"], src["location"])
            for r in generate_readings(src["base"], days=7, seed=i):
                add_reading(sid, r["level_pct"], r["ph"], r["turbidity"],
                            r["tds"], r["temperature"], r["recorded_at"])


# ----------------------------------------------------------------------
# Sources
# ----------------------------------------------------------------------
def get_sources():
    return _run("SELECT * FROM sources ORDER BY name", fetch="all")


def add_source(name, type_, location):
    return _run(
        "INSERT INTO sources (name, type, location) VALUES (%s, %s, %s)",
        (name, type_, location), fetch="id",
    )


def delete_source(source_id):
    _run("DELETE FROM sources WHERE id=%s", (source_id,))


# ----------------------------------------------------------------------
# Readings
# ----------------------------------------------------------------------
def add_reading(source_id, level_pct, ph, turbidity, tds, temperature, when=None):
    _run(
        """INSERT INTO readings
           (source_id, recorded_at, level_pct, ph, turbidity, tds, temperature)
           VALUES (%s, %s, %s, %s, %s, %s, %s)""",
        (source_id, when or datetime.now(), level_pct, ph, turbidity, tds, temperature),
    )


def get_latest_readings():
    """One row per source with its most recent reading (NULLs if none yet)."""
    return _run("""
        SELECT s.id AS source_id, s.name, s.type, s.location,
               r.recorded_at, r.level_pct, r.ph, r.turbidity, r.tds, r.temperature
        FROM sources s
        LEFT JOIN readings r ON r.id = (
            SELECT id FROM readings
            WHERE source_id = s.id
            ORDER BY recorded_at DESC, id DESC LIMIT 1
        )
        ORDER BY s.name
    """, fetch="all")


def get_readings(source_id, limit=60):
    """Readings for one source, newest first."""
    return _run(
        """SELECT recorded_at, level_pct, ph, turbidity, tds, temperature
           FROM readings WHERE source_id=%s
           ORDER BY recorded_at DESC, id DESC LIMIT %s""",
        (source_id, limit), fetch="all",
    )
