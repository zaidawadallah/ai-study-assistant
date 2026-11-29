"""Data classes that describe a generated study set."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class Flashcard:
    """A single question/answer card."""

    front: str
    back: str


@dataclass
class QuizQuestion:
    """A multiple-choice question with exactly one correct option."""

    question: str
    options: list[str]
    answer_index: int
    explanation: str = ""

    @property
    def correct_option(self) -> str:
        return self.options[self.answer_index]


@dataclass
class StudySet:
    """Everything generated from one piece of source material."""

    title: str
    summary: str
    key_terms: list[str] = field(default_factory=list)
    flashcards: list[Flashcard] = field(default_factory=list)
    quiz: list[QuizQuestion] = field(default_factory=list)
    engine: str = "local"
    notice: str = ""  # Shown to the user, e.g. when a fallback happened.

    def payload(self) -> dict:
        """Return the generated content (without title/engine) as a dict."""
        return {
            "summary": self.summary,
            "key_terms": list(self.key_terms),
            "flashcards": [asdict(card) for card in self.flashcards],
            "quiz": [asdict(question) for question in self.quiz],
        }

    def to_dict(self) -> dict:
        data = self.payload()
        data.update({"title": self.title, "engine": self.engine, "notice": self.notice})
        return data

    @classmethod
    def from_payload(cls, title: str, engine: str, payload: dict) -> "StudySet":
        """Rebuild a StudySet from a stored payload dict."""
        return cls(
            title=title,
            engine=engine,
            summary=payload.get("summary", ""),
            key_terms=list(payload.get("key_terms", [])),
            flashcards=[Flashcard(**card) for card in payload.get("flashcards", [])],
            quiz=[QuizQuestion(**q) for q in payload.get("quiz", [])],
        )
