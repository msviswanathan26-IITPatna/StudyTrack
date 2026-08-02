# StudyTrack

A unified full-stack study management platform built for Myntra's internal Trainee Enablement team. One running application provides:

1. **Core app (Part 1):** a FastAPI + SQLAlchemy (SQLite) backend modeling Students and Courses, with a plain HTML/CSS/JS dashboard that performs all roster CRUD against this project's own backend.
2. **Integrated algorithms engine (Part 2):** hand-written Insertion Sort and Binary Search wired into live API endpoints operating on the real roster.
3. **Integrated AI assistant (Part 3):** a deterministic offline note summarizer and an embedding-based semantic note search, callable from an AI Helper panel on the same dashboard.

---

## Repository layout

```
studytrack/
├── backend/
│   ├── main.py           # FastAPI app, routes, CORS, static-file mount, startup seeding
│   ├── database.py       # SQLAlchemy engine + sessionmaker + declarative_base
│   ├── models.py         # Student, Course ORM models
│   ├── schemas.py        # Pydantic request/response models
│   ├── crud.py           # functions performing the actual DB operations
│   ├── algorithms.py     # hand-rolled sort/search/report functions (Part 2)
│   ├── ai_service.py     # summarizer + embedding + similarity functions (Part 3)
│   ├── seed_data.py      # exact seed roster + seed_if_empty()
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
├── .env.example
├── .gitignore
└── README.md
```

---

## Run mode: SINGLE-PROCESS (chosen and documented here)

The `frontend/` directory is mounted as static files inside the FastAPI app, **after** all API routes:

```python
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="static")
```

Opening `http://localhost:8000/` serves the dashboard, and every `fetch` in `app.js` uses a **relative path** (`fetch("/students/")`) that hits the same server. No request in `app.js` targets any external or placeholder API.

CORS is still configured as standard practice: `CORSMiddleware` explicitly allows `http://localhost:5500` (a documented convenience for local frontend development against the API). The wildcard `"*"` is **never** used for `allow_origins`.

## Setup and run

```bash
# 1. Clone and enter the repository
git clone <this-repo-url>
cd studytrack

# 2. Create and activate a virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 3. Install dependencies
pip install -r backend/requirements.txt

# 4. Run the app from the repository ROOT
uvicorn backend.main:app --reload --port 8000
```

Then open **http://localhost:8000/** for the dashboard and **http://localhost:8000/docs** for Swagger UI.

**Seeding:** there is no separate seed command. On startup, a FastAPI `@app.on_event("startup")` handler calls `seed_if_empty(db)` from `backend/seed_data.py`, which inserts the exact 8-student roster **only if the Student table is empty**. Delete `backend/studytrack.db` and restart to reset to the seed state.

---

## API reference

### Students (Part 1)

| Method | Path | Request body | Response |
|---|---|---|---|
| POST | `/students/` | `{"name": str, "email": str, "age": int>0}` | `201` created student `{id, name, email, age}`; `409` duplicate email; `422` email without `@` or age <= 0 |
| GET | `/students/` | — (optional `?min_age=<int>` filters to `age >= min_age`) | `200` list of students |
| GET | `/students/{id}` | — | `200` student; `404` if not found |
| PATCH | `/students/{id}` | any subset of `{name, email, age}` | `200` updated student; `404` if not found |
| DELETE | `/students/{id}` | — | `204` on success; `404` if not found |
| GET | `/students/{id}/course-count` | — | `200` `{"student_id": int, "course_count": int}`; `404` if student not found |

The course count is computed with a **SQLAlchemy aggregate**: `db.query(func.count(models.Course.id)).filter(Course.student_id == student_id).scalar()` in `crud.count_courses_for_student` — never a Python-side `len()` over a fetched list.

### Courses (Part 1) — each Course row is one enrollment

| Method | Path | Request body | Response |
|---|---|---|---|
| POST | `/courses/` | `{"course_name": str, "credits": 1..6, "student_id": int}` | `201` created course; `404` if the student does not exist; `422` if credits outside 1–6 |
| GET | `/courses/` | — | `200` list of courses |
| GET | `/courses/{id}` | — | `200` course; `404` if not found |
| PATCH | `/courses/{id}` | any subset of the create body | `200` updated course; `404` if not found |
| DELETE | `/courses/{id}` | — | `204` on success; `404` if not found |

`credits` is enforced twice: a Pydantic `Field(ge=1, le=6)` and a database `CHECK (credits >= 1 AND credits <= 6)` constraint.

### Algorithms engine (Part 2)

| Method | Path | Query params | Response |
|---|---|---|---|
| GET | `/students/sorted` | `by=age` (default) or `by=name` | `200` roster sorted ascending by hand-written Insertion Sort |
| GET | `/students/search` | `name=<exact name>` | `200` matched student via hand-written Binary Search; `404` when the internal result is `-1` |
| GET | `/students/report` | `min_age=<int>` (default `21`) | `200` `{"report": "<multiline>", "count_meeting_min_age": <int>}` |

