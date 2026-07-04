"""
models.py — Pydantic request/response models for VeriFasal.

These mirror the API payload shapes defined in Schema.md §5 exactly.
"""

from pydantic import BaseModel
from typing import Optional


# ---------------------------------------------------------------------------
# Internal data shapes (not HTTP payloads)
# ---------------------------------------------------------------------------

class GemmaOutput(BaseModel):
    damage_category: str  # one of the 5 fixed labels from Schema.md §4
    confidence: float     # 0.0 – 1.0
    notes: str


class NDVIPoint(BaseModel):
    date: str   # ISO 8601 date string
    ndvi: float


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------

class SubmitClaimResponse(BaseModel):
    """Response from POST /submit-claim (Schema.md §5)."""
    claim_id: str
    status: str                       # auto_approved | flagged_for_review | auto_rejected
    gemma_damage_category: str
    gemma_confidence: float
    ndvi_delta_pct: float
    corroboration_score: float
    verdict_reasoning: str


class PlotResponse(BaseModel):
    """Single item from GET /get-plots."""
    plot_id: str
    farmer_name: str
    crop_type: str
    latitude: float
    longitude: float
    insured_area_hectares: Optional[float] = None


class ClaimDetailResponse(BaseModel):
    """Full claim record + NDVI series from GET /get-claim/{id} (Schema.md §5)."""
    claim_id: str
    plot_id: str
    image_path: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    captured_at: Optional[str] = None
    submitted_at: str
    status: str
    gemma_damage_category: Optional[str] = None
    gemma_confidence: Optional[float] = None
    gemma_notes: Optional[str] = None
    ndvi_baseline: Optional[float] = None
    ndvi_delta_pct: Optional[float] = None
    corroboration_score: Optional[float] = None
    verdict_reasoning: Optional[str] = None
    ndvi_series: list[NDVIPoint] = []


class ClaimSummary(BaseModel):
    """Lightweight claim record for GET /get-claims (map view)."""
    claim_id: str
    plot_id: str
    status: str
    submitted_at: str
    gemma_damage_category: Optional[str] = None
    gemma_confidence: Optional[float] = None
    corroboration_score: Optional[float] = None
    captured_at: Optional[str] = None
    image_path: Optional[str] = None
