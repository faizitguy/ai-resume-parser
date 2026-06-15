# Resume Parser — Master Build Guide (POC / MVP)

> **This is the single source of truth for the project.**
> Read Section 0 first. Then build phase by phase. Every phase has a ready-to-paste
> prompt for Claude Code, plus simple manual steps for the things only you can do.
> When you finish all phases, you will have a working Resume Parser you can run on
> your Mac and test end to end.

---

## Table of Contents

0. [How to use this document](#0-how-to-use-this-document)
1. [Problem statement — what we are building & why](#1-problem-statement)
2. [The big picture (architecture in plain English)](#2-the-big-picture)
3. [Tech stack & key decisions](#3-tech-stack--key-decisions)
4. [One-time setup on your Mac (manual)](#4-one-time-setup-on-your-mac)
5. [Final project structure](#5-final-project-structure)
6. [Build phases](#6-build-phases)
   - [Phase 0 — Scaffold the project](#phase-0--scaffold-the-project)
   - [Phase 1 — Data models (the contract)](#phase-1--data-models-the-contract)
   - [Phase 2 — Read text from PDF/DOCX](#phase-2--read-text-from-pdfdocx)
   - [Phase 3 — LLM extraction (the brain)](#phase-3--llm-extraction-the-brain)
   - [Phase 4 — Storage with SQLite](#phase-4--storage-with-sqlite)
   - [Phase 5 — FastAPI backend (the two endpoints)](#phase-5--fastapi-backend)
   - [Phase 6 — Test the API](#phase-6--test-the-api)
   - [Phase 7 — Streamlit UI](#phase-7--streamlit-ui)
   - [Phase 8 — Full end-to-end test](#phase-8--full-end-to-end-test)
   - [Phase 9 — README & polish](#phase-9--readme--polish)
   - [Phase 10 — Deployment (later)](#phase-10--deployment-later)
7. [Environment variables](#7-environment-variables)
8. [Acceptance checklist (maps to how it's graded)](#8-acceptance-checklist)
9. [Troubleshooting](#9-troubleshooting)
10. [Glossary (plain-English definitions)](#10-glossary)

---

## 0. How to use this document

**Who does what:**
- **You** do the manual things a human must do: install software, paste an API key, click "Run", upload a test resume, and confirm each phase works.
- **Claude Code** writes the actual code. For each phase there is a grey **"➡️ Paste this to Claude Code"** box. Copy everything inside it and paste it into Claude Code, then let it work.

**The golden rule — go one phase at a time.**
Do **not** paste all phases at once. Finish a phase, run the "✅ How to verify" step, confirm it works, then move to the next phase. This keeps things simple and makes problems easy to find.

**First message to Claude Code (do this once, before Phase 0):**
Open Claude Code inside an empty folder and paste this:

> ➡️ **Paste this to Claude Code (one time, at the very start):**
>
> ```
> I'm building a "Resume Parser" POC. This file (BUILD_GUIDE.md) is the complete
> spec and source of truth — read it fully before doing anything and follow it
> exactly. We will build it PHASE BY PHASE. Do not skip ahead. Only do the phase
> I explicitly ask for in each message, then stop and tell me how to test it.
>
> Tech decisions are already made and must not be changed:
> - Backend: FastAPI + Uvicorn
> - LLM: OpenAI GPT (model gpt-4o-mini) using the openai Python SDK with
>   Structured Outputs (Pydantic schema) so the JSON is always valid
> - Text extraction: PyMuPDF for PDF, python-docx for DOCX
> - Storage: SQLite (local file), accessed via SQLModel/SQLAlchemy or sqlite3
> - UI: Streamlit
> - Validation: Pydantic v2 models
> - Logging: loguru
> - Config: python-dotenv, all secrets from a .env file (never hardcode keys)
>
> Code standards: PEP 8, type hints everywhere, docstrings on modules/functions,
> clear separation of concerns (routes vs services vs models), graceful error
> handling with meaningful HTTP status codes, and input validation.
>
> Confirm you've read and understood the guide, then wait for me to say
> "Start Phase 0".
> ```

After it confirms, send it the Phase 0 box. Repeat for each phase.

**A note on the model name:** This guide uses `gpt-4o-mini` because it is cheap, fast, and supports Structured Outputs. If OpenAI has retired it by the time you build, just tell Claude Code "use the current cheapest OpenAI mini model that supports structured outputs" and it will pick the right one. Everything else stays the same.

---

## 1. Problem statement

**What we're building:** A small full-stack application that takes a resume file (PDF or DOCX), uses an AI model to read it, pulls out the important information in a clean structured form, saves it, and shows it back nicely. It also exposes this as a proper web API so other software could use it too.

**The original assignment, in our words:**
Build a resume parsing system that extracts key information from uploaded resumes and displays the results through **both a REST API and a web interface**.

**What information we extract from each resume** (get as many as possible — the resume may not contain all of them):
- **Contact information** — name, email, phone, location
- **Professional summary / objective** — the intro paragraph
- **Work experience** — for each job: company, role, duration, responsibilities
- **Education** — for each entry: degree, institution, year
- **Skills** — technical skills and soft skills
- **Certifications** — if any are present

**Who uses it and how (the user journey):**
1. A user opens the web page (Streamlit).
2. They upload a resume (PDF or DOCX) and click **Extract**.
3. The page shows a loading spinner while the backend works.
4. Behind the scenes: the backend reads the text out of the file, sends it to OpenAI with a carefully written instruction ("prompt"), and OpenAI returns the information as clean structured data.
5. The backend saves the result in a database and gives it a unique **document ID**.
6. The page displays the result in neat cards (Contact, Summary, Experience, Education, Skills, Certifications).
7. Later, anyone can fetch the same result again by calling `GET /api/resume/{document_id}`.

**What "done" looks like (definition of a working POC):**
- I can run the backend and the UI locally on my Mac.
- I can upload a real resume and see accurate extracted data in the UI.
- The API docs page (`/docs`) works, and both endpoints behave correctly, including a 404 for an unknown ID.
- Errors (wrong file type, unreadable file, AI failure) produce clear messages, not crashes.
- There's a README so anyone can set it up.

**Out of scope for the POC** (so we stay focused): user accounts/login, editing extracted data, bulk uploads, fancy styling, and cloud deployment. Deployment is covered as a *later* step in Phase 10.

---

## 2. The big picture

Think of it as four parts that pass work down a line:

```
   YOU (browser)
        │  upload resume + click Extract
        ▼
 ┌───────────────┐      HTTP (POST /api/upload)      ┌────────────────────┐
 │  Streamlit UI │ ────────────────────────────────▶ │   FastAPI backend  │
 │  (the website)│ ◀──────────────────────────────── │   (the server)     │
 └───────────────┘      JSON result + document_id     └─────────┬──────────┘
                                                                │
                       ┌────────────────────────────────────────┼───────────────────────┐
                       ▼                                         ▼                       ▼
              ┌──────────────────┐                    ┌──────────────────┐      ┌──────────────┐
              │  Parser service  │                    │   LLM service    │      │   SQLite DB  │
              │ PDF/DOCX → text  │ ── raw text ─────▶ │ text → structured │ ───▶ │  saves result │
              │ (PyMuPDF/docx)   │                    │ data via OpenAI   │      │  by doc_id    │
              └──────────────────┘                    └────────┬─────────┘      └──────────────┘
                                                               │ calls
                                                               ▼
                                                       ┌──────────────┐
                                                       │  OpenAI API  │
                                                       └──────────────┘
```

**The flow in one sentence:** UI sends the file to the API → the API extracts the text → sends the text to OpenAI → gets clean structured data back → saves it in SQLite with an ID → returns it to the UI to display.

> A nicer animated version of this diagram is in the companion file **`hld.html`** — open it in your browser.

---

## 3. Tech stack & key decisions

| Layer | Choice | Why |
|---|---|---|
| Backend API | **FastAPI + Uvicorn** | Required by the assignment; gives free auto-docs and built-in validation. |
| AI extraction | **OpenAI GPT (`gpt-4o-mini`)** | Cheap, fast, and supports *Structured Outputs* so the AI's answer always matches our schema. |
| OpenAI feature | **Structured Outputs (Pydantic schema)** | Guarantees valid JSON that fits our models — no fragile text parsing. |
| PDF reading | **PyMuPDF (`fitz`)** | Fast, accurate text extraction. |
| DOCX reading | **python-docx** | Standard library for Word files. |
| Storage | **SQLite** | A single local file; data survives restarts; perfect for a POC; zero setup. |
| UI | **Streamlit** | Build a clean upload-and-display page in pure Python. |
| Validation | **Pydantic v2** | Defines the data shape; validates requests/responses. |
| Logging | **loguru** | Simple, readable structured logs. |
| Config | **python-dotenv** | Loads secrets (the API key) from a `.env` file. |

**Decisions locked for this build:** OpenAI as the LLM, SQLite for storage, macOS for development. The document assumes these throughout.

---

## 4. One-time setup on your Mac

Do these once, by hand, before Phase 0. Each step is simple — follow exactly.

### 4.1 Open the Terminal
Press `Cmd + Space`, type **Terminal**, press Enter. A text window opens. You'll paste commands here and press Enter to run them.

### 4.2 Check that Python 3 is installed
Paste this and press Enter:
```bash
python3 --version
```
- If you see something like `Python 3.11.x` (3.10 or newer), you're good.
- If you get an error or a version older than 3.10, install Python from <https://www.python.org/downloads/> (download the macOS installer, run it, then re-check).

### 4.3 Create the project folder
Paste these one line at a time:
```bash
cd ~/Desktop
mkdir resume-parser
cd resume-parser
```
You now have an empty folder `resume-parser` on your Desktop. This is where everything lives.

### 4.4 Get your OpenAI API key (the most important manual step)
The app needs a key so it can talk to OpenAI. Think of it like a password that also bills usage to your account.

1. Go to <https://platform.openai.com/> and sign in (or create an account).
2. Add a small amount of credit: top-right menu → **Billing** → add ~$5. (Parsing a resume costs a fraction of a cent with `gpt-4o-mini`, so $5 lasts a very long time.)
3. Go to **API keys**: <https://platform.openai.com/api-keys>
4. Click **Create new secret key**, give it a name like `resume-parser`, and click create.
5. **Copy the key now** (it starts with `sk-...`). You can only see it once. Paste it somewhere safe temporarily — you'll put it into the `.env` file in Phase 0.

> 🔒 **Never** paste your key into chat, into code files, or into a public place. It only ever goes into the `.env` file, which we keep private.

### 4.5 Put this guide into the folder
Save **this `BUILD_GUIDE.md` file** into the `resume-parser` folder so Claude Code can read it.

### 4.6 Open the folder in Claude Code
Open Claude Code and point it at `~/Desktop/resume-parser`. Then send the **one-time first message** from [Section 0](#0-how-to-use-this-document). Once it confirms, you're ready for Phase 0.

---

## 5. Final project structure

This is what the finished project looks like. Claude Code will create these files across the phases. (Shown so you can recognize it taking shape.)

```
resume-parser/
├── README.md                  # Setup & run instructions (Phase 9)
├── BUILD_GUIDE.md             # This document
├── requirements.txt           # Python dependencies
├── .env                        # YOUR secret key (never shared)  ← you create in Phase 0
├── .env.example                # Example env file (safe to share)
├── .gitignore                  # Keeps .env, venv, data out of git
├── run.sh                      # Helper to start API + UI (optional, Phase 9)
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI app + the two endpoints
│   ├── config.py               # Loads settings from .env
│   ├── models.py               # Pydantic models (the data shapes)
│   ├── database.py             # SQLite setup + save/get functions
│   ├── services/
│   │   ├── __init__.py
│   │   ├── parser.py           # PDF/DOCX → plain text
│   │   └── llm_service.py      # text → structured data via OpenAI
│   └── utils/
│       ├── __init__.py
│       └── logger.py           # loguru logging setup
├── ui/
│   └── streamlit_app.py        # The web interface
├── data/
│   ├── uploads/                # Uploaded files are stored here
│   └── resume_parser.db        # The SQLite database file (auto-created)
└── tests/
    └── test_smoke.py           # Basic sanity tests (optional but nice)
```

---

## 6. Build phases

Each phase below has the same shape:
- **🎯 Goal** — what this phase achieves.
- **📦 You'll end up with** — the files/result after the phase.
- **➡️ Paste this to Claude Code** — copy the whole box into Claude Code.
- **🙋 Your manual steps** — anything only you can do.
- **✅ How to verify** — how to confirm it works before moving on.
- **🛟 If it goes wrong** — quick fixes.

---

### Phase 0 — Scaffold the project

**🎯 Goal:** Create the folder structure, the dependency list, the virtual environment, and the config/logging plumbing — so every later phase has a home.

**📦 You'll end up with:** the full folder tree (empty/placeholder files), `requirements.txt`, `.env.example`, `.gitignore`, a working virtual environment, `app/config.py`, and `app/utils/logger.py`.

> ➡️ **Paste this to Claude Code:**
>
> ```
> Start Phase 0 — Project scaffold.
>
> Create the full folder structure exactly as described in BUILD_GUIDE.md Section 5,
> with empty __init__.py files and placeholder modules where needed.
>
> Create requirements.txt with pinned, compatible recent versions of:
> fastapi, uvicorn[standard], streamlit, pymupdf, python-docx, python-multipart,
> pydantic, pydantic-settings, python-dotenv, openai, loguru, requests, sqlmodel.
>
> Create .env.example containing:
>   OPENAI_API_KEY=your-key-here
>   OPENAI_MODEL=gpt-4o-mini
>   API_BASE_URL=http://localhost:8000
>   LOG_LEVEL=INFO
>
> Create .gitignore that ignores: .env, .venv/, __pycache__/, *.db, data/uploads/*,
> and other usual Python noise.
>
> Implement app/config.py using pydantic-settings to load all the above env vars into
> a typed Settings object, with sensible defaults except OPENAI_API_KEY (required).
>
> Implement app/utils/logger.py that configures loguru to log to console at LOG_LEVEL
> with timestamps, and exposes a ready-to-import logger.
>
> Then give me the EXACT macOS terminal commands to (a) create and activate a virtual
> environment named .venv and (b) install requirements.txt. Stop after this and wait.
> ```

**🙋 Your manual steps:**
1. Run the venv + install commands Claude Code gives you, in Terminal, inside the `resume-parser` folder. (It will look roughly like `python3 -m venv .venv` then `source .venv/bin/activate` then `pip install -r requirements.txt`.)
2. Create your real secret file: copy the example and paste your key.
   ```bash
   cp .env.example .env
   ```
   Then open `.env` (e.g. `open -e .env`) and replace `your-key-here` with the `sk-...` key from Step 4.4. Save and close.

**✅ How to verify:** With the venv active, run `pip list` and confirm fastapi, openai, streamlit, etc. appear. The folder tree matches Section 5. `.env` contains your real key.

**🛟 If it goes wrong:**
- "command not found: pip" → your venv isn't active. Run `source .venv/bin/activate` (you should see `(.venv)` in your prompt).
- Install errors → tell Claude Code the exact error; ask it to adjust versions in `requirements.txt`.

---

### Phase 1 — Data models (the contract)

**🎯 Goal:** Define the exact shape of the data we extract. Everything else (the AI, the database, the API, the UI) agrees on these shapes. This is the backbone.

**📦 You'll end up with:** `app/models.py` with Pydantic models.

> ➡️ **Paste this to Claude Code:**
>
> ```
> Start Phase 1 — Pydantic data models in app/models.py.
>
> Define these Pydantic v2 models with type hints and docstrings. Make individual
> fields Optional with sensible defaults (None or empty list) because a resume may
> not contain everything:
>
> - ContactInfo: name, email, phone, location (all Optional[str])
> - WorkExperience: company, role, duration, responsibilities (List[str])
> - Education: degree, institution, year
> - ResumeData: contact (ContactInfo), professional_summary (Optional[str]),
>     work_experience (List[WorkExperience]), education (List[Education]),
>     skills_technical (List[str]), skills_soft (List[str]),
>     certifications (List[str])
>   -> This is the structured result the LLM must return.
>
> - UploadResponse: document_id (str), filename (str), status (str),
>     data (ResumeData)
>   -> What POST /api/upload returns.
>
> - ResumeRecord: same as UploadResponse plus created_at (datetime)
>   -> What GET /api/resume/{id} returns.
>
> - ErrorResponse: detail (str)  -> standard error body.
>
> Keep models clean and reusable. No business logic here.
> ```

**🙋 Your manual steps:** None.

**✅ How to verify:** Ask Claude Code to run a quick check: `python -c "from app.models import ResumeData; print(ResumeData().model_dump())"`. It should print a dict with empty/None fields and no errors.

---

### Phase 2 — Read text from PDF/DOCX

**🎯 Goal:** Turn an uploaded file into plain text the AI can read. This phase has no AI yet — just reliable text extraction.

**📦 You'll end up with:** `app/services/parser.py`.

> ➡️ **Paste this to Claude Code:**
>
> ```
> Start Phase 2 — File text extraction in app/services/parser.py.
>
> Implement, with type hints, docstrings, and logging:
> - extract_text_from_pdf(file_bytes: bytes) -> str   using PyMuPDF (fitz)
> - extract_text_from_docx(file_bytes: bytes) -> str  using python-docx
> - extract_text(filename: str, file_bytes: bytes) -> str
>     -> picks the right extractor based on the file extension
>     (.pdf or .docx/.doc); raises a clear ValueError for unsupported types.
>
> Requirements:
> - Detect file type from the extension (case-insensitive).
> - If the extracted text is empty or whitespace only, raise a ValueError
>   "Could not read any text from the file" (e.g. scanned image PDF).
> - Do not write files to disk in this module; work from bytes.
> - Log how many characters were extracted.
>
> Also create tests/test_smoke.py with a tiny test that builds a simple
> in-memory .docx and confirms extract_text returns its text.
> ```

**🙋 Your manual steps:** Have a sample resume PDF and a sample DOCX ready for later testing. (Any real resume works.)

**✅ How to verify:** Ask Claude Code to run `pytest -q` (or `python -m pytest`). The DOCX smoke test should pass.

**🛟 If it goes wrong:** If a scanned PDF returns no text, that's expected — those are images, not text. Note it; OCR is out of scope for the POC.

---

### Phase 3 — LLM extraction (the brain)

**🎯 Goal:** Send the resume text to OpenAI and get back clean structured data that matches our `ResumeData` model. This is the heart of the project, so the prompt matters.

**📦 You'll end up with:** `app/services/llm_service.py`.

> ➡️ **Paste this to Claude Code:**
>
> ```
> Start Phase 3 — OpenAI extraction in app/services/llm_service.py.
>
> Implement extract_resume_data(resume_text: str) -> ResumeData that:
> - Creates an OpenAI client using the key from app/config.py settings.
> - Uses Structured Outputs so the model returns data matching the ResumeData
>   Pydantic model exactly. Prefer client.beta.chat.completions.parse(...)
>   (or client.chat.completions.parse / responses.parse if newer) with
>   response_format / text_format = ResumeData. Use the model from
>   settings.OPENAI_MODEL (gpt-4o-mini).
> - Sends a strong system prompt instructing the model to act as an expert
>   resume parser: extract contact info, professional summary, all work
>   experiences (company, role, duration, responsibilities as bullet strings),
>   all education entries, technical skills vs soft skills (separated),
>   and certifications. It must NOT invent data — if a field is missing in the
>   resume, leave it null/empty. Normalize phone/email as written.
> - Sends the resume text as the user message (truncate very long text to a safe
>   token limit, e.g. first ~15000 characters, and log if truncated).
> - Wraps the API call in try/except. On failure, raise a custom
>   LLMServiceError with a clear message (so the API layer can return a 502).
> - Logs start, model used, and success/failure (never log the API key).
>
> Add a __main__ block so I can test it directly with a sample text string.
> ```

**🙋 Your manual steps:** Make sure your `.env` has a valid key with billing enabled (Phase 0).

**✅ How to verify:** Ask Claude Code to run the module directly on a short fake resume string, e.g.:
```bash
python -m app.services.llm_service
```
You should see a populated `ResumeData` printed. If you see an auth error, your key/billing needs fixing (see Troubleshooting).

**🛟 If it goes wrong:**
- `AuthenticationError` → key wrong or not in `.env`.
- `RateLimitError` / `insufficient_quota` → add credit in OpenAI Billing.
- Model name error → tell Claude Code to switch to the current cheapest mini model with structured-output support.

---

### Phase 4 — Storage with SQLite

**🎯 Goal:** Save each extraction so it can be fetched later by its ID, and survive restarts.

**📦 You'll end up with:** `app/database.py`.

> ➡️ **Paste this to Claude Code:**
>
> ```
> Start Phase 4 — SQLite storage in app/database.py.
>
> Implement, with type hints, docstrings, and logging:
> - init_db(): creates the SQLite database at data/resume_parser.db and a
>   "resumes" table if it doesn't exist. Columns: document_id (TEXT PRIMARY KEY),
>   filename (TEXT), created_at (TEXT/ISO), data_json (TEXT). Store the ResumeData
>   as JSON in data_json.
> - save_resume(document_id: str, filename: str, data: ResumeData) -> None
> - get_resume(document_id: str) -> Optional[ResumeRecord]
>     -> returns None if not found (the API turns this into a 404).
>
> You may use sqlmodel or the standard library sqlite3 — pick the simpler, clean
> option and keep connections handled safely (context managers). Make sure the
> data/ folder is created if missing. Call init_db() on import or expose it to be
> called at app startup.
> ```

**🙋 Your manual steps:** None.

**✅ How to verify:** Ask Claude Code to run a small script that saves a dummy `ResumeData` and reads it back by ID, and also confirms a random unknown ID returns `None`.

---

### Phase 5 — FastAPI backend

**🎯 Goal:** Wire everything together behind the two required endpoints, with proper validation, errors, logging, and auto-docs.

**📦 You'll end up with:** `app/main.py` with `POST /api/upload` and `GET /api/resume/{document_id}`.

> ➡️ **Paste this to Claude Code:**
>
> ```
> Start Phase 5 — FastAPI app in app/main.py.
>
> Create the FastAPI app (title "Resume Parser API", version) with:
>
> - Startup event that calls init_db() and logs that the app is ready.
> - A GET /health endpoint returning {"status": "ok"}.
>
> - POST /api/upload:
>   * Accepts an UploadFile (multipart/form-data).
>   * Validates the extension is .pdf/.docx/.doc; else return 400 with a clear
>     message. Validate the file is non-empty and under a max size (e.g. 5 MB);
>     else 400/413.
>   * Saves the raw file to data/uploads/ using a safe unique name.
>   * Calls parser.extract_text -> llm_service.extract_resume_data.
>   * Generates a document_id with uuid4().
>   * Saves the result via database.save_resume.
>   * Returns an UploadResponse (200) with document_id, filename, status="success",
>     and the extracted data.
>   * Error mapping: unsupported/empty text -> 422 with detail; LLMServiceError
>     -> 502 with detail; anything unexpected -> 500. Never leak stack traces to
>     the client; log full details server-side.
>
> - GET /api/resume/{document_id}:
>   * Returns the stored ResumeRecord (200) or raises HTTPException 404
>     "Resume not found" if get_resume returns None.
>
> Use Pydantic response_model on both endpoints. Add CORS middleware allowing
> localhost so Streamlit can call it. Use the loguru logger throughout. Keep
> route handlers thin — business logic stays in services/database.
>
> Then give me the exact macOS command to run the API with uvicorn (reload on).
> ```

**🙋 Your manual steps:**
1. With the venv active, start the server using the command Claude Code gives you (it will be like `uvicorn app.main:app --reload`).
2. Leave this Terminal window running. Open a **second** Terminal tab (`Cmd + T`) for other commands.

**✅ How to verify:** Open <http://localhost:8000/docs> in your browser. You should see the auto-generated API docs with both endpoints. (Full testing is Phase 6.)

**🛟 If it goes wrong:**
- `ModuleNotFoundError: app` → run uvicorn from the project root folder with the venv active.
- Port already in use → stop the other server, or run on a different port (`--port 8001`) and update `API_BASE_URL` in `.env`.

---

### Phase 6 — Test the API

**🎯 Goal:** Prove the backend works on its own, before adding the UI.

**📦 You'll end up with:** confidence (and optionally a couple more tests).

> ➡️ **Paste this to Claude Code:**
>
> ```
> Start Phase 6 — API testing helpers.
>
> 1. Give me ready-to-run macOS curl commands to:
>    - upload a resume:  curl -F "file=@/path/to/resume.pdf" http://localhost:8000/api/upload
>    - fetch by id:      curl http://localhost:8000/api/resume/THE_ID_FROM_UPLOAD
>    - hit an unknown id to confirm a 404.
> 2. Add a couple of pytest tests in tests/ that use FastAPI's TestClient to check:
>    a 400 on a .txt upload, and a 404 on GET with a random id. (Mock or skip the
>    real OpenAI call so tests don't need the network.)
> ```

**🙋 Your manual steps (the important hands-on test):**
1. In your second Terminal tab, run the upload curl command, pointing `@` at a **real resume file** on your Mac (drag the file into Terminal to paste its path).
2. Copy the `document_id` from the JSON response.
3. Run the fetch command with that ID — you should get the same data back.
4. Run the unknown-ID command — you should get a 404 with a clear message.
5. Also try uploading a `.txt` file — you should get a clean 400, not a crash.

**✅ How to verify:** Upload returns structured data + an ID; fetch returns the same; bad inputs return clear 4xx errors. The pytest tests pass.

---

### Phase 7 — Streamlit UI

**🎯 Goal:** A simple, clean web page to upload a resume, click Extract, and see the results in cards.

**📦 You'll end up with:** `ui/streamlit_app.py`.

> ➡️ **Paste this to Claude Code:**
>
> ```
> Start Phase 7 — Streamlit UI in ui/streamlit_app.py.
>
> Build a clean single-page app that:
> - Has a title and a short description.
> - File uploader accepting only pdf/docx.
> - An "Extract" button that is disabled until a file is chosen.
> - On click: show a spinner ("Extracting… this takes a few seconds"), POST the
>   file to {API_BASE_URL}/api/upload using requests, and handle the response.
> - On success: display results in clearly separated sections/cards using
>   st.subheader/st.columns/st.expander:
>     * Contact (name, email, phone, location)
>     * Professional Summary
>     * Work Experience (one card per job: role @ company, duration, bullet
>       responsibilities)
>     * Education (degree, institution, year)
>     * Skills (technical and soft, shown as tags/badges or comma lists)
>     * Certifications
>   Also show the document_id and a note that it can be re-fetched via the API.
> - On error: show st.error with the message from the API (status code + detail);
>   never crash.
> - Read API_BASE_URL from the environment (.env), defaulting to
>   http://localhost:8000.
> - Keep it tidy and readable. Add a small footer.
>
> Then give me the exact macOS command to run the Streamlit app.
> ```

**🙋 Your manual steps:**
1. Keep the API running (Phase 5 Terminal).
2. In a new Terminal tab (venv active), run the Streamlit command Claude Code gives you (like `streamlit run ui/streamlit_app.py`). Your browser opens automatically.

**✅ How to verify:** The page loads, you can upload, click Extract, and see results. (Full test next phase.)

---

### Phase 8 — Full end-to-end test

**🎯 Goal:** Confirm the whole thing works together like a real product.

**🙋 Your manual steps (do this yourself, slowly):**
1. Make sure both are running: the API (`uvicorn …`) and the UI (`streamlit run …`).
2. In the browser, upload a **real PDF resume**, click Extract, wait for the spinner.
3. Check every card: is the name right? email? jobs in order? skills split sensibly? Compare against the actual resume.
4. Repeat with a **DOCX resume**.
5. Try a deliberately wrong file (e.g. a photo or `.txt`) → you should see a friendly error, not a crash.
6. Copy the `document_id` shown and fetch it via `http://localhost:8000/docs` (the GET endpoint) → same data returns.

> ➡️ **Paste this to Claude Code if anything is off:**
>
> ```
> During end-to-end testing I saw this issue: <describe exactly what you saw,
> paste any error from the terminal or browser>. Diagnose and fix it, then tell
> me how to re-test just that part.
> ```

**✅ How to verify:** A real resume in → accurate cards out; results are retrievable by ID; bad inputs fail gracefully. **If all true, you have a working POC. 🎉**

---

### Phase 9 — README & polish

**🎯 Goal:** Make the project easy for anyone (including future-you) to set up and run. This is explicitly graded.

> ➡️ **Paste this to Claude Code:**
>
> ```
> Start Phase 9 — Documentation & polish.
>
> 1. Write README.md including: project description, architecture summary (you may
>    reference hld.html), features, the full tech stack, prerequisites, step-by-step
>    macOS setup (venv + install), how to set the .env (point to .env.example, never
>    commit real keys), how to run the API, how to run the UI, the API reference for
>    both endpoints with example requests/responses, how to run tests, a
>    troubleshooting section, and a "known limitations / future work" section
>    (mention OCR for scanned PDFs and deployment as future work).
> 2. Add docstrings anywhere missing, ensure type hints are complete, and remove
>    dead code/prints. Confirm there are no hardcoded secrets anywhere.
> 3. Optionally add a run.sh helper that starts the API and prints the UI command.
> 4. Run pytest one last time and confirm everything passes.
> ```

**✅ How to verify:** Pretend you're new: follow your own README from scratch in a fresh Terminal. If it runs without you needing outside knowledge, the docs are good.

---

### Phase 10 — Deployment (later)

> Do this **only after** the local POC works perfectly. Keep it for later — it is not needed for the POC.

When you're ready, ask Claude Code:

> ➡️ **Paste this to Claude Code (later):**
>
> ```
> The local POC works. Propose a simple deployment strategy for this app:
> - Containerize with a Dockerfile (and docker-compose for API + UI).
> - Recommend one easy host (e.g. Render, Railway, or Fly.io) with exact steps.
> - Explain how to set the OPENAI_API_KEY as a secret in that host (not in code).
> - Note that SQLite needs a persistent volume, or suggest swapping to a managed
>   Postgres if we outgrow it.
> Give me a phased deployment checklist like the build phases in BUILD_GUIDE.md.
> ```

A typical path: Dockerize → push to GitHub → deploy on Render/Railway → set the API key as an environment secret → point the Streamlit app at the deployed API URL. We'll detail this when we get there.

---

## 7. Environment variables

Everything secret or environment-specific lives in `.env` (private, never committed). `.env.example` (committed) documents what's needed.

```ini
# .env.example  — copy to .env and fill in real values
OPENAI_API_KEY=your-key-here        # from platform.openai.com/api-keys (required)
OPENAI_MODEL=gpt-4o-mini            # the OpenAI model to use
API_BASE_URL=http://localhost:8000  # where the UI finds the API
LOG_LEVEL=INFO                      # DEBUG for more detail
```

Rules: the real `.env` is in `.gitignore`; the key only ever appears in `.env`; code reads it through `app/config.py`.

---

## 8. Acceptance checklist

Tick these off — they map directly to how the assignment is graded.

**Functionality**
- [ ] Upload a PDF resume → accurate structured data returned.
- [ ] Upload a DOCX resume → accurate structured data returned.
- [ ] Results show in the Streamlit UI in clear cards.

**LLM integration**
- [ ] OpenAI is used for extraction (not regex/keyword hacks).
- [ ] Structured Outputs guarantee valid, schema-matching JSON.
- [ ] The prompt clearly instructs all fields and forbids inventing data.

**API design**
- [ ] `POST /api/upload` returns data + a unique `document_id`.
- [ ] `GET /api/resume/{document_id}` returns stored data, 404 if missing.
- [ ] Pydantic request/response validation in place.
- [ ] `/docs` auto-generated API documentation works.

**Error handling**
- [ ] Wrong file type → clear 400.
- [ ] Unreadable/empty file → clear 422.
- [ ] OpenAI failure → 502 with a friendly message; server logs the detail.
- [ ] No crashes or leaked stack traces to the client.

**Code quality**
- [ ] PEP 8, type hints, docstrings.
- [ ] Separation of concerns: routes / services / models / database.
- [ ] Structured logging via loguru.
- [ ] No hardcoded secrets; key loaded from `.env`.

**Documentation**
- [ ] README with setup + run instructions, API reference, troubleshooting.

---

## 9. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `(.venv)` not showing in Terminal | venv not active | `source .venv/bin/activate` in the project folder |
| `ModuleNotFoundError: app` | running from wrong folder | `cd ~/Desktop/resume-parser` first, run with venv active |
| `AuthenticationError` from OpenAI | key missing/typo | check `.env` has the real `sk-...` key, no quotes/spaces |
| `insufficient_quota` / `RateLimitError` | no credit | add billing credit at platform.openai.com → Billing |
| Model not found | model retired | tell Claude Code to use the current cheapest mini model with structured outputs |
| UI can't reach API | API not running / wrong URL | start uvicorn; confirm `API_BASE_URL` in `.env` matches the port |
| "Could not read any text" | scanned image PDF | use a text-based PDF; OCR is out of scope |
| Port 8000 in use | another server running | `uvicorn ... --port 8001` and update `API_BASE_URL` |
| Streamlit shows old code | cache | press "Rerun" / restart `streamlit run` |

When stuck, copy the **exact** error text into Claude Code and ask it to diagnose and fix, telling it which phase you're in.

---

## 10. Glossary

- **API** — a way for programs to talk to each other over the web. Our backend is an API.
- **Endpoint** — a single URL the API responds to (e.g. `/api/upload`).
- **FastAPI / Uvicorn** — the framework that runs our API / the server that powers it.
- **Streamlit** — turns Python into a simple website; our UI.
- **LLM** — Large Language Model; the AI (OpenAI GPT) that reads the resume.
- **Prompt** — the instructions we give the AI.
- **Structured Outputs** — an OpenAI feature that forces the AI's answer into our exact data shape (valid JSON every time).
- **Pydantic model** — a Python definition of what data should look like; also validates it.
- **SQLite** — a tiny database that's just one file on disk.
- **Virtual environment (venv)** — an isolated Python setup for this project so installs don't clash with your system.
- **`.env`** — a private file holding secrets like the API key.
- **document_id** — the unique ID we assign each parsed resume so it can be fetched later.
- **HTTP status code** — a number signaling result: 200 ok, 400/422 bad input, 404 not found, 500/502 server/AI error.

---

*End of guide. Build phase by phase, verify after each, and you'll finish with a working Resume Parser POC you can run and test locally.*