### AI assistant (Part 3)

| Method | Path | Body / query | Response |
|---|---|---|---|
| POST | `/assistant/summarize` | `{"text": "<raw notes>"}` | `200` `{"topic": str, "key_points": [str], "difficulty": "easy"\|"medium"\|"hard"}` — always exactly these three keys |
| GET | `/assistant/search` | `?query=<text>` | `200` **flat array** `[{id, text, score}, ...]`, sorted by `score` descending, exactly the assignment spec's fixed 5-note mock mode |

This endpoint is intentionally frozen to the assignment spec: `mock_embed` over the fixed 12-word vocabulary, the fixed 5-note `notes` list from `ai_service.py`, plain array response. It is never affected by anything saved through the Notes feature below — this is deliberate, so grading against the original spec stays reproducible no matter what else the app is used for.

### Notes (post-assignment upgrade — persistent, searchable "anything")

A separate, real Notes feature sits alongside the graded assistant endpoints above, for actual day-to-day use:

| Method | Path | Request body | Response |
|---|---|---|---|
| POST | `/notes/` | `{"text": str}` | `201` created note `{id, text}`; `422` if text is empty/whitespace-only |
| GET | `/notes/` | — | `200` list of every saved note, oldest first |
| DELETE | `/notes/{id}` | — | `204` on success; `404` if not found |
| GET | `/notes/search` | `?query=<text>` | `200` `{"mode": "semantic"\|"keyword", "results": [{id, text, score}, ...]}`, sorted by `score` descending |

`GET /notes/search?query=<text>` runs over **every note currently in the database** — not a fixed list. Its default engine is a hand-rolled TF-IDF (term-frequency / inverse-document-frequency) vector space, built from whatever notes exist at request time (`_build_vocabulary`, `_term_frequencies`, `_inverse_document_frequencies`, `_tfidf_vector`, `search_notes_dynamic` in `ai_service.py`), re-using the same hand-written `cosine_similarity()` from the assignment. Because the vocabulary is rebuilt from live notes on every call, a student can save a note on any topic — not just algorithms/SQL/FastAPI — and search will find it immediately. Still zero network calls, still free, still fully deterministic for a given note set.

On first startup the database seeds the same 5 original demo notes (via `seed_notes_if_empty` in `seed_data.py`) so nothing is lost — they now just live in the database too, and students can add more from the **My Notes** block in the AI Helper panel. The frontend exposes both search boxes side by side: **Search Notes** calls the frozen `/assistant/search` (assignment demo), **Search My Notes** calls `/notes/search` (the real feature).

### Semantic search (Google Gemini embeddings, optional)

TF-IDF only matches literal shared words — it can't tell that "car" and "automobile" mean the same thing. Setting the `GEMINI_API_KEY` environment variable upgrades `GET /notes/search` to real semantic search using Google's `gemini-embedding-001` model, which understands meaning rather than counting words. No code change needed — it's a pure environment-variable toggle, and it never touches `/assistant/search`:

- **`GEMINI_API_KEY` unset (default):** `/notes/search` runs on the hand-rolled TF-IDF engine described above. Fully offline, free, zero external calls. Response: `{"mode": "keyword", "results": [...]}`.
- **`GEMINI_API_KEY` set:** the query and every note are embedded via Gemini's `embedContent` endpoint (`taskType: RETRIEVAL_QUERY` for the query, `RETRIEVAL_DOCUMENT` for notes — Gemini optimizes each differently, which measurably improves relevance), then ranked with the same hand-written `cosine_similarity()`. Response: `{"mode": "semantic", "results": [...]}`.

**Resilience — search never breaks:** if the Gemini call fails for any reason (missing/invalid key, network error, rate limit, malformed response), `ai_service.gemini_embed()` catches it and returns `None`; the search endpoint then falls back to TF-IDF for that entire request rather than partially failing or crashing. This is deliberately an all-or-nothing fallback per request (never a mix of semantic and keyword scores in one response), which is easier to reason about and debug.

**Caching:** each note's embedding is computed once and cached in `Note.embedding` (a JSON-encoded vector) — on note creation if a key is configured, or lazily on first search otherwise (`_search_notes_semantic` in `main.py` backfills and persists it). Only the query is re-embedded on every search. A lightweight migration (`run_lightweight_migrations()` in `database.py`, an `ALTER TABLE notes ADD COLUMN embedding TEXT` guarded by a `PRAGMA table_info` check) adds this column automatically on startup for databases created before this feature existed — no manual migration step, no data loss.

**Getting a free API key:** visit https://aistudio.google.com/apikey, sign in with a Google account, and generate a key — the Free usage tier requires no billing setup and comfortably covers a course project's search volume. Set it as an environment variable, never commit it:

