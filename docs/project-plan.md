# Project Planning Document — AI Study Assistant

**Student:** Zaid Awadallah
**Project type:** AI-Assisted Software Development Project
**AI tool used:** Claude (Anthropic)

---

## 1. Problem Statement
Turning lecture notes into flashcards and practice questions takes a lot of
time, so most students don't bother. They just re-read their notes, which
doesn't help much. Testing yourself is what actually makes things stick. I
wanted a quick tool where you drop in your own notes and get study material
back right away.

## 2. Project Objectives
1. Build a web app that turns notes into a summary, key terms, flashcards and a quiz with one click.
2. Use Claude to make the study material as good as possible.
3. Make sure the app still works without an API key or internet (offline backup).
4. Write clean, organized code with input checks, error handling and tests.
5. Use AI throughout the project and keep track of it in an AI usage log.
6. Use Git and GitHub, committing in small steps as the project grows.

## 3. Functional Requirements (summary)
Full list in [`requirements.md`](../requirements.md).
- Paste or upload notes (`.txt`/`.md`).
- Generate summary, key terms, flashcards, multiple-choice quiz.
- Claude engine with automatic offline fallback.
- Save, list, open, delete and export study sets.
- Interactive flashcards and auto-graded quiz.
- JSON API endpoint.

## 4. System Features
| Feature | Description |
|---------|-------------|
| Note input | Text area plus file upload, with live character counter. |
| Summary | 3–5 sentence summary of the material. |
| Key terms | Most important terms in the material. |
| Flashcards | Click-to-flip cards with question on front, answer on back. |
| Quiz | 4-option multiple choice, graded in the browser with a score. |
| Engine switch | Uses Claude if `ANTHROPIC_API_KEY` is set; otherwise offline. |
| Fallback | Claude errors fall back to offline engine with a notice. |
| History | All study sets saved to SQLite; can be reopened or deleted. |
| Export | Download any study set as JSON. |
| API | `POST /api/generate` returns a study set as JSON. |

## 5. Software Design

### 5.1 Architecture
Layered design. Each layer only talks to the one below it.

```
┌──────────────────────────────────────────────┐
│  Presentation: Jinja2 templates + CSS + JS   │  templates/, static/
├──────────────────────────────────────────────┤
│  Web layer: Flask routes (blueprint)         │  routes.py
├──────────────┬───────────────┬───────────────┤
│  Validation  │ Study service │   Storage     │  validation.py, service.py, storage.py
├──────────────┴───────┬───────┴───────────────┤
│  Engines: ClaudeEngine | LocalEngine          │  claude_engine.py, local_engine.py
├──────────────────────┴───────────────────────┤
│  Text utilities (tokenize, sentences, terms) │  text_utils.py
└──────────────────────────────────────────────┘
```

### 5.2 Modules
| Module | Responsibility |
|--------|----------------|
| `config.py` | Reads settings from environment variables. |
| `models.py` | `Flashcard`, `QuizQuestion`, `StudySet` dataclasses + JSON (de)serialization. |
| `text_utils.py` | Sentence splitting, tokenizing, stop words, key-term scoring. |
| `local_engine.py` | Offline generator: extractive summary, definition-based flashcards, cloze quiz. |
| `claude_engine.py` | Builds the prompt, calls the Anthropic API, parses and validates JSON. |
| `service.py` | Chooses an engine and handles fallback. |
| `validation.py` | Validates text, title, counts and uploads. |
| `storage.py` | SQLite repository (save/list/get/delete). |
| `routes.py` | HTTP routes and error handlers. |

### 5.3 Data Model
SQLite table `study_sets`:

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | auto-increment |
| title | TEXT | required |
| source_text | TEXT | original notes |
| engine | TEXT | `claude` or `local` |
| payload | TEXT | JSON: summary, key_terms, flashcards, quiz |
| created_at | TEXT | ISO-8601 UTC |

### 5.4 Main Flow
1. User submits notes → `routes.generate`.
2. `validation` checks the input; on failure the form is shown again with errors.
3. `service.generate_study_set` tries `ClaudeEngine` (if configured), else/then `LocalEngine`.
4. Result is saved by `storage.save` and the user is redirected to `/sets/<id>`.

## 6. Technology Stack
| Layer | Technology |
|-------|-----------|
| Language | Python 3.10+ |
| Web framework | Flask 3 |
| AI | Anthropic Claude API (`anthropic` SDK) |
| Database | SQLite (Python standard library) |
| Front end | HTML (Jinja2), CSS, vanilla JavaScript |
| Testing | pytest |
| Version control | Git + GitHub |
| AI dev tool | Claude |

## 7. Development Timeline
| Week | Milestone | Deliverables |
|------|-----------|--------------|
| 1 | Planning | Idea, problem statement, requirements.md, this plan |
| 2 | Core engine | Text utilities, offline summary/flashcards/quiz |
| 3 | AI integration | Claude engine, prompt design, fallback service |
| 4 | Persistence + validation | SQLite storage, input validation |
| 5 | Web app | Flask routes, templates, CSS, interactive JS |
| 6 | Testing + debugging | pytest suite, bug fixes |
| 7 | Documentation | README, AI usage log, screenshots |
| 8 | Final review | Demo, GitHub cleanup, submission |
