"""
test_claims.py — End-to-end backend test for VeriFasal.

Submits one claim per plot using the demo flood_damage.png image.
Validates that at least 2 distinct verdicts are returned.

Run from project root:
    python test_claims.py
"""

import json
import sys
import urllib.request
from pathlib import Path

API_BASE = "http://localhost:8000"
IMAGE_PATH = Path("data/demo_photos/flood_damage.png")
BOUNDARY = "VeriFasalTestBoundary"

CLAIMS = [
    {"plot_id": "plot_001", "latitude": 22.9623, "longitude": 88.3892, "captured_at": "2026-07-04T10:00:00Z"},
    {"plot_id": "plot_002", "latitude": 23.4012, "longitude": 88.0856, "captured_at": "2026-07-04T10:30:00Z"},
    {"plot_id": "plot_003", "latitude": 23.2341, "longitude": 87.0731, "captured_at": "2026-07-04T11:00:00Z"},
]


def make_multipart(fields: dict, filename: str, file_bytes: bytes, mime: str) -> bytes:
    parts = []
    for name, val in fields.items():
        parts.append(
            f"--{BOUNDARY}\r\n"
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{val}".encode()
        )
    parts.append(
        f"--{BOUNDARY}\r\n"
        f'Content-Disposition: form-data; name="image"; filename="{filename}"\r\n'
        f"Content-Type: {mime}\r\n\r\n".encode()
        + file_bytes
    )
    parts.append(f"--{BOUNDARY}--".encode())
    return b"\r\n".join(parts)


def submit_claim(claim: dict, image_bytes: bytes) -> dict:
    body = make_multipart(
        {k: str(v) for k, v in claim.items()},
        "flood_damage.png",
        image_bytes,
        "image/png",
    )
    req = urllib.request.Request(
        f"{API_BASE}/submit-claim",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={BOUNDARY}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        return json.loads(resp.read())


def main():
    if not IMAGE_PATH.exists():
        print(f"ERROR: Test image not found at {IMAGE_PATH}")
        sys.exit(1)

    image_bytes = IMAGE_PATH.read_bytes()
    print(f"Test image: {IMAGE_PATH} ({len(image_bytes)//1024} KB)")
    print()

    results = []
    for claim in CLAIMS:
        plot_id = claim["plot_id"]
        print(f"Submitting claim for {plot_id}...")
        try:
            result = submit_claim(claim, image_bytes)
            results.append(result)
            print(f"  verdict:             {result['status']}")
            print(f"  damage_category:     {result['gemma_damage_category']}")
            print(f"  confidence:          {result['gemma_confidence']:.2f}")
            print(f"  ndvi_delta_pct:      {result['ndvi_delta_pct']:.3f}")
            print(f"  corroboration_score: {result['corroboration_score']:.3f}")
            print(f"  reasoning:           {result['verdict_reasoning'][:80]}...")
            print()
        except Exception as e:
            print(f"  ERROR: {e}")
            print()

    verdicts = [r["status"] for r in results]
    unique_verdicts = set(verdicts)
    print("=" * 60)
    print(f"Verdicts: {verdicts}")
    print(f"Unique:   {unique_verdicts}")

    if len(unique_verdicts) >= 2:
        print("[PASS] At least 2 distinct verdicts - acceptance criterion met!")
    else:
        print("[FAIL] All verdicts identical - check NDVI data and fusion logic.")

    print()
    print("Get-claims endpoint:")
    with urllib.request.urlopen(f"{API_BASE}/get-claims", timeout=10) as resp:
        claims_list = json.loads(resp.read())
        for c in claims_list:
            print(f"  {c['plot_id']} -> {c['status']} (claim_id: {c['claim_id']})")


if __name__ == "__main__":
    main()
