import sys
from pathlib import Path
from fastapi.testclient import TestClient
from main import app
import json

client = TestClient(app)

def run_tests():
    print("Testing Landing Page /")
    res = client.get("/")
    assert res.status_code == 200, "Landing page should load"
    print("✅ Landing page loaded")
    
    print("\nTesting Auth (Farmer - ramen_das)")
    res = client.post("/auth/login", json={"username": "ramen_das", "password": "verifasal2026"})
    assert res.status_code == 200
    farmer_token = res.json()["token"]
    print("✅ Farmer login successful")

    print("\nTesting Auth (Reviewer)")
    res = client.post("/auth/login", json={"username": "reviewer", "password": "verifasal2026"})
    assert res.status_code == 200
    reviewer_token = res.json()["token"]
    print("✅ Reviewer login successful")

    print("\nTesting Plot ID restriction for Farmer")
    # Farmer ramen_das (plot_001) tries to submit for plot_002
    res = client.post(
        "/submit-claim",
        headers={"Authorization": f"Bearer {farmer_token}"},
        data={
            "plot_id": "plot_002",
            "latitude": 23.0,
            "longitude": 87.0,
            "captured_at": "2026-07-04T10:00:00Z"
        },
        files={"image": ("test.jpg", b"dummy image data", "image/jpeg")}
    )
    assert res.status_code == 403
    assert "own plot" in res.json()["detail"]
    print("✅ Farmer plot restriction works (HTTP 403 on mismatched plot)")
    
    print("\nTesting /get-claims as reviewer")
    res = client.get("/get-claims", headers={"Authorization": f"Bearer {reviewer_token}"})
    assert res.status_code == 200
    print("✅ Reviewer can access /get-claims")

    print("\nTesting /get-claims as farmer (should fail)")
    res = client.get("/get-claims", headers={"Authorization": f"Bearer {farmer_token}"})
    assert res.status_code == 403
    print("✅ Farmer denied access to /get-claims (HTTP 403)")

if __name__ == "__main__":
    run_tests()
    print("\nAll auth and routing tests passed!")
