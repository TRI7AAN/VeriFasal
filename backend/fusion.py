"""
fusion.py — Corroboration fusion scoring algorithm for VeriFasal.

Implements TechSpec.md §4 exactly — the expected NDVI range table and the
asymmetric scoring rule (disagreement caps the score low regardless of photo
confidence; signals are NOT averaged).

The key insight this encodes: if a photo says "flood damage, 95% confidence"
but NDVI shows a healthy stable plot, averaging would still produce a
moderate-high score — which defeats the purpose of corroboration. Disagreement
DOMINATES the outcome.
"""

import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Expected NDVI delta ranges per damage category — TechSpec.md §4.1
# All deltas are expressed as fractions (e.g. -0.34 = 34% drop).
# min = minimum expected delta (most negative = biggest drop)
# max = maximum expected delta (can be positive for healthy/no-damage)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class NDVIRange:
    min: float  # lower bound (inclusive)
    max: float  # upper bound (inclusive)


EXPECTED_NDVI_RANGES: dict[str, NDVIRange] = {
    # Flood waterlogging: drop of 20–50% is typical over claim window
    # Centre at -0.35, half-width 0.15
    "flood_waterlogging": NDVIRange(min=-0.50, max=-0.20),

    # Drought: drop of 10–30%, more gradual
    # Centre at -0.20, half-width 0.10
    "drought_water_stress": NDVIRange(min=-0.30, max=-0.10),

    # Pest/disease: drop of 10–30% (variable, patchy spread)
    # Centre at -0.20, half-width 0.10
    "pest_disease": NDVIRange(min=-0.30, max=-0.10),

    # Lodging: structural damage, drop of 5–20%
    # Centre at -0.125, half-width 0.075
    "lodging": NDVIRange(min=-0.20, max=-0.05),

    # Healthy / no damage: stable or rising (between -5% and +15%)
    "healthy_no_damage": NDVIRange(min=-0.05, max=0.15),
}


def signal_agreement_strength(ndvi_delta: float, expected: NDVIRange) -> float:
    """
    Return a 0–1 score measuring how close ndvi_delta is to the centre of the
    expected range. 1.0 = right in the middle; 0.0 = at the edge.

    Uses linear interpolation — deliberately simple, per TechSpec §4.2.
    """
    centre = (expected.min + expected.max) / 2.0
    half_width = (expected.max - expected.min) / 2.0

    if half_width == 0:
        return 1.0 if ndvi_delta == centre else 0.0

    distance = abs(ndvi_delta - centre)
    # distance == 0 → score 1.0; distance == half_width → score 0.0
    strength = max(0.0, 1.0 - (distance / half_width))
    return strength


def compute_corroboration(
    damage_category: str,
    gemma_confidence: float,
    ndvi_delta_pct: float,
) -> tuple[float, str]:
    """
    Compute corroboration score and verdict.

    Returns:
        (corroboration_score: float [0–1], verdict: str)

    Verdict thresholds (TechSpec §4.2):
        score >= 0.75  → "auto_approved"
        score <= 0.25  → "auto_rejected"
        else           → "flagged_for_review"
    """
    expected = EXPECTED_NDVI_RANGES.get(damage_category)

    if expected is None:
        # Unknown category — treat as disagreement, flag for human review
        logger.warning("Unknown damage_category '%s' — flagging.", damage_category)
        corroboration_score = 0.35
        verdict = "flagged_for_review"
        return corroboration_score, verdict

    within_expected = expected.min <= ndvi_delta_pct <= expected.max

    if within_expected:
        # Signals AGREE — corroboration score weighted toward Gemma confidence
        # (TechSpec §4.2 pseudocode, line-for-line)
        agreement_strength = signal_agreement_strength(ndvi_delta_pct, expected)
        corroboration_score = 0.5 * gemma_confidence + 0.5 * agreement_strength
    else:
        # Signals DISAGREE — corroboration score CAPPED LOW regardless of photo
        # confidence. This asymmetry is the core product insight.
        corroboration_score = min(0.4, gemma_confidence * 0.3)

    # Clamp to [0, 1] for safety
    corroboration_score = max(0.0, min(1.0, corroboration_score))

    # Verdict thresholds
    if corroboration_score >= 0.75:
        verdict = "auto_approved"
    elif corroboration_score <= 0.25:
        verdict = "auto_rejected"
    else:
        verdict = "flagged_for_review"

    logger.debug(
        "Fusion: category=%s, confidence=%.2f, ndvi_delta=%.3f, "
        "within_expected=%s, score=%.3f, verdict=%s",
        damage_category,
        gemma_confidence,
        ndvi_delta_pct,
        within_expected,
        corroboration_score,
        verdict,
    )

    return corroboration_score, verdict


def generate_reasoning(
    damage_category: str,
    gemma_confidence: float,
    ndvi_delta_pct: float,
    corroboration_score: float,
    verdict: str,
) -> str:
    """
    Generate a one-sentence human-readable reasoning string for the verdict.
    Mirrors the example in Schema.md §5.
    """
    delta_pct_display = f"{abs(ndvi_delta_pct * 100):.0f}%"
    direction = "dropped" if ndvi_delta_pct < 0 else "rose"
    conf_pct = f"{gemma_confidence * 100:.0f}%"
    category_display = damage_category.replace("_", " ")

    if verdict == "auto_approved":
        return (
            f"Photo confidence {conf_pct} for {category_display}; "
            f"NDVI {direction} {delta_pct_display} over the claim window, "
            f"consistent with the expected satellite signature for this damage type. "
            f"Corroboration score: {corroboration_score:.2f}."
        )
    elif verdict == "flagged_for_review":
        return (
            f"Photo confidence {conf_pct} for {category_display}, "
            f"but satellite NDVI {direction} only {delta_pct_display} over the claim window — "
            f"this does not match the expected signature for {category_display}. "
            f"Routed to human reviewer. Corroboration score: {corroboration_score:.2f}."
        )
    else:  # auto_rejected
        return (
            f"Photo confidence {conf_pct} for {category_display}, "
            f"but satellite NDVI {direction} {delta_pct_display} — "
            f"strongly inconsistent with expected {category_display} signature. "
            f"Corroboration score too low ({corroboration_score:.2f}) for auto-approval."
        )
