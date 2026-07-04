"""
ndvi_utils.py — NDVI data lookup and baseline/delta computation for VeriFasal.

Fetches the ndvi_cache rows for a given plot_id over a time window and
computes the baseline and percentage change used by the fusion engine.
"""

import logging
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Optional

from models import NDVIPoint

logger = logging.getLogger(__name__)

# How many weeks to look back from the claim date for the NDVI window
NDVI_WINDOW_WEEKS_BACK = 8
# How many weeks to look forward from the claim date (to show post-event recovery)
NDVI_WINDOW_WEEKS_FORWARD = 2


def get_ndvi_series(
    plot_id: str,
    around_date: Optional[str],
    conn: sqlite3.Connection,
) -> list[NDVIPoint]:
    """
    Fetch NDVI observations for plot_id within the window around around_date.

    If around_date is None, returns all available observations for the plot.
    """
    if around_date:
        try:
            # Parse ISO 8601 (may include time component)
            ref_dt = datetime.fromisoformat(around_date.replace("Z", "+00:00"))
        except ValueError:
            logger.warning("Could not parse captured_at '%s'; returning all NDVI.", around_date)
            ref_dt = None
    else:
        ref_dt = None

    if ref_dt:
        start_date = (ref_dt - timedelta(weeks=NDVI_WINDOW_WEEKS_BACK)).date().isoformat()
        end_date = (ref_dt + timedelta(weeks=NDVI_WINDOW_WEEKS_FORWARD)).date().isoformat()
        rows = conn.execute(
            "SELECT date, ndvi FROM ndvi_cache "
            "WHERE plot_id = ? AND date >= ? AND date <= ? "
            "ORDER BY date ASC",
            (plot_id, start_date, end_date),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT date, ndvi FROM ndvi_cache "
            "WHERE plot_id = ? ORDER BY date ASC",
            (plot_id,),
        ).fetchall()

    return [NDVIPoint(date=row["date"], ndvi=row["ndvi"]) for row in rows]


def compute_ndvi_baseline_and_delta(series: list[NDVIPoint]) -> tuple[float, float]:
    """
    Compute the NDVI baseline and percentage change over the series.

    Baseline = mean of the first 2 observations (earliest, healthy state).
    Delta    = (last_observation − baseline) / baseline  (as a fraction, e.g. -0.34).

    Returns (baseline, delta_fraction).
    If the series has fewer than 2 points, returns (0.0, 0.0).
    """
    if len(series) < 2:
        logger.warning("NDVI series too short (%d points) — returning zero delta.", len(series))
        return (0.0, 0.0)

    baseline = (series[0].ndvi + series[1].ndvi) / 2.0
    last_ndvi = series[-1].ndvi

    if baseline == 0:
        return (0.0, 0.0)

    delta = (last_ndvi - baseline) / baseline
    logger.debug(
        "NDVI baseline=%.3f, last=%.3f, delta=%.3f (%.1f%%)",
        baseline,
        last_ndvi,
        delta,
        delta * 100,
    )
    return (round(baseline, 4), round(delta, 4))
