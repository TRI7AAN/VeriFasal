import requests

try:
    response = requests.post(
        'http://127.0.0.1:8000/auth/login',
        json={"username": "ramen_das", "password": "verifasal2026"}
    )
    print(f"Status Code: {response.status_code}")
    print(f"Response Body: {response.text}")
    print(f"Response Headers: {response.headers}")
    print(f"Request Method: {response.request.method}")
    print(f"Request URL: {response.request.url}")
except Exception as e:
    print(f"Error: {e}")
