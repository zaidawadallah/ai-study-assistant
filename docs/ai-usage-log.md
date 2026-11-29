# AI Usage Log — AI Study Assistant

**AI tool:** Claude (Anthropic)
**Student:** Zaid Awadallah

Each entry shows what I asked, what the AI gave back, what I changed after
looking at it, and how it ended up in the project. I listed the commit names
so you can match each entry to the Git history.

---

## Entry 1 — Choosing the project and writing requirements
**Prompt:**
> I have this project for class (attached). I want to pick something from the example list that I can build without paying for anything. Which one makes sense? Then write me a requirements.md with functional and non-functional requirements, assumptions and scope.

**AI response:** Recommended the *Student Study Assistant* (summary, flashcards, quiz from notes) with Claude as the AI and a rule-based offline engine as a backup so the app works with no API key. Produced a requirements document with 14 functional requirements, 9 non-functional requirements, scope and assumptions.

**Modifications:** Added explicit numeric limits (50–20,000 characters, 200 KB uploads, 3–20 flashcards, 3–15 questions) so the requirements are testable. Moved PDF upload and user accounts to "Out of Scope".

**Final result:** `requirements.md` (commit *Add requirements specification*).

---

## Entry 2 — Project plan and architecture
**Prompt:**
> Now help me make the project planning doc. I need the problem statement, objectives, features, software design, tech stack and a timeline. I'm using Flask, and I want the code split into layers so it's not one giant file.

**AI response:** Drafted the plan with a layered design (presentation → routes → validation/service/storage → engines → text utilities), a module table, the SQLite schema and a main request flow.

**Modifications:** Added an ASCII architecture diagram and a data-model table; matched timeline weeks to the actual commit order.

**Final result:** `docs/project-plan.md` (commit *Add project planning document*).

---

## Entry 3 — Data models and configuration
**Prompt:**
> Make me the data classes for a flashcard, a quiz question and the whole study set, and they need to save as JSON. Also a config file that reads the API key and other settings from environment variables, not hardcoded.

**AI response:** Dataclasses with `payload()`, `to_dict()` and `from_payload()`, and a `Config` class loading `ANTHROPIC_API_KEY`, `CLAUDE_MODEL`, database path and secret key, with optional `.env` support.

**Modifications:** Added a `notice` field to `StudySet` so the UI can tell the user when a fallback happened, and a `correct_option` property for tests and templates.

**Final result:** `study_assistant/models.py`, `study_assistant/config.py`.

---

## Entry 4 — Text-processing utilities
**Prompt:**
> I need some text helpers that don't use any extra libraries. Split notes into sentences (my notes have bullet points and line breaks), break text into words, drop words like "the" and "is", and find the key terms, including two-word ones like "congestion control".

**AI response:** `split_sentences`, `tokenize`, `content_words`, `word_frequencies` and `extract_key_terms`, which scores words by frequency and gives repeated bigrams a bonus.

**Modifications:** Added de-duplication so "congestion" is skipped when "congestion control" is already chosen.

**Final result:** `study_assistant/text_utils.py`.

---

## Entry 5 — Offline generation engine
**Prompt:**
> Build the offline engine. Summary from the most important sentences, flashcards from lines like "X is..." or "X: ...", and fill-in-the-blank multiple choice where the wrong answers are other key terms from the notes. Use a seed so I get the same output every time when testing.

**AI response:** `LocalEngine` with `summarize`, `make_flashcards` and `make_quiz`, using regex definition patterns and a seeded `random.Random`.

**Modifications:** None at first; tested it on real networking lecture notes (Entry 6).

**Final result:** `study_assistant/local_engine.py` (commit *Implement offline engine…*).

---

## Entry 6 — Debugging poor offline output
**Prompt:**
> Ran it on my networking notes and the output has problems. The title "Computer Networks - Lecture 5" turned into a flashcard, the key terms have verbs like "provides" and "control prevents", TCP shows up as "tcp", and the summary says the same thing about congestion control three times. Can you fix these?

**AI response:** (1) `is_heading()` to skip short lines without ending punctuation; (2) a `GENERIC_WORDS` filter for common verbs; (3) `_original_casing()` to restore the most common written form; (4) greedy summary selection with a redundancy penalty; (5) lowercasing leading articles ("What is a port number?").

**Modifications:** The first redundancy penalty was too weak (summary still repeated "congestion control"). Changed overlap to use content words only, squared the penalty and boosted the opening sentence, and skipped "For example…" sentences.

**Final result:** Commits *Fix heading detection, key-term casing and summary redundancy* and *Tune summary selection to reduce repeated topics*.

---

## Entry 7 — Claude API integration and prompt design
**Prompt:**
> Now hook it up to Claude. Send the notes and get back JSON with the summary, key terms, flashcards and quiz. Check everything that comes back, because it might wrap it in code blocks, add extra text, or give the wrong number of options.

