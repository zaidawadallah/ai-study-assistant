"""Input validation for the web form, file uploads and JSON API."""

from __future__ import annotations

from dataclasses import dataclass, field

MIN_TEXT_CHARS = 50
MAX_TEXT_CHARS = 20_000
MAX_TITLE_CHARS = 120
MAX_UPLOAD_BYTES = 200 * 1024
ALLOWED_EXTENSIONS = {".txt", ".md"}

FLASHCARD_RANGE = (3, 20)
QUESTION_RANGE = (3, 15)
DEFAULT_FLASHCARDS = 8
DEFAULT_QUESTIONS = 5
ENGINE_CHOICES = {"auto", "local"}


@dataclass
class GenerationRequest:
    """Clean, validated input for generating a study set."""

    text: str = ""
    title: str = ""
    num_flashcards: int = DEFAULT_FLASHCARDS
    num_questions: int = DEFAULT_QUESTIONS
    engine: str = "auto"
    errors: dict[str, str] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return not self.errors


def validate_generation_input(
    text: str | None,
    title: str | None = None,
    num_flashcards=None,
    num_questions=None,
    engine: str | None = None,
) -> GenerationRequest:
    """Validate raw input and return a GenerationRequest.

    Never raises for bad user input; problems are collected in ``errors`` keyed
    by field name so the form can show them next to the right field.
    """
    request = GenerationRequest()

    cleaned_text = (text or "").replace("\r\n", "\n").strip()
    if not cleaned_text:
        request.errors["text"] = "Please paste your notes or upload a file."
    elif len(cleaned_text) < MIN_TEXT_CHARS:
        request.errors["text"] = f"Notes must be at least {MIN_TEXT_CHARS} characters."
    elif len(cleaned_text) > MAX_TEXT_CHARS:
        request.errors["text"] = (
            f"Notes are too long ({len(cleaned_text):,} characters). "
            f"The limit is {MAX_TEXT_CHARS:,}."
        )
    request.text = cleaned_text

    cleaned_title = " ".join((title or "").split())
    if len(cleaned_title) > MAX_TITLE_CHARS:
        request.errors["title"] = f"Title must be {MAX_TITLE_CHARS} characters or fewer."
    request.title = cleaned_title or default_title(cleaned_text)

    request.num_flashcards = _validate_int(
        num_flashcards, DEFAULT_FLASHCARDS, FLASHCARD_RANGE, "num_flashcards", "Flashcards", request.errors
    )
    request.num_questions = _validate_int(
        num_questions, DEFAULT_QUESTIONS, QUESTION_RANGE, "num_questions", "Quiz questions", request.errors
    )

    request.engine = (engine or "auto").strip().lower()
    if request.engine not in ENGINE_CHOICES:
        request.errors["engine"] = "Engine must be 'auto' or 'local'."

    return request


def _validate_int(value, default: int, bounds: tuple[int, int], key: str, label: str, errors: dict) -> int:
    if value is None or (isinstance(value, str) and not value.strip()):
        return default
    if isinstance(value, bool):  # bool is a subclass of int; reject it explicitly.
        errors[key] = f"{label} must be a whole number."
        return default
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        errors[key] = f"{label} must be a whole number."
        return default
    low, high = bounds
    if not low <= number <= high:
        errors[key] = f"{label} must be between {low} and {high}."
        return default
    return number


def default_title(text: str) -> str:
    """Use the first line of the notes (shortened) as a title."""
    for line in text.splitlines():
        line = line.strip(" #*-\t")
        if line:
            return line if len(line) <= 60 else line[:57].rstrip() + "..."
    return "Untitled study set"


class UploadError(ValueError):
    """Raised when an uploaded file is not acceptable."""


def read_uploaded_text(filename: str, data: bytes) -> str:
    """Validate an uploaded file and return its text content."""
    if not filename:
        raise UploadError("The uploaded file has no name.")
    extension = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if extension not in ALLOWED_EXTENSIONS:
        raise UploadError("Only .txt and .md files are supported.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise UploadError(f"File is too large. The limit is {MAX_UPLOAD_BYTES // 1024} KB.")
    if not data.strip():
        raise UploadError("The uploaded file is empty.")
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise UploadError("Could not read the file. Please save it as UTF-8 text.")
