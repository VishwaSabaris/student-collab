import getpass
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE_URL = "http://127.0.0.1:8000"
EXPECTED_NAME = "Discovery Test Student"


def api_request(path, token):
    request = Request(
        f"{BASE_URL}{path}",
        headers={"Authorization": f"Bearer {token}"},
        method="GET",
    )

    try:
        with urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read().decode())
    except HTTPError as error:
        body = error.read().decode()
        try:
            result = json.loads(body)
        except json.JSONDecodeError:
            result = body
        return error.code, result
    except URLError as error:
        raise SystemExit(f"Cannot connect to API: {error.reason}")


email = input("Original account email: ").strip().lower()
password = getpass.getpass("Original account password: ")

request = Request(
    f"{BASE_URL}/api/v1/auth/login",
    data=json.dumps({"email": email, "password": password}).encode(),
    headers={"Content-Type": "application/json"},
    method="POST",
)

try:
    with urlopen(request, timeout=10) as response:
        login_result = json.loads(response.read().decode())
except HTTPError as error:
    raise SystemExit(
        f"Login failed: HTTP {error.code} - {error.read().decode()}"
    )
except URLError as error:
    raise SystemExit(f"Cannot connect to API: {error.reason}")

token = login_result["access_token"]
print("\nLogin successful.\n")

tests = [
    ("Name search", {"q": EXPECTED_NAME}, True),
    ("Department search", {"q": "CSE-AI&ML"}, True),
    ("Python skill filter", {"skill": "Python"}, True),
    ("AI learning-topic filter", {"topic": "Artificial Intelligence"}, True),
    ("Unmatched name search", {"q": "NoSuchStudentXYZ"}, False),
]

for label, params, should_find in tests:
    query = urlencode({**params, "limit": 50})
    status, result = api_request(
        f"/api/v1/students?{query}",
        token,
    )

    if status != 200:
        print(f"FAIL: {label} returned HTTP {status}")
        print(result)
        continue

    items = result.get("items", [])
    found = any(
        student.get("full_name") == EXPECTED_NAME
        for student in items
    )

    passed = found == should_find
    print(
        f"{'PASS' if passed else 'FAIL'}: {label} "
        f"(total={result.get('total')}, test_student_found={found})"
    )

    if not passed:
        print(json.dumps(result, indent=2))

print("\nFilter tests completed.")
