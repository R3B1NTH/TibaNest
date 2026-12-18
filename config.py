
import os
from pathlib import Path
from datetime import timedelta

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

# Load local environment variables from the project .env file.
load_dotenv(BASE_DIR / ".env")


class Config:
    # Application environment
    ENVIRONMENT = os.environ.get(
        "TIBANEST_ENV", "development"
    ).lower()

    # Never use a publicly known fallback secret.
    SECRET_KEY = os.environ.get("SECRET_KEY")

    if not SECRET_KEY or len(SECRET_KEY) < 32:
        raise RuntimeError(
            "A SECRET_KEY of at least 32 characters must be "
            "configured in your .env file."
        )

    # Database
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{BASE_DIR / 'instance' / 'tibanest.db'}"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Session security
    SESSION_COOKIE_NAME = "tibanest_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = (
        os.environ.get("COOKIE_SECURE", "false").lower() == "true"
    )

    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)

    # Remember-me cookie security
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE
    REMEMBER_COOKIE_SAMESITE = "Lax"

    # CSRF protection
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600

    # Request protection
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB

    # Production must use HTTPS.
    if ENVIRONMENT == "production" and not SESSION_COOKIE_SECURE:
        raise RuntimeError(
            "Production requires COOKIE_SECURE=true and HTTPS."
        )
