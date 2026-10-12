import os

from dotenv import load_dotenv

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET", "")

if len(JWT_SECRET) < 32:
    raise RuntimeError(
        "JWT_SECRET must be set in the project root .env file "
        "and contain at least 32 characters."
    )
