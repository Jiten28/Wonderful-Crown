import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


def _load_dotenv(path=os.path.join(BASE_DIR, ".env")):
    """Minimal .env loader (no extra dependency). Real environment
    variables always win over values in the file."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


_load_dotenv()


class Config:

    SECRET_KEY = os.getenv("SECRET_KEY", "mediverse_secret_key")

    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "jwt_secret_key")

    _db_url = os.getenv("DATABASE_URL", "sqlite:///mediverse.db")
    # Render/Heroku hand out "postgres://", SQLAlchemy 2 needs "postgresql://"
    if _db_url.startswith("postgres://"):
        _db_url = _db_url.replace("postgres://", "postgresql://", 1)
    SQLALCHEMY_DATABASE_URI = _db_url

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "").strip().lower()

    # Avatar uploads: cap request size at 4 MB
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024

    # Cache static files for a week in the browser
    SEND_FILE_MAX_AGE_DEFAULT = 60 * 60 * 24 * 7

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