**AI response:** System + user prompt asking for a strict JSON shape; `parse_json_response()` that handles fences/preambles; `build_study_set()` that drops malformed items; a `ClaudeEngineError` for any failure. Allows injecting a fake client for tests.

**Modifications:** Added rejection of duplicate options and booleans as indexes; asked the model to vary the correct answer's position; imported the SDK lazily so the app runs without it installed.

**Final result:** `study_assistant/claude_engine.py`.

---

## Entry 8 — Fallback service
**Prompt:**
> Make it use Claude if there's an API key and the offline engine if not. And if Claude fails for any reason, switch to offline and show a message so the user knows.

**AI response:** `StudyService` with `from_config()`, `active_engine_name` and `generate(prefer="auto"|"local")`.

**Modifications:** Added the "Offline only" option so users can skip the API even when a key exists.

**Final result:** `study_assistant/service.py`.

---

## Entry 9 — Input validation and storage
**Prompt:**
> Write the input checks for the form and the API: notes length, title, number of cards/questions, engine choice. Show the errors next to the right field instead of crashing. Only allow .txt and .md uploads. Then make the SQLite part to save, list, open and delete study sets.

**AI response:** `validate_generation_input()` returning a `GenerationRequest` with an `errors` dict, `read_uploaded_text()` with UTF-8/cp1252 decoding, and `StudySetRepository`.

**Modifications:** Normalized Windows line endings; rejected `True` as a number (bool is an int in Python); auto-generated a title from the first line when none is given.

**Final result:** `study_assistant/validation.py`, `study_assistant/storage.py`.

---

## Entry 10 — Flask routes, templates and front end
**Prompt:**
> Put the Flask app together: home page, generate, view a set, history, delete, download as JSON, an /api/generate endpoint and /health. Errors should show a nice page (JSON for API routes). Then the HTML/CSS/JS with tabs, flip cards and a quiz that grades itself in the browser.

**AI response:** `create_app()`, `routes.py` with all routes and error handlers, five Jinja templates, `style.css` and `app.js` (character counter, tabs, flip cards, quiz scoring, delete confirmation).

**Modifications:** Keep the user's text in the form after a validation error; disable the Generate button while submitting to prevent double posts; show the correct answer and explanation after grading.

**Final result:** `routes.py`, `templates/`, `static/`.

---

## Entry 11 — Writing the test suite
**Prompt:**
> Write pytest tests for everything. Fake the Claude part so the tests don't need internet. Cover the weird inputs, script tags in the title, uploads, API errors and the fallback.

**AI response:** 73 tests across 7 files, with a fake Anthropic client and a stub engine.

**Modifications:** One test failed: the 404 page contained `couldn&#39;t find` because Jinja escapes the apostrophe. Changed the assertion to match text without an apostrophe.

**Final result:** `tests/` (commits *Add unit tests…* and *Add tests for validation, storage…*).

---

## Entry 12 — Fixing a resource leak
**Prompt:**
> I'm getting "ResourceWarning: unclosed database" in Python. What's causing it and how do I fix it?

**AI response:** `with sqlite3.connect(...)` commits the transaction but does not close the connection. Replaced it with a `_connect()` context manager that commits/rolls back and always closes, and added a regression test.

**Modifications:** The new test was flaky because leftover objects from earlier tests triggered warnings during `gc.collect()`. Fixed by collecting garbage and clearing recorded warnings before the test starts.

**Final result:** Commits *Fix unclosed SQLite connections in repository* and *Fix flaky connection-leak test…*. All 74 tests pass.

---

## Entry 13 — Documentation and screenshots
**Prompt:**
> Write the README (overview, features, install steps, how to use it, screenshots, technologies, future ideas) and take screenshots of every page, including what it looks like on a phone.

**AI response:** README with install steps for Windows/macOS/Linux, usage guide, API example and structure; automated screenshots with Playwright.

**Modifications:** Added a screenshot of validation errors and a mobile view to show error handling and responsiveness.

**Final result:** `README.md`, `docs/screenshots/`.

---

## Reflection
Claude saved me the most time on the repetitive setup work: the Flask
structure, the CSS, and the basic test files. But it didn't get everything
right the first time. When I ran the offline engine on my real networking
notes, the output was rough. It turned the lecture title into a flashcard,
picked verbs like "provides" as key terms, and repeated the same topic in the
summary. It took two rounds of fixes to clean that up. There was also a
database bug where connections were never closed, and I only caught it when
Python warnings were turned on.

My main takeaway is that AI is a fast way to get a first draft, but you still
have to test it with real input and check what it gives you. Writing tests
after each bug made sure the same problems didn't come back.
