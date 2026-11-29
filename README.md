# AI Study Assistant

Paste in your class notes and get a summary, key terms, flashcards and a
practice quiz back in a few seconds.

If you have a Claude API key, the app uses Claude to write the study material.
If you don't, it uses a simpler offline version I built in, so it works either
way. And if Claude has a problem in the middle of a request, the app quietly
switches to the offline version instead of crashing.

![Home page](docs/screenshots/01-home.png)

---

## Project Overview
Most of us study by re-reading our notes over and over, even though quizzing
yourself works a lot better. The problem is that making flashcards and practice
questions by hand takes forever, so people skip it. This app does that part for
you. You paste your notes (or upload a `.txt` / `.md` file), and you get
something you can actually study with. Everything you make is saved, so you can
come back to it before the exam.

I built this for the *AI-Assisted Software Development Project* and used Claude
throughout: planning, coding, testing, fixing bugs and writing the docs. The
details are in the [AI usage log](docs/ai-usage-log.md).

| Document | Link |
|----------|------|
| Requirements | [`requirements.md`](requirements.md) |
| Project plan | [`docs/project-plan.md`](docs/project-plan.md) |
| AI usage log | [`docs/ai-usage-log.md`](docs/ai-usage-log.md) |

## Features
- **Paste or upload notes**: `.txt` / `.md`, up to 20,000 characters, with live character counter.
- **Summary + key terms**: concise summary and the most important terms/phrases.
- **Flashcards**: click-to-flip cards built from definitions in your notes.
- **Quiz**: 4-option multiple-choice questions, graded instantly with explanations.
- **Two engines**: Claude for high-quality output; offline rule-based engine as a backup.
- **Automatic fallback**: if Claude errors or returns bad data, you still get a study set.
- **History**: all sets saved in SQLite; open, delete or **download as JSON**.
- **JSON API**: `POST /api/generate` for programmatic use.
- **Input validation & friendly errors**: no stack traces, clear messages next to each field.
- **Responsive UI**: works on desktop and phone.

## Installation

**Requirements:** Python 3.10+ and Git.

```bash
git clone https://github.com/zaidawadallah/ai-study-assistant.git
cd ai-study-assistant

python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

**Optional: enable Claude**

```bash
cp .env.example .env      # Windows: copy .env.example .env
# then edit .env and set ANTHROPIC_API_KEY=your-key
```

Without a key the app runs fully on the offline engine.

## Usage Guide

### Run the app
```bash
python run.py
```
Open <http://127.0.0.1:5000>.

### Create a study set
1. (Optional) enter a title.
2. Paste notes **or** choose a `.txt`/`.md` file.
3. Pick the number of flashcards (3–20) and quiz questions (3–15).
4. Choose **Best available** (Claude if configured) or **Offline only**.
5. Click **Generate study set**.

### Study
- **Summary** tab: summary and key terms.
- **Flashcards** tab: click a card to flip it.
- **Quiz** tab: answer, then **Check answers** for your score. **Try again** resets.
- **Original notes** tab: your source text.
- **Download JSON** exports the set; **Delete** removes it.
- **My study sets** lists everything you've made.

### API
```bash
curl -X POST http://127.0.0.1:5000/api/generate \
  -H "Content-Type: application/json" \
  -d '{"text": "TCP is a connection-oriented protocol ... (at least 50 chars)", "title": "Networks", "num_flashcards": 5, "num_questions": 3}'
```
Returns `201` with the study set JSON, or `400` with `{"error": ..., "fields": {...}}`.
`GET /health` reports which engine is active.

### Run the tests
```bash
python -m pytest -v
```
74 tests cover text processing, both engines (Claude is mocked, so no network
is needed), fallback, validation, storage and every route.

## Screenshots

| | |
|---|---|
| **Summary & key terms**<br>![Summary](docs/screenshots/02-summary.png) | **Flashcards (two flipped)**<br>![Flashcards](docs/screenshots/03-flashcards.png) |
| **Graded quiz**<br>![Quiz](docs/screenshots/04-quiz-graded.png) | **Study set history**<br>![History](docs/screenshots/05-history.png) |
| **Validation errors**<br>![Validation](docs/screenshots/06-validation-errors.png) | **Mobile view**<br>![Mobile](docs/screenshots/07-mobile.png) |

## Technologies Used
| Area | Technology |
|------|-----------|
| Language | Python 3 |
| Web framework | Flask 3 (blueprint + app factory) |
| AI | Anthropic Claude API (`anthropic` SDK) |
| Database | SQLite |
| Front end | Jinja2 templates, CSS, vanilla JavaScript |
| Testing | pytest |
| Version control | Git, GitHub |
| AI development tool | Claude |

## Project Structure
```
ai-study-assistant/
├── run.py                    # Entry point
├── requirements.txt / requirements.md / README.md
├── study_assistant/
│   ├── __init__.py           # App factory
│   ├── config.py             # Settings from environment variables
│   ├── models.py             # StudySet, Flashcard, QuizQuestion
│   ├── text_utils.py         # Sentence splitting, tokenizing, key terms
│   ├── local_engine.py       # Offline generator
│   ├── claude_engine.py      # Claude API generator + response validation
│   ├── service.py            # Engine selection + fallback
│   ├── validation.py         # Input/upload validation
│   ├── storage.py            # SQLite repository
│   ├── routes.py             # Web routes, API, error handlers
│   ├── templates/            # HTML
│   └── static/               # CSS + JS
├── tests/                    # pytest suite
└── docs/                     # Plan, AI usage log, screenshots
```

## Future Enhancements
- PDF and Word upload (with `pypdf` / `python-docx`).
- Spaced-repetition scheduling (SM-2) for flashcards.
- User accounts so sets can be shared with classmates.
- Export flashcards to Anki / Quizlet CSV.
- Streaming Claude responses for faster perceived speed.
- Track quiz scores over time with a progress chart.
- Deploy to a cloud host (Render, Railway) with PostgreSQL.

## Author
**Zaid Awadallah**: [GitHub](https://github.com/zaidawadallah) · [LinkedIn](https://www.linkedin.com/in/zaid-awad-39a4652b5/)
