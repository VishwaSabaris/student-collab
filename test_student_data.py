import getpass
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE_URL = "http://127.0.0.1:8000"

TEST_EMAIL_EXPECTED = "vishwa369412@gmail.com"
ORIGINAL_EMAIL_EXPECTED = "vishwasabaris655@gmail.com"
TEST_PROFILE_EXPECTED = "Discovery Test Student"
ORIGINAL_PROFILE_EXPECTED = "Vishwa"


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
            result = json.loads(body)
        except json.JSONDecodeError:
            result = body
        return error.code, result
    except URLError as error:
        raise SystemExit(f"Cannot connect to API: {error.reason}")


def require_success(label, status, result, expected=(200, 201)):
    if status not in expected:
        print(f"{label} failed: HTTP {status}")
        print(result)
        raise SystemExit(1)

    print(f"{label}: SUCCESS (HTTP {status})")


def login(email, password, label):
    status, result = api_request(
        "/api/v1/auth/login",
        method="POST",
        payload={"email": email, "password": password},
    )
    require_success(label, status, result, expected=(200,))
    return result["access_token"]


def list_records(path, token, label):
    status, result = api_request(path, token=token)
    require_success(label, status, result, expected=(200,))

    if not isinstance(result, list):
        raise SystemExit(
            f"Unexpected response from {path}: expected a list."
        )

    return result


def add_skill_if_missing(skill, existing, token):
    name = skill["name"].casefold()

    if any(item["name"].casefold() == name for item in existing):
        print(f"SKIP existing skill: {skill['name']}")
        return

    status, result = api_request(
        "/api/v1/skills",
        method="POST",
        payload=skill,
        token=token,
    )
    require_success(f"Create skill {skill['name']}", status, result)
    existing.append(result)


def add_interest_if_missing(interest, existing, token):
    topic = interest["topic"].casefold()

    if any(item["topic"].casefold() == topic for item in existing):
        print(f"SKIP existing interest: {interest['topic']}")
        return

    status, result = api_request(
        "/api/v1/learning-interests",
        method="POST",
        payload=interest,
        token=token,
    )
    require_success(
        f"Create interest {interest['topic']}",
        status,
        result,
    )
    existing.append(result)


print("=== Authenticate test student ===")
test_email = input("Test student email: ").strip().lower()

if test_email != TEST_EMAIL_EXPECTED:
    raise SystemExit(
        "Wrong test account email. Expected the existing Discovery Test Student account."
    )

test_password = getpass.getpass("Test student password: ")
test_token = login(test_email, test_password, "Test student login")

print("\n=== Verify existing test-student profile ===")
status, profile = api_request(
    "/api/v1/profiles/a381f33d-bcb4-4c3a-bef6-dd18ee025ca4",
    token=test_token,
)
require_success("Read test-student profile", status, profile, expected=(200,))

if profile.get("full_name") != TEST_PROFILE_EXPECTED:
    raise SystemExit(
        "Profile identity mismatch. No test data was added."
    )

print("Verified profile:", profile["full_name"])

print("\n=== Check existing data ===")
skills = list_records("/api/v1/skills", test_token, "List skills")
projects = list_records("/api/v1/projects", test_token, "List projects")
interests = list_records(
    "/api/v1/learning-interests",
    test_token,
    "List learning interests",
)

print(f"Existing skills: {len(skills)}")
print(f"Existing projects: {len(projects)}")
print(f"Existing learning interests: {len(interests)}")

print("\n=== Add missing skills ===")
for skill in [
    {
        "name": "Python",
        "category": "technical",
        "proficiency": "intermediate",
    },
    {
        "name": "Communication",
        "category": "non_technical",
        "proficiency": "intermediate",
    },
]:
    add_skill_if_missing(skill, skills, test_token)

print("\n=== Check before creating project ===")
project = {
    "title": "Student Collaboration Platform",
    "description": (
        "A platform that helps students discover teammates "
        "for hackathons and collaborative projects."
    ),
    "technologies": "Python, FastAPI, PostgreSQL, React",
    "github_url": "https://github.com/",
}

if any(
    item.get("title", "").casefold() == project["title"].casefold()
    for item in projects
):
    print("SKIP existing project:", project["title"])
else:
    status, result = api_request(
        "/api/v1/projects",
        method="POST",
        payload=project,
        token=test_token,
    )
    require_success("Create project", status, result)
    projects.append(result)

print("\n=== Add missing learning interests ===")
for interest in [
    {"topic": "Artificial Intelligence", "status": "learning"},
    {"topic": "Cloud Computing", "status": "interested"},
]:
    add_interest_if_missing(interest, interests, test_token)

print("\n=== Authenticate original account ===")
original_email = input("Original account email: ").strip().lower()

if original_email != ORIGINAL_EMAIL_EXPECTED:
    raise SystemExit("Wrong original account email.")

original_password = getpass.getpass("Original account password: ")
original_token = login(
    original_email,
    original_password,
    "Original account login",
)

print("\n=== Verify student discovery ===")
status, result = api_request(
    "/api/v1/students?limit=50",
    token=original_token,
)
require_success("Student discovery", status, result, expected=(200,))

matches = [
    student
    for student in result.get("items", [])
    if student.get("full_name") == TEST_PROFILE_EXPECTED
    and student.get("user_id") == "a381f33d-bcb4-4c3a-bef6-dd18ee025ca4"
]

if not matches:
    raise SystemExit(
        "Test student not found in discovery. Check account status and API response."
    )

student = matches[0]
print("Test student found:", student["full_name"])
print("Skills:", json.dumps(student.get("skills", []), indent=2))
print("Projects:", json.dumps(student.get("projects", []), indent=2))
print(
    "Learning interests:",
    json.dumps(student.get("learning_interests", []), indent=2),
)

print("\nALL CHECKS COMPLETED.")
