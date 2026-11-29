"""Shared pytest fixtures."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from study_assistant import create_app  # noqa: E402
from study_assistant.local_engine import LocalEngine  # noqa: E402
from study_assistant.service import StudyService  # noqa: E402

SAMPLE_PATH = os.path.join(os.path.dirname(__file__), "sample_notes.txt")


@pytest.fixture
def sample_notes() -> str:
    with open(SAMPLE_PATH, encoding="utf-8") as handle:
        return handle.read()


@pytest.fixture
def app(tmp_path):
    """App with a temporary database and the offline engine only."""
    application = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": str(tmp_path / "test.db"),
            "STUDY_SERVICE": StudyService(local_engine=LocalEngine(seed=42)),
            "SECRET_KEY": "test",
        }
    )
    return application


@pytest.fixture
def client(app):
    return app.test_client()
