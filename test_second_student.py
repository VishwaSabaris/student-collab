import getpass
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE_URL = "http://127.0.0.1:8000"


def api_request(path, method="GET", payload=None, token=None):
    headers = {"Content-Type": "application/json"}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")

    request = Request(
        f"{BASE_URL}{path}",
        data=data,
        headers=headers,
        method=method,
    )

    try:
        with urlopen(request, timeout=10) as response:
            body = response.read().decode("utf-8")
            return response.status, json.loads(body) if body else {}
    except HTTPError as error:
        body = error.read().decode("utf-8")
        try:
            details = json.loads(body)
        except json.JSONDecodeError:
            details = body
        return error.code, details
    except URLError as error:
        raise SystemExit(f"Cannot connect to API: {error.reason}")


email = input("New test student email: ").strip()
password = getpass.getpass("New test student password (12+ characters): ")

status, result = api_request(
    "/api/v1/auth/register",
    method="POST",
    payload={"email": email, "password": password},
)

if status != 201:
    print("Registration failed:", status, result)
    raise SystemExit(1)

print("Registration successful.")

status, result = api_request(
    "/api/v1/auth/login",
    method="POST",
    payload={"email": email, "password": password},
)

if status != 200:
    print("Login failed:", status, result)
    raise SystemExit(1)

token = result["access_token"]
print("Login successful.")

profile = {
    "full_name": "Discovery Test Student",
    "college": "KITCBE",
    "department": "CSE-AI&ML",
    "year_of_study": 2,
    "bio": "Test account for validating student discovery.",
    "github_url": "https://github.com/",
}

status, result = api_request(
    "/api/v1/profiles",
    method="POST",
    payload=profile,
    token=token,
)

if status not in (200, 201):
    print("Profile creation failed:", status, result)
    raise SystemExit(1)

print("Test student profile created successfully.")
print("Test student ID:", result.get("user_id", result.get("id", "see API response")))
print("Now log in with your original account and test student discovery.")