```bash
# local development
export GEMINI_API_KEY="your-key-here"
uvicorn backend.main:app --reload --port 8000

# VPS (systemd) - add one line to the service file, see Deployment below
```

---

## Demo walkthrough (Part 1 acceptance, end-to-end)

1. **Open the dashboard** at `http://localhost:8000/`. The seeded 8-student roster loads via `GET /students/` (backend log: `GET /students/ HTTP/1.1" 200`), rendered as bordered cards inside a bordered roster container. Resize below 600px: the grid switches to a single column.
2. **Edit an age:** in Rohan Mehta's card, change the age input to `20` and click **Save Age**. Network tab shows `PATCH /students/2` with body `{"age": 20}`; backend log: `PATCH /students/2 HTTP/1.1" 200`; the card's `Age:` text updates in place. The listener is attached ONCE to `#roster-list` (event delegation via `event.target`), not per button.
3. **Add a student:** submit the form with `Tanvi Desai / tanvi.desai@example.com / 22`. Network tab shows `POST /students/` (backend log: `POST /students/ HTTP/1.1" 201`); the response echoes the record with its new `id` (`9`) and a card appears without a page reload, built with `document.createElement` + `appendChild`.
4. **Delete a student:** click **Delete** on that card. `DELETE /students/9` returns `204` (backend log: `DELETE /students/9 HTTP/1.1" 204`) and the card is removed from the DOM.
5. **Course Management UI (dashboard, not just the API):** the **Courses** section (linked from the header nav) has an **Enroll in a Course** form — pick a student from the dropdown, type a course name, set credits (1-6), submit. `POST /courses/` returns `201`; the newly enrolled course appears immediately under that student's own roster card, in a **Courses:** list, with no page reload. Click **Remove** on any course row to `DELETE /courses/{id}` (`204`) and it disappears from that card's list instantly. Deleting a student (step 4) cascades: all of that student's enrolled courses are removed from the database too (`relationship(..., cascade="all, delete-orphan")` on `Student.courses`), and their entries vanish from the UI along with the card.
6. **Failure handling:** stop uvicorn and click any button — the red `#error-banner` div appears with "Could not reach the StudyTrack backend. Is the server running?" (no `alert()`, not console-only).
7. **Validation demos:**
   - `POST /students/` with `{"name": "X", "email": "aditi.rao@example.com", "age": 30}` → `409` `{"detail": "A student with this email already exists"}` (handled IntegrityError path, not a crash).
   - `POST /students/` with `{"name": "X", "email": "no-at-sign", "age": 30}` → `422` from the custom `@field_validator` before the database is touched.
   - `GET /students/?min_age=20` → only the six seeded students aged >= 20.
   - `GET /students/999` → `404 {"detail": "Student not found"}`.
   - Enrolling with credits outside 1-6 (e.g. `{"credits": 9}`) → `422`, surfaced in the Courses form as "Invalid course: credits must be between 1 and 6."
8. **Course-count demo:** enroll one student twice — `POST /courses/` with `{"course_name": "Python Basics", "credits": 4, "student_id": 1}` then `{"course_name": "SQL Fundamentals", "credits": 3, "student_id": 1}` — and `GET /students/1/course-count` returns `{"student_id": 1, "course_count": 2}` via the SQL aggregate.

## Algorithms demo (Part 2 acceptance)

```
GET /students/sorted?by=age
→ Farhan Sheikh (18), Rohan Mehta (19), Meera Joshi (20), Priya Iyer (21),
  Aditi Rao (22), Devansh Gupta (23), Sameer Khan (24), Kavya Nair (25)

GET /students/search?name=Priya Iyer
→ 200 {"id": 5, "name": "Priya Iyer", "email": "priya.iyer@example.com", "age": 21}

GET /students/search?name=Nobody Here
→ 404 {"detail": "No student named 'Nobody Here'"}

GET /students/report?min_age=21
→ {"report": "[Age 22] Aditi Rao <aditi.rao@example.com>\n... (8 lines)",
   "count_meeting_min_age": 5}
```

Both endpoints run inside the same app as Part 1 — no standalone script.

### Complexity write-up (Part 2, Task 4)

Insertion Sort's worst case is O(n²) because when the roster arrives in reverse order of the sort field, every new key must be compared against, and shifted past, every element already placed — the inner while-loop does 1 + 2 + ... + (n-1) shifts, which grows quadratically. Its best case is O(n) because when the roster is already sorted by that field, the inner while-loop's condition fails immediately for every key, so the algorithm does just one comparison per element in a single outer pass. On this kind of data — small student dicts compared by one field — those comparisons are cheap, but the number of them still follows those bounds. Binary Search requires the list to be sorted by the field being searched because its entire strategy is to discard half of the remaining range after one midpoint comparison: if the middle name is alphabetically before the target, the target can only be in the right half, and vice versa. That inference is only valid when the ordering guarantee holds across the whole list. On an unsorted list the discarded half might contain the target, so the algorithm would return wrong answers — which is exactly why the endpoint builds a name-sorted copy with `sorted()` before calling the hand-written search.

