"""
seed_data.py — Populate VeriFasal SQLite database with demo data.

Run once before the demo:
    python seed_data.py

Seeds:
  - 3 rows in `plots`  (real rural West Bengal coordinates)
  - 9 weekly NDVI observations per plot in `ndvi_cache`

NDVI scenarios (deliberately engineered for 3 distinct demo outcomes):
  plot_001  Ramen Das, Hooghly      — NDVI drops ~35%   → auto_approved   (flood photo)
  plot_002  Subal Mondal, Murshidabad — NDVI stays stable  → flagged_for_review (damage claimed, NDVI disagrees — THE KEY DEMO MOMENT)
  plot_003  Anita Biswas, Bankura   — NDVI drops ~22%   → auto_approved   (pest/drought photo)
"""

import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "data" / "verifasal.db"


def get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


# ---------------------------------------------------------------------------
# Demo plots — rural West Bengal, all rice farmers
# ---------------------------------------------------------------------------
PLOTS = [
    {
        "plot_id": "plot_001",
        "farmer_name": "Ramen Das",
        "crop_type": "rice",
        "latitude": 22.9623,
        "longitude": 88.3892,   # Hooghly district, West Bengal
        "boundary_geojson": None,
        "insured_area_hectares": 1.2,
        "created_at": "2026-01-15T09:00:00Z",
    },
    {
        "plot_id": "plot_002",
        "farmer_name": "Subal Mondal",
        "crop_type": "rice",
        "latitude": 23.4012,
        "longitude": 88.0856,   # Murshidabad district, West Bengal
        "boundary_geojson": None,
        "insured_area_hectares": 0.9,
        "created_at": "2026-01-18T10:30:00Z",
    },
    {
        "plot_id": "plot_003",
        "farmer_name": "Anita Biswas",
        "crop_type": "rice",
        "latitude": 23.2341,
        "longitude": 87.0731,   # Bankura district, West Bengal
        "boundary_geojson": None,
        "insured_area_hectares": 1.5,
        "created_at": "2026-01-20T08:00:00Z",
    },
]

# ---------------------------------------------------------------------------
# Synthetic NDVI series — 9 weekly observations per plot
# Starting 8 weeks before "today" (2026-07-04)
# ---------------------------------------------------------------------------
# Reference date for the claim window (matches the demo captured_at dates)
CLAIM_DATE = date(2026, 7, 4)
SERIES_START = CLAIM_DATE - timedelta(weeks=8)


def _weekly_dates(start: date, count: int = 9) -> list[str]:
    return [(start + timedelta(weeks=i)).isoformat() for i in range(count)]


WEEKLY_DATES = _weekly_dates(SERIES_START)

# ---
# Plot 001 — Ramen Das — FLOOD SCENARIO
# NDVI starts healthy (~0.72), then significant drop after week 5 as
# flood waterlogging hits. Final NDVI ~0.47. Delta ≈ -35%.
# Expected: fusion sees flood_waterlogging + −35% NDVI → auto_approved.
# ---
NDVI_PLOT_001 = [0.72, 0.74, 0.73, 0.71, 0.69, 0.57, 0.50, 0.47, 0.46]

# ---
# Plot 002 — Subal Mondal — DELIBERATE DISAGREEMENT (the key demo scenario)
# NDVI stays stable and healthy throughout — slight natural variation only.
# No satellite evidence of damage at all.
# The farmer's photo will CLAIM flood damage, but NDVI contradicts it.
# Expected: fusion sees flood_waterlogging claim + stable NDVI → flagged_for_review.
# ---
NDVI_PLOT_002 = [0.68, 0.70, 0.71, 0.69, 0.72, 0.70, 0.68, 0.71, 0.69]

# ---
# Plot 003 — Anita Biswas — PEST/DROUGHT SCENARIO
# NDVI starts healthy (~0.65), gradual decline from week 4 onwards (typical
# of pest pressure or water stress — more gradual than flood).
# Final NDVI ~0.51. Delta ≈ -22%.
# Expected: fusion sees pest_disease + −22% NDVI → auto_approved.
# ---
NDVI_PLOT_003 = [0.65, 0.66, 0.64, 0.63, 0.60, 0.57, 0.54, 0.52, 0.51]

NDVI_DATA = {
    "plot_001": NDVI_PLOT_001,
    "plot_002": NDVI_PLOT_002,
    "plot_003": NDVI_PLOT_003,
}


def seed(conn: sqlite3.Connection, force: bool = False) -> None:
    # Check if already seeded
    existing = conn.execute("SELECT COUNT(*) FROM plots").fetchone()[0]
    if existing > 0 and not force:
        print(f"  plots table already has {existing} rows. Use --force to re-seed.")
        return

    if force:
        print("  --force: clearing existing data...")
        conn.execute("DELETE FROM ndvi_cache")
        conn.execute("DELETE FROM claims")
        conn.execute("DELETE FROM plots")
        conn.commit()

    print("  Inserting plots...")
    for p in PLOTS:
        conn.execute(
            """
            INSERT OR REPLACE INTO plots
                (plot_id, farmer_name, crop_type, latitude, longitude,
                 boundary_geojson, insured_area_hectares, created_at)
            VALUES (:plot_id, :farmer_name, :crop_type, :latitude, :longitude,
                    :boundary_geojson, :insured_area_hectares, :created_at)
            """,
            p,
        )
    conn.commit()

    print("  Inserting NDVI cache (9 observations x 3 plots = 27 rows)...")
    for plot_id, ndvi_values in NDVI_DATA.items():
        for date_str, ndvi_val in zip(WEEKLY_DATES, ndvi_values):
            conn.execute(
                "INSERT OR REPLACE INTO ndvi_cache (plot_id, date, ndvi, source) "
                "VALUES (?, ?, ?, 'sentinel-2')",
                (plot_id, date_str, round(ndvi_val, 4)),
            )
    conn.commit()

    # Verify
    n_plots = conn.execute("SELECT COUNT(*) FROM plots").fetchone()[0]
    n_ndvi = conn.execute("SELECT COUNT(*) FROM ndvi_cache").fetchone()[0]
    print(f"  [OK] {n_plots} plots, {n_ndvi} NDVI rows inserted.")

    # Print expected verdicts for visual sanity check
    print()
    print("  Expected demo verdicts:")
    print("    plot_001 Ramen Das    - flood scenario, NDVI -35%  -> auto_approved")
    print("    plot_002 Subal Mondal - stable NDVI, damage claimed -> flagged_for_review  << KEY DEMO MOMENT")
    print("    plot_003 Anita Biswas - pest/drought, NDVI -22%    -> auto_approved")


if __name__ == "__main__":
    force = "--force" in sys.argv
    print("VeriFasal seed script")
    print(f"  DB: {DB_PATH}")

    # Import here so this script can be run standalone without the full
    # backend package on PYTHONPATH
    sys.path.insert(0, str(BASE_DIR / "backend"))
    from database import init_db
    init_db()

    conn = get_conn()
    try:
        seed(conn, force=force)
    finally:
        conn.close()

    print()
    print("Done. Run the backend with:")
    print("  cd backend && uvicorn main:app --reload --port 8000")
