"""Chooses a generation engine and handles fallback between engines."""

from __future__ import annotations

import logging

from .claude_engine import ClaudeEngine, ClaudeEngineError
from .local_engine import LocalEngine
from .models import StudySet

logger = logging.getLogger(__name__)

FALLBACK_NOTICE = (
    "Claude was unavailable, so this study set was made with the offline engine."
)


class StudyService:
    """Generates study sets, preferring Claude and falling back to offline."""

    def __init__(self, claude_engine: ClaudeEngine | None = None, local_engine: LocalEngine | None = None):
        self.claude_engine = claude_engine
        self.local_engine = local_engine or LocalEngine()

    @classmethod
    def from_config(cls, config) -> "StudyService":
        """Build the service from a Flask config mapping."""
        claude = None
        api_key = config.get("ANTHROPIC_API_KEY", "")
        if api_key:
            try:
                claude = ClaudeEngine(
                    api_key=api_key,
                    model=config.get("CLAUDE_MODEL", "claude-sonnet-5-5"),
                    timeout=config.get("CLAUDE_TIMEOUT_SECONDS", 60.0),
                )
            except Exception:  # e.g. SDK not installed
                logger.exception("Could not start Claude engine; using offline engine only.")
        return cls(claude_engine=claude)

    @property
    def active_engine_name(self) -> str:
        return ClaudeEngine.name if self.claude_engine else LocalEngine.name

    def generate(self, text: str, title: str, num_flashcards: int, num_questions: int,
                 prefer: str = "auto") -> StudySet:
        """Generate a study set.

        prefer: "auto" uses Claude if configured, "local" forces the offline engine.
        """
        if prefer != "local" and self.claude_engine is not None:
            try:
                return self.claude_engine.generate(text, title, num_flashcards, num_questions)
            except ClaudeEngineError as exc:
                logger.warning("Falling back to offline engine: %s", exc)
                study_set = self.local_engine.generate(text, title, num_flashcards, num_questions)
                study_set.notice = FALLBACK_NOTICE
                return study_set

        return self.local_engine.generate(text, title, num_flashcards, num_questions)
