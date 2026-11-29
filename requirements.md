# Requirements Specification — AI Study Assistant

**Author:** Zaid Awadallah
**Version:** 1.0
**Last updated:** November 2026

## 1. Project Scope

### 1.1 Purpose
The AI Study Assistant is a web app that takes your course material (lecture
notes, textbook sections, slide text) and turns it into things you can study
with: a summary, key terms, flashcards, and a multiple-choice quiz that grades
itself.

### 1.2 In Scope
- Pasting notes or uploading a `.txt` / `.md` file.
- Generating a summary, key terms, flashcards and a quiz.
- Two generation engines: Claude (Anthropic API) and a built-in offline engine.
- Automatic fallback to the offline engine if the AI service fails.
- Saving every generated study set and browsing/deleting past sets.
- Interactive flashcards (flip) and a quiz with instant scoring.
- Exporting a study set as JSON.

### 1.3 Out of Scope
- User accounts, login, or multi-user sharing.
- PDF, Word, or image (OCR) input.
- Spaced-repetition scheduling.
- Mobile apps (the web UI is responsive, but no native app).

## 2. Functional Requirements

| ID | Requirement |
|----|-------------|
| FR-1 | The user shall be able to paste text into a form or upload a `.txt`/`.md` file. |
| FR-2 | The user shall be able to give the study set a title (optional; a default title is generated). |
| FR-3 | The user shall be able to choose the number of flashcards (3–20) and quiz questions (3–15). |
| FR-4 | The system shall generate a summary of the material (3–5 sentences). |
| FR-5 | The system shall extract key terms from the material. |
| FR-6 | The system shall generate question/answer flashcards. |
| FR-7 | The system shall generate multiple-choice questions, each with 4 options and exactly one correct answer. |
| FR-8 | The system shall use Claude when an API key is configured, and the offline engine otherwise. |
| FR-9 | If the Claude request fails or returns invalid data, the system shall fall back to the offline engine and tell the user. |
| FR-10 | The system shall save each study set with its title, source text, engine used and timestamp. |
| FR-11 | The user shall be able to list, open and delete saved study sets. |
| FR-12 | The user shall be able to flip flashcards and take the quiz, then see a score and the correct answers. |
| FR-13 | The user shall be able to download a study set as JSON. |
| FR-14 | The system shall expose a JSON API endpoint (`POST /api/generate`) for programmatic use. |

## 3. Non-Functional Requirements

| ID | Category | Requirement |
|----|----------|-------------|
| NFR-1 | Performance | The offline engine shall generate a study set for 5,000 words in under 2 seconds. |
| NFR-2 | Reliability | The app shall never show a raw stack trace; all errors show a friendly message. |
| NFR-3 | Security | The API key shall be read from environment variables only, never stored in code or the database. |
| NFR-4 | Security | All user text shall be HTML-escaped when rendered (Jinja2 autoescape). |
| NFR-5 | Validation | Input shall be 50–20,000 characters; uploads limited to 200 KB and `.txt`/`.md`. |
| NFR-6 | Usability | The UI shall work on desktop and mobile screen widths. |
| NFR-7 | Maintainability | Code shall be modular (engine, validation, storage, routes in separate modules) and documented with docstrings. |
| NFR-8 | Testability | Core logic shall be covered by automated `pytest` tests that run without network access. |
| NFR-9 | Portability | The app shall run on Windows, macOS and Linux with Python 3.10+. |

## 4. Assumptions and Constraints
- Users have Python 3.10 or newer installed.
- Input text is English; the offline engine's stop-word list is English only.
- Claude features need an internet connection and a valid Anthropic API key; without one the app still works fully using the offline engine.
- SQLite is sufficient because the app is single-user and local.
- The quality of offline-generated questions is lower than Claude's; this is an accepted trade-off for working offline.
