"""
gemma_client.py — Gemma 4 API wrapper for VeriFasal.

Uses the google-genai SDK with structured JSON output mode.
Prompt template is taken verbatim from TechSpec.md §2.2 — do not alter it.

DEMO SAFETY FALLBACK: if the Gemini API call fails for any reason (network
timeout, invalid key, rate limit), classify_image() returns a hardcoded
response keyed to plot_id. This is NOT production error handling — it is
purely a demo resilience mechanism so a flaky venue wifi doesn't kill the
presentation. See the FALLBACK_RESPONSES dict below.
"""

import os
import json
import logging
from typing import Optional

from google import genai
from google.genai import types as genai_types

from models import GemmaOutput

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Prompt template — verbatim from TechSpec.md §2.2. Do not modify.
# ---------------------------------------------------------------------------
PROMPT_TEMPLATE = """You are assisting with crop damage assessment for a crop insurance claim.
Analyze the attached photo of a {crop_type} field.

Classify the visible condition into exactly one of these categories:
- flood_waterlogging
- drought_water_stress
- pest_disease
- lodging
- healthy_no_damage

Respond ONLY with JSON in this exact shape:
{{
  "damage_category": "<one of the categories above>",
  "confidence": <float between 0 and 1>,
  "notes": "<one sentence describing the visible evidence>"
}}"""

# ---------------------------------------------------------------------------
# DEMO SAFETY FALLBACK — keyed by plot_id.
# These are deliberately chosen to produce the intended demo scenarios:
#   plot_001 → flood damage, high confidence   → auto_approved
#   plot_002 → flood damage claim, good confidence → flagged_for_review
#              (NDVI contradicts — this is the engineered disagreement case)
#   plot_003 → pest/drought damage, good confidence → auto_approved
# ---------------------------------------------------------------------------
FALLBACK_RESPONSES: dict[str, GemmaOutput] = {
    "plot_001": GemmaOutput(
        damage_category="flood_waterlogging",
        confidence=0.91,
        notes="Visible standing water between rows and yellowing of lower leaves consistent with prolonged waterlogging.",
    ),
    "plot_002": GemmaOutput(
        damage_category="flood_waterlogging",
        confidence=0.88,
        notes="Significant water accumulation visible across paddy field; stems appear lodged in places.",
    ),
    "plot_003": GemmaOutput(
        damage_category="pest_disease",
        confidence=0.82,
        notes="Brown leaf tips and irregular yellowing pattern across canopy consistent with blast or BPH infestation.",
    ),
}

# Default fallback if an unknown plot_id is submitted
_DEFAULT_FALLBACK = GemmaOutput(
    damage_category="pest_disease",
    confidence=0.75,
    notes="Damage visible across crop canopy; exact cause requires field verification.",
)

# Valid damage categories — must match Schema.md §4
VALID_CATEGORIES = {
    "flood_waterlogging",
    "drought_water_stress",
    "pest_disease",
    "lodging",
    "healthy_no_damage",
}


def _get_fallback(plot_id: str) -> GemmaOutput:
    """Return the demo safety fallback response for this plot."""
    result = FALLBACK_RESPONSES.get(plot_id, _DEFAULT_FALLBACK)
    logger.warning(
        "DEMO FALLBACK: returning hardcoded Gemma response for plot_id=%s. "
        "This is not production error handling.",
        plot_id,
    )
    return result


def classify_image(
    image_bytes: bytes,
    mime_type: str,
    crop_type: str,
    plot_id: str,
    offline_mode: bool = False,
) -> GemmaOutput:
    """
    Send image_bytes to Gemma 4 and return a structured GemmaOutput.

    Falls back to the DEMO SAFETY FALLBACK if:
      - offline_mode is True (DEMO_OFFLINE_MODE env var)
      - The API call raises any exception
      - The response JSON doesn't parse or contains an invalid category
    """
    if offline_mode:
        logger.info("DEMO_OFFLINE_MODE enabled — skipping live Gemini API call.")
        return _get_fallback(plot_id)

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        logger.error("GEMINI_API_KEY not set — using fallback.")
        return _get_fallback(plot_id)

    try:
        client = genai.Client(api_key=api_key)

        prompt_text = PROMPT_TEMPLATE.format(crop_type=crop_type)

        response = client.models.generate_content(
            model="gemma-4-e4b-it",
            contents=[
                prompt_text,
                genai_types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            ],
            config=genai_types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,  # low temp for consistent structured output
            ),
        )

        raw_text = response.text.strip()
        logger.debug("Gemma raw response: %s", raw_text)

        # Strip markdown fences if the model wraps its output
        if raw_text.startswith("```"):
            raw_text = raw_text.split("```")[1]
            if raw_text.startswith("json"):
                raw_text = raw_text[4:]

        parsed = json.loads(raw_text)

        damage_category = parsed.get("damage_category", "").strip()
        confidence = float(parsed.get("confidence", 0.5))
        notes = str(parsed.get("notes", ""))

        # Validate category — if Gemma hallucinates an unknown label, use fallback
        if damage_category not in VALID_CATEGORIES:
            logger.warning(
                "Gemma returned unknown category '%s' — using fallback.", damage_category
            )
            return _get_fallback(plot_id)

        # Clamp confidence to [0, 1]
        confidence = max(0.0, min(1.0, confidence))

        return GemmaOutput(
            damage_category=damage_category,
            confidence=confidence,
            notes=notes,
        )

    except Exception as exc:
        # DEMO SAFETY FALLBACK: any API failure (timeout, auth error, JSON parse
        # error) returns a hardcoded response so the demo doesn't crash on stage.
        logger.error("Gemma API call failed: %s. Returning demo fallback.", exc)
        return _get_fallback(plot_id)
