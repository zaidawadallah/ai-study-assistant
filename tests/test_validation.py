import pytest

from study_assistant.validation import (
    MAX_TEXT_CHARS,
    MAX_UPLOAD_BYTES,
    UploadError,
    default_title,
    read_uploaded_text,
    validate_generation_input,
)

GOOD_TEXT = "TCP is a reliable transport protocol used across the internet. " * 2


def test_valid_input_uses_defaults():
    result = validate_generation_input(GOOD_TEXT)
    assert result.is_valid
    assert result.num_flashcards == 8 and result.num_questions == 5
    assert result.engine == "auto"
    assert result.title.startswith("TCP is a reliable")


@pytest.mark.parametrize("text, message", [
    ("", "paste your notes"),
    (None, "paste your notes"),
    ("too short", "at least"),
    ("x" * (MAX_TEXT_CHARS + 1), "too long"),
])
def test_text_errors(text, message):
    result = validate_generation_input(text)
    assert not result.is_valid
    assert message in result.errors["text"]


@pytest.mark.parametrize("value", ["abc", "2", "21", "-5", "3.5", True])
def test_bad_flashcard_counts(value):
    assert "num_flashcards" in validate_generation_input(GOOD_TEXT, num_flashcards=value).errors


def test_counts_accept_strings_and_ints():
    result = validate_generation_input(GOOD_TEXT, num_flashcards="12", num_questions=15)
    assert result.is_valid and result.num_flashcards == 12 and result.num_questions == 15


def test_title_rules():
    assert "title" in validate_generation_input(GOOD_TEXT, title="x" * 121).errors
    assert validate_generation_input(GOOD_TEXT, title="  My   Notes ").title == "My Notes"


def test_bad_engine():
    assert "engine" in validate_generation_input(GOOD_TEXT, engine="gpt").errors


def test_windows_line_endings_are_normalised():
    assert "\r" not in validate_generation_input(GOOD_TEXT.replace(". ", ".\r\n")).text


def test_default_title_truncates():
    assert default_title("# " + "a" * 100).endswith("...")
    assert default_title("") == "Untitled study set"


def test_read_upload_ok():
    assert read_uploaded_text("notes.TXT", "héllo".encode("utf-8")) == "héllo"
    assert read_uploaded_text("notes.md", "caf\xe9".encode("cp1252")) == "café"


@pytest.mark.parametrize("filename, data, message", [
    ("notes.pdf", b"data", "Only .txt"),
    ("noextension", b"data", "Only .txt"),
    ("", b"data", "no name"),
    ("notes.txt", b"   ", "empty"),
    ("notes.txt", b"a" * (MAX_UPLOAD_BYTES + 1), "too large"),
])
def test_read_upload_errors(filename, data, message):
    with pytest.raises(UploadError, match=message):
        read_uploaded_text(filename, data)