## AI assistant demo (Part 3 acceptance)

**Grading mode: `mock` (the default — no `AI_MODE` set).** Both features are fully offline and deterministic; the endpoints respond correctly with networking disabled. No optional `real` mode is implemented, so no provider is called anywhere and no API key exists in this repository (`.env.example` shows only variable names).

Documented mock rules:

- **topic** → the most frequent non-trivial word (length >= 4, not a stopword; ties broken by earliest appearance). Empty/whitespace-only input falls back to the literal `"untitled"`.
- **key_points** → split on `.` `!` `?`, keep up to 3 non-empty sentences, whitespace-stripped. Empty input → `[]`.
- **difficulty** → word count `< 40` → `"easy"`, `40–100` → `"medium"`, `> 100` → `"hard"`. Word count 0 falls under `< 40`, so empty input → `"easy"`.
- **mock_embed** → 12-dimensional word-count vector over the fixed vocabulary `["sort", "search", "binary", "insertion", "sql", "join", "fastapi", "pydantic", "prompt", "llm", "database", "validate"]`; tokens come from lower-casing and splitting on any non-alphanumeric run, exact whole-token matches only.
- **cosine_similarity** → dot product over the product of L2 norms, `math.sqrt` only; returns `0.0` directly when either magnitude is 0 (never divides by zero).

Sample checks:

```
POST /assistant/summarize {"text": "Binary search notes. It halves the range! Sorted input is required."}
→ {"topic": "binary", "key_points": ["Binary search notes", "It halves the range", "Sorted input is required"], "difficulty": "easy"}
POST /assistant/summarize {"text": ""}   → {"topic": "untitled", "key_points": [], "difficulty": "easy"}

GET /assistant/search?query=binary search algorithm
→ note id 1 ("Binary search requires a sorted array...") ranked first
GET /assistant/search?query=          → all five notes, score 0.0, original id order
GET /assistant/search?query=xyz zzz   → all five notes, score 0.0, original id order
```

The **AI Helper** panel on the same dashboard exposes both features: a textarea + **Summarize** button rendering topic/key points/difficulty, and a search box + **Search Notes** button rendering the ranked notes with scores.

### The exact prompt I would send a real LLM (if `AI_MODE=real` were used)

```
You are a study-notes summarizer for a trainee enablement platform.

TASK: Summarize the raw study notes provided below.

CONTEXT: The notes are pasted by a trainee and may be unstructured,
with inconsistent punctuation and no headings.

CONSTRAINTS:
- Respond with ONLY a single valid JSON object. No prose, no markdown fences.
- The object must contain EXACTLY these three keys and no others:
  "topic": a single short string naming the main subject of the notes.
  "key_points": an array of at most 3 strings, each one concise takeaway
  sentence drawn from the notes.
  "difficulty": exactly one of "easy", "medium", or "hard", judged by how
  advanced the material is.
- If the input is empty or whitespace-only, return:
  {"topic": "untitled", "key_points": [], "difficulty": "easy"}

OUTPUT FORMAT: {"topic": "...", "key_points": ["...", "..."], "difficulty": "..."}

NOTES:
<raw_text pasted here>
```

---

## Deployment (VPS, systemd + nginx)

The app also runs unattended on a VPS behind nginx via a systemd service. To enable semantic search there, add the API key to the service's environment rather than a `.env` file (simpler with systemd, and it's never written to disk in the repo either way):

```ini
# /etc/systemd/system/studytrack.service
[Unit]
Description=StudyTrack FastAPI app
After=network.target

[Service]
WorkingDirectory=/opt/studytrack
Environment="GEMINI_API_KEY=your-key-here"
ExecStart=/opt/studytrack/venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

After editing the unit file:

```bash
systemctl daemon-reload
systemctl restart studytrack
```

To ship a code update from this repo to the VPS:

```bash
cd /opt/studytrack
git pull origin main
systemctl restart studytrack
```

The `embedding` column migration and the 5-note seed both run automatically on startup — no manual database step needed either way.

---

## Git workflow

Development followed a feature-branch workflow: feature branches (`feature/algorithms-engine`, `feature/ai-assistant`) were each created from `main`, committed to multiple times, and merged back with merge commits. Verify with:

```bash
git log --graph --all --oneline
```

## Notes on secrets

No `.env`, API key, or virtual environment is committed. `.gitignore` excludes `.env`, `venv/`, `__pycache__/`, and the generated `backend/studytrack.db`. `.env.example` documents variable names only.
