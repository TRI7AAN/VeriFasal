"""
main.py — VeriFasal FastAPI application.

Routes:
  POST /submit-claim    — ingest image, classify, fuse, return verdict
  GET  /get-plots       — return all demo plots
  GET  /get-claim/{id}  — return full claim record + NDVI series
  GET  /get-claims      — return all claims (summary) for dashboard map

Also serves the frontend static files so the whole app runs with a single
`uvicorn main:app --reload --port 8000` command.
"""

import logging
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import mimetypes

mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")

import auth
from auth import require_auth, require_farmer_owns_plot
from database import get_connection, init_db
from fusion import compute_corroboration, generate_reasoning
from gemma_client import classify_image
from models import (
    ClaimDetailResponse,
    ClaimSummary,
    NDVIPoint,
    PlotResponse,
    SubmitClaimResponse,
)
from ndvi_utils import compute_ndvi_baseline_and_delta, get_ndvi_series

# ---------------------------------------------------------------------------
# Bootstrap
# ---------------------------------------------------------------------------
load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Paths
BASE_DIR = Path(__file__).parent.parent
CLAIMS_DIR = BASE_DIR / "data" / "claims"
CLAIMS_DIR.mkdir(parents=True, exist_ok=True)
FRONTEND_DIR = BASE_DIR / "frontend" / "dist"

# Create DB tables on startup
init_db()

# Offline/demo mode toggle — set DEMO_OFFLINE_MODE=true in .env to skip
# live Gemini calls (useful if venue wifi is unreliable)
OFFLINE_MODE = os.environ.get("DEMO_OFFLINE_MODE", "false").lower() == "true"

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
app = FastAPI(title="VeriFasal API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:8000", "http://127.0.0.1:5173", "http://127.0.0.1:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth", tags=["auth"])

# ---------------------------------------------------------------------------
# Image validation helpers
# ---------------------------------------------------------------------------
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "image/heic"}
MAX_IMAGE_SIZE_BYTES = 8 * 1024 * 1024  # 8 MB


def _validate_image(file: UploadFile, image_bytes: bytes) -> str:
    """
    Validate content-type and size. Returns the normalised mime type string.
    Raises HTTPException(400) on invalid input.
    """
    content_type = (file.content_type or "").lower()
    if content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported image type '{content_type}'. Accepted: jpeg, png, webp, heic.",
        )
    if len(image_bytes) > MAX_IMAGE_SIZE_BYTES:
        raise HTTPException(
            status_code=400,
            detail=f"Image too large ({len(image_bytes) // (1024*1024)} MB). Max: 8 MB.",
        )
    return content_type


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.post("/submit-claim", response_model=SubmitClaimResponse)
async def submit_claim(
    plot_id: str = Form(...),
    latitude: float = Form(...),
    longitude: float = Form(...),
    captured_at: str = Form(...),
    image: UploadFile = File(...),
    identity: dict = Depends(require_auth("farmer")),
):
    """
    Full claim pipeline:
    1. Validate image
    2. Persist image to disk, create claim row (status=processing)
    3. Classify with Gemma 4
    4. Look up NDVI trend
    5. Run fusion scoring
    6. Update claim row with results
    7. Return verdict response
    """
    conn = get_connection()
    try:
        # Require that the farmer owns this plot
        require_farmer_owns_plot(plot_id, identity)

        # --- Stage 2: Ingest ---
        # Validate plot_id exists
        plot_row = conn.execute(
            "SELECT * FROM plots WHERE plot_id = ?", (plot_id,)
        ).fetchone()
        if not plot_row:
            raise HTTPException(status_code=404, detail=f"Plot '{plot_id}' not found.")

        # Read image bytes and validate
        image_bytes = await image.read()
        mime_type = _validate_image(image, image_bytes)

        # Generate claim_id and save image
        claim_id = f"claim_{uuid.uuid4().hex[:8]}"
        # Use .jpg extension for storage regardless of source format (demo simplicity)
        ext = "jpg" if "jpeg" in mime_type else mime_type.split("/")[-1]
        image_filename = f"{claim_id}.{ext}"
        image_path = str(CLAIMS_DIR / image_filename)

        with open(image_path, "wb") as f:
            f.write(image_bytes)

        submitted_at = datetime.now(timezone.utc).isoformat()

        # Create claim row with status=processing
        conn.execute(
            """
            INSERT INTO claims
                (claim_id, plot_id, image_path, latitude, longitude,
                 captured_at, submitted_at, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'processing')
            """,
            (claim_id, plot_id, image_path, latitude, longitude, captured_at, submitted_at),
        )
        conn.commit()

        # --- Stage 3: Classify ---
        crop_type = plot_row["crop_type"]
        gemma_result = classify_image(
            image_bytes=image_bytes,
            mime_type=mime_type,
            crop_type=crop_type,
            plot_id=plot_id,
            offline_mode=OFFLINE_MODE,
        )

        # --- Stage 4: Corroborate (NDVI lookup) ---
        ndvi_series = get_ndvi_series(plot_id, captured_at, conn)
        ndvi_baseline, ndvi_delta = compute_ndvi_baseline_and_delta(ndvi_series)

        # --- Stage 5: Fuse ---
        corroboration_score, verdict = compute_corroboration(
            damage_category=gemma_result.damage_category,
            gemma_confidence=gemma_result.confidence,
            ndvi_delta_pct=ndvi_delta,
        )
        reasoning = generate_reasoning(
            damage_category=gemma_result.damage_category,
            gemma_confidence=gemma_result.confidence,
            ndvi_delta_pct=ndvi_delta,
            corroboration_score=corroboration_score,
            verdict=verdict,
        )

        # Update claim row with full results
        conn.execute(
            """
            UPDATE claims SET
                status = ?,
                gemma_damage_category = ?,
                gemma_confidence = ?,
                gemma_notes = ?,
                ndvi_baseline = ?,
                ndvi_delta_pct = ?,
                corroboration_score = ?,
                verdict_reasoning = ?
            WHERE claim_id = ?
            """,
            (
                verdict,
                gemma_result.damage_category,
                gemma_result.confidence,
                gemma_result.notes,
                ndvi_baseline,
                ndvi_delta,
                corroboration_score,
                reasoning,
                claim_id,
            ),
        )
        conn.commit()

        logger.info(
            "Claim %s processed: plot=%s, category=%s, confidence=%.2f, "
            "ndvi_delta=%.3f, score=%.3f, verdict=%s",
            claim_id, plot_id, gemma_result.damage_category,
            gemma_result.confidence, ndvi_delta, corroboration_score, verdict,
        )

        return SubmitClaimResponse(
            claim_id=claim_id,
            status=verdict,
            gemma_damage_category=gemma_result.damage_category,
            gemma_confidence=gemma_result.confidence,
            ndvi_delta_pct=ndvi_delta,
            corroboration_score=corroboration_score,
            verdict_reasoning=reasoning,
        )

    finally:
        conn.close()


