import requests

try:
    response = requests.post(
        'http://127.0.0.1:8000/submit-claim',
        data={"plot_id": "foo", "latitude": 0, "longitude": 0, "captured_at": "foo"}
    )
    print(f"Status Code: {response.status_code}")
except Exception as e:
    print(f"Error: {e}")
