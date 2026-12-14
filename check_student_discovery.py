import getpass
import json
import base64
import urllib.request
import urllib.error

BASE = "http://127.0.0.1:8000"

email = input("Account email: ").strip()
password = getpass.getpass("Password (hidden): ")

payload = json.dumps({
    "email": email,
    "password": password
}).encode()

request = urllib.request.Request(
    f"{BASE}/api/v1/auth/login",
    data=payload,
    headers={"Content-Type": "application/json"},
    method="POST"
)

try:
    with urllib.request.urlopen(request, timeout=10) as response:
        login = json.load(response)
except urllib.error.HTTPError as error:
    print("Login failed:", error.code)
    print(error.read().decode())
    raise SystemExit(1)

token = login.get("access_token")

if not token:
    print("No access token returned.")
    raise SystemExit(1)

print("\nLOGIN: SUCCESS")

jwt_payload = token.split(".")[1]
jwt_payload += "=" * (-len(jwt_payload) % 4)
claims = json.loads(base64.urlsafe_b64decode(jwt_payload))
user_id = claims.get("sub")


def get_api(path):
    request = urllib.request.Request(
        f"{BASE}{path}",
        headers={"Authorization": f"Bearer {token}"}
    )

    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read().decode())


status, profile = get_api(f"/api/v1/profiles/{user_id}")

print("\n========== PROFILE CHECK ==========")
print("HTTP status:", status)

if status == 200:
    print("Name:", profile.get("full_name"))
    print("College:", profile.get("college"))
    print("Department:", profile.get("department"))
else:
    print("Response:", profile)

status, data = get_api("/api/v1/students?limit=5")

print("\n========== STUDENT DISCOVERY ==========")
print("HTTP status:", status)

if status == 200:
    print("Total students:", data.get("total"))
    print("Returned students:", len(data.get("items", [])))

    for student in data.get("items", []):
        print("\nName:", student.get("full_name"))
        print("Department:", student.get("department"))
        print("Skills:", ", ".join(student.get("skills", [])))
else:
    print("Response:", data)