@app.get("/get-plots", response_model=list[PlotResponse])
def get_plots():
    """Return all seeded demo plots for the dropdown and map."""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT plot_id, farmer_name, crop_type, latitude, longitude, "
            "insured_area_hectares FROM plots ORDER BY plot_id"
        ).fetchall()
        return [PlotResponse(**dict(row)) for row in rows]
    finally:
        conn.close()


@app.get("/get-claim/{claim_id}", response_model=ClaimDetailResponse)
def get_claim(claim_id: str, identity: dict = Depends(require_auth("reviewer"))):
    """Return full claim record + NDVI series for dashboard detail panel."""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM claims WHERE claim_id = ?", (claim_id,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Claim '{claim_id}' not found.")

        claim_dict = dict(row)
        ndvi_series = get_ndvi_series(
            plot_id=claim_dict["plot_id"],
            around_date=claim_dict.get("captured_at"),
            conn=conn,
        )
        return ClaimDetailResponse(**claim_dict, ndvi_series=ndvi_series)
    finally:
        conn.close()


@app.get("/get-claims", response_model=list[ClaimSummary])
def get_claims(identity: dict = Depends(require_auth("reviewer"))):
    """
    Return all claims ordered newest-first.
    The dashboard JS picks the most recent claim per plot for map pin coloring.
    """
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT claim_id, plot_id, status, submitted_at, "
            "gemma_damage_category, gemma_confidence, corroboration_score, "
            "captured_at, image_path "
            "FROM claims ORDER BY submitted_at DESC"
        ).fetchall()
        return [ClaimSummary(**dict(row)) for row in rows]
    finally:
        conn.close()

@app.get("/my-claims", response_model=list[ClaimSummary])
def get_my_claims(identity: dict = Depends(require_auth("farmer"))):
    """
    Return all claims for the logged-in farmer's plot.
    """
    conn = get_connection()
    try:
        plot_id = identity.get("plot_id")
        rows = conn.execute(
            "SELECT claim_id, plot_id, status, submitted_at, "
            "gemma_damage_category, gemma_confidence, corroboration_score, "
            "captured_at, image_path "
            "FROM claims WHERE plot_id = ? ORDER BY submitted_at DESC",
            (plot_id,)
        ).fetchall()
        return [ClaimSummary(**dict(row)) for row in rows]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Serve uploaded claim images so the dashboard can display thumbnails
# ---------------------------------------------------------------------------
@app.get("/claim-image/{filename}")
def get_claim_image(filename: str):
    """Serve a saved claim photo by filename."""
    # Security: only allow filenames that look like our generated claim IDs
    if ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="Invalid filename.")
    image_path = CLAIMS_DIR / filename
    if not image_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    return FileResponse(str(image_path))


# ---------------------------------------------------------------------------
# Serve frontend static files (single-server approach: no CORS needed)
# ---------------------------------------------------------------------------
if FRONTEND_DIR.exists():
    pass
    #app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
