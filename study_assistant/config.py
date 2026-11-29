"""Application configuration loaded from environment variables."""

import os

try:  # python-dotenv is optional; load a local .env if it is installed.
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass


class Config:
    """Default settings. Values can be overridden with environment variables."""

    SECRET_KEY = os.environ.get("FLASK_SECRET_KEY", "dev-only-secret-key")
    DATABASE_PATH = os.environ.get("DATABASE_PATH", "instance/study_assistant.db")
    ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")
    CLAUDE_TIMEOUT_SECONDS = float(os.environ.get("CLAUDE_TIMEOUT_SECONDS", "60"))

    # Upload limit enforced by Flask (bytes). Matches validation.MAX_UPLOAD_BYTES.
    MAX_CONTENT_LENGTH = 256 * 1024
    TESTING = False
