# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project status

This repo is **pre-build**. The only files that exist are [BUILD_GUIDE.md](BUILD_GUIDE.md) (the complete spec and single source of truth) and [hld.html](hld.html) (an animated architecture diagram). No application code, `requirements.txt`, or virtual environment exists yet. The application is built **phase by phase** following the guide.

## Source of truth

[BUILD_GUIDE.md](BUILD_GUIDE.md) is authoritative. Before writing any code, read it — especially Section 3 (locked tech decisions), Section 5 (final project structure), and the phase being worked on. Each phase in Section 6 contains a precise, ready-to-execute spec ("Paste this to Claude Code" box) plus a "How to verify" step.

**Build one phase at a time.** Do not scaffold ahead of the current phase. After completing a phase, stop and report the verification command so the user can confirm before moving on.

## Locked tech decisions (do not change)

These are fixed by the guide and must not be substituted:

- **Backend:** FastAPI + Uvicorn
- **LLM:** OpenAI GPT via the `openai` Python SDK, using **Structured Outputs** with a Pydantic schema (so JSON always validates). Model from `OPENAI_MODEL` env var (default `gpt-4o-mini`). If the model is retired, switch to the current cheapest OpenAI mini model that supports structured outputs — nothing else changes.
- **Text extraction:** PyMuPDF (`fitz`) for PDF, `python-docx` for DOCX
- **Storage:** SQLite (single local file at `data/resume_parser.db`), `ResumeData` stored as JSON in a `data_json` column keyed by `document_id`
- **UI:** Streamlit
- **Validation:** Pydantic v2 · **Logging:** loguru · **Config:** pydantic-settings / python-dotenv

All secrets load from `.env` through `app/config.py` — never hardcode the API key. `.env` is gitignored; `.env.example` documents required vars (`OPENAI_API_KEY`, `OPENAI_MODEL`, `API_BASE_URL`, `LOG_LEVEL`).

## Architecture

Data flows one direction through four parts (see [hld.html](hld.html) for the visual):

```
Streamlit UI  →  FastAPI backend  →  Parser service (file→text)  →  LLM service (text→ResumeData via OpenAI)  →  SQLite
```

The two required endpoints:
- `POST /api/upload` — accepts a PDF/DOCX upload, extracts text, calls the LLM, saves the result with a `uuid4` `document_id`, returns the structured data.
- `GET /api/resume/{document_id}` — returns the stored record, or 404 if not found.

**Separation of concerns is enforced:** route handlers in `app/main.py` stay thin; business logic lives in `app/services/` (`parser.py`, `llm_service.py`) and `app/database.py`; data shapes in `app/models.py`. The `ResumeData` Pydantic model is the contract every layer agrees on.

**Error mapping** (client never sees stack traces; full detail logged server-side): unsupported file type → 400; unreadable/empty text → 422; OpenAI failure (`LLMServiceError`) → 502; unexpected → 500.

## Frontend

The primary UI is a **React + Vite** app in `frontend/` ("Parchment"), with a hand-built design system in `frontend/src/styles/index.css` (no UI kit). Components live in `frontend/src/components/`; the API client is `frontend/src/api/client.js`. In dev, Vite (`:5173`) proxies `/api` → the backend; for production, `npm run build` emits `frontend/dist`, which `app/main.py` auto-serves at `/` via a `StaticFiles` mount (only when `dist/` exists, so the API runs fine without a build). Keep the API contract intact when restyling. A simpler Streamlit UI (`ui/streamlit_app.py`) is kept as an alternate.

**Port note:** the project runs on **8010** (port 8000 is taken on this machine); `.env` `API_BASE_URL` and the Vite proxy both point there.

## Commands

These only work once the relevant phase has created the files. Run everything from the project root with the venv active (`source .venv/bin/activate`).

```bash
# Setup (Phase 0)
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Run the API (Phase 5+)
uvicorn app.main:app --reload --port 8010     # docs at http://localhost:8010/docs

# Run the React frontend (dev) — API must be running
cd frontend && npm install && npm run dev     # http://localhost:5173
cd frontend && npm run build                  # emit dist/ for the API to serve at /

# Run the alternate Streamlit UI — API must be running
API_BASE_URL=http://localhost:8010 streamlit run ui/streamlit_app.py

# Tests
pytest -q
python -m app.services.llm_service     # Phase 3: test extraction directly on sample text

# Docker — single image builds the SPA + serves it with the API (needs .env)
docker compose up --build              # http://localhost:8010 (container 8000)
```

The multi-stage `Dockerfile` builds `frontend/dist` in a node stage, then copies it into a `python:3.12-slim` runtime that serves both the SPA and API. The SQLite db + uploads live in `/app/data` (mount a volume to persist).


Instructions:


You may autonomously:

- Read and modify source code
- Create files and folders
- Install dependencies
- Run builds and tests
- Fix linting and type errors
- Refactor code

You must NOT:

- Deploy to production
- Migrations, edge function deployments to both test and prod
- Push to git
- Create commits
- Create pull requests
- Modify production databases
- Delete user data
- Change infrastructure

For any action above, stop and ask for approval.

Other than the above you don't need any approval you are free to continue without firing the approval

Assume a development environment unless explicitly told otherwise.