"""
database.py — SQLite initialisation and connection helpers for VeriFasal.

Tables (schema matches Schema.md exactly):
  - plots
  - claims
  - ndvi_cache

Call init_db() once on startup. Use get_connection() for all queries.
"""

import sqlite3
import os
from pathlib import Path

# Resolve DB path relative to this file's parent (project root), not cwd
DB_PATH = Path(__file__).parent.parent / "data" / "verifasal.db"


def get_connection() -> sqlite3.Connection:
    """Return a SQLite connection with row_factory set to Row (dict-like access)."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")  # better concurrent read perf
    return conn


def init_db() -> None:
    """Create all tables if they don't already exist. Safe to call on every startup."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = get_connection()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS plots (
                plot_id                 TEXT PRIMARY KEY,
                farmer_name             TEXT NOT NULL,
                crop_type               TEXT NOT NULL DEFAULT 'rice',
                latitude                REAL NOT NULL,
                longitude               REAL NOT NULL,
                boundary_geojson        TEXT,
                insured_area_hectares   REAL,
                created_at              TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS claims (
                claim_id                TEXT PRIMARY KEY,
                plot_id                 TEXT NOT NULL REFERENCES plots(plot_id),
                image_path              TEXT,
                latitude                REAL,
                longitude               REAL,
                captured_at             TEXT,
                submitted_at            TEXT NOT NULL,
                status                  TEXT NOT NULL DEFAULT 'processing',
                gemma_damage_category   TEXT,
                gemma_confidence        REAL,
                gemma_notes             TEXT,
                ndvi_baseline           REAL,
                ndvi_delta_pct          REAL,
                corroboration_score     REAL,
                verdict_reasoning       TEXT
            );

            CREATE TABLE IF NOT EXISTS ndvi_cache (
                plot_id     TEXT NOT NULL REFERENCES plots(plot_id),
                date        TEXT NOT NULL,
                ndvi        REAL NOT NULL,
                source      TEXT NOT NULL DEFAULT 'sentinel-2',
                PRIMARY KEY (plot_id, date)
            );

            CREATE INDEX IF NOT EXISTS idx_ndvi_cache_plot_date
                ON ndvi_cache(plot_id, date);

            CREATE INDEX IF NOT EXISTS idx_claims_plot_id
                ON claims(plot_id);
            """
        )
        conn.commit()
    finally:
        conn.close()
