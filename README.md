# Resume Parser

A full-stack POC that extracts structured information from resumes (PDF/DOCX)
using AI, exposes it through a REST API, and displays it in a web UI.

Upload a resume → the backend reads the text, sends it to OpenAI with a strict
schema, stores the structured result in SQLite under a unique `document_id`, and
returns it for display. The same result can be re-fetched later via the API.

## Quick start

The fastest way to run the whole thing (frontend + API in one container):

```bash
git clone <your-repo-url> ai-resume-parser
cd ai-resume-parser
cp .env.example .env          # then put your real OPENAI_API_KEY in .env
docker compose up --build     # open http://localhost:8010
```

Prefer running it natively? See [Setup](#setup) and [Running](#running) below.

## High-Level Design (HLD)

Think of it as four parts that pass work down a line:

```
   YOU (browser)
        │  upload resume + click Extract
        ▼
 ┌───────────────┐      HTTP (POST /api/upload)      ┌────────────────────┐
 │  React UI     │ ────────────────────────────────▶ │   FastAPI backend  │
 │  (Parchment)  │ ◀──────────────────────────────── │   (the server)     │
 └───────────────┘      JSON result + document_id     └─────────┬──────────┘
                                                                │
                       ┌────────────────────────────────────────┼───────────────────────┐
                       ▼                                         ▼                       ▼
              ┌──────────────────┐                    ┌──────────────────┐      ┌──────────────┐
              │  Parser service  │                    │   LLM service    │      │   SQLite DB  │
              │ PDF/DOCX → text  │ ── raw text ─────▶ │ text → structured │ ───▶ │ saves result │
              │ (PyMuPDF/docx)   │                    │ data via OpenAI   │      │  by doc_id   │
              └──────────────────┘                    └────────┬─────────┘      └──────────────┘
                                                               │ calls
                                                               ▼
                                                       ┌──────────────┐
                                                       │  OpenAI API  │
                                                       └──────────────┘
```

**Request lifecycle (`POST /api/upload`):**

1. The React UI sends the file to the API.
2. The **parser** turns the PDF/DOCX into plain text (no AI yet).
3. The **LLM service** sends that text to OpenAI with a strict schema and gets
   back structured data that always matches the `ResumeData` model.
4. The result is saved in **SQLite** under a generated `document_id`.
5. The API returns the data; the UI renders it as cards.
6. Anyone can re-fetch it later via `GET /api/resume/{document_id}`.

**Components:**

- **Web UI** ([frontend/](frontend/)) — "Parchment", a React + Vite single-page app with a
  custom design system (warm paper palette, sunset-gradient accent, scan animation).
  This is the primary frontend.
- **Streamlit UI** ([ui/streamlit_app.py](ui/streamlit_app.py)) — a simple alternate UI kept from the build guide.
- **API** ([app/main.py](app/main.py)) — thin route handlers, validation, error mapping; also serves the built React app at `/`.
- **Parser** ([app/services/parser.py](app/services/parser.py)) — PyMuPDF (PDF) / python-docx (DOCX) → plain text.
- **LLM service** ([app/services/llm_service.py](app/services/llm_service.py)) — OpenAI Structured Outputs → `ResumeData`.
- **Storage** ([app/database.py](app/database.py)) — SQLite; `ResumeData` stored as JSON by `document_id`.
- **Models** ([app/models.py](app/models.py)) — Pydantic v2 contract shared by every layer.

> **Animated diagram:** an interactive, animated version of this design lives in
> [hld.html](hld.html). Open it in any browser — no server needed:
> ```bash
> open hld.html        # macOS   (Linux: xdg-open hld.html  ·  Windows: start hld.html)
> ```
> The full build spec is in [BUILD_GUIDE.md](BUILD_GUIDE.md).

## Project structure

```
ai-resume-parser/
├── app/                     # FastAPI backend
│   ├── main.py              # endpoints + serves the built SPA
│   ├── config.py            # settings from .env (pydantic-settings)
│   ├── models.py            # Pydantic contract (ResumeData, …)
│   ├── database.py          # SQLite storage
│   ├── services/
│   │   ├── parser.py        # PDF/DOCX → text
│   │   └── llm_service.py   # text → structured data via OpenAI
│   └── utils/logger.py      # loguru setup
├── frontend/                # React + Vite UI ("Parchment")
│   └── src/                 # components, styles, api client
├── ui/streamlit_app.py      # alternate Streamlit UI
├── tests/                   # pytest (OpenAI mocked)
├── data/                    # SQLite db + uploads (gitignored)
├── Dockerfile               # multi-stage: build SPA → serve with API
├── docker-compose.yml
├── hld.html                 # animated high-level design diagram
└── BUILD_GUIDE.md           # full build spec
```

## Tech stack

**Backend:** FastAPI · Uvicorn · OpenAI (Structured Outputs) · PyMuPDF · python-docx ·
SQLite · Pydantic v2 · pydantic-settings · loguru
**Frontend:** React 18 · Vite 6 (zero UI-kit; hand-built design system in plain CSS)
**Alternate UI:** Streamlit

## Prerequisites

- Python 3.10+ (developed on macOS with Python 3.14)
- An OpenAI API key with billing enabled

## Setup

```bash
# 1. Get the code
git clone <your-repo-url> ai-resume-parser
cd ai-resume-parser

# 2. Create a virtual environment and install backend deps
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. Configure secrets
cp .env.example .env
# then edit .env and set OPENAI_API_KEY to your real sk-... key
```

Get an OpenAI key at <https://platform.openai.com/api-keys> (add a few dollars of
billing credit — parsing a resume with `gpt-4o-mini` costs a fraction of a cent).

### Environment variables (`.env`)

| Variable | Default | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | _(required)_ | Your OpenAI key. |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model used for extraction (must support Structured Outputs). |
| `API_BASE_URL` | `http://localhost:8010` | Where the UI finds the API. |
| `LOG_LEVEL` | `INFO` | `DEBUG` for more detail. |

> **Port note:** this project defaults to **8010** because port 8000 is commonly
> already in use. Change `--port` and `API_BASE_URL` together if you need another.

## Running

**1. Start the API** (terminal 1):

```bash
source .venv/bin/activate
uvicorn app.main:app --reload --port 8010
# interactive docs: http://localhost:8010/docs
```

**2. Start the UI** (terminal 2):

```bash
source .venv/bin/activate
API_BASE_URL=http://localhost:8010 streamlit run ui/streamlit_app.py
```

Or use the helper, which starts the API and prints the UI command:

```bash
./run.sh            # PORT=8010 by default
```

## Web frontend (React + Vite)

The primary UI lives in [frontend/](frontend/). It calls the API at `/api/*`; in dev,
Vite proxies those calls to the backend (see `frontend/vite.config.js`).

**Develop** (backend on 8010 must be running):

```bash
cd frontend
npm install
npm run dev          # http://localhost:5173 (proxies /api → :8010)
```

**Production (single server)** — build the SPA; FastAPI then serves it at `/`:

```bash
cd frontend && npm run build      # outputs frontend/dist
# restart the API; it auto-serves frontend/dist at http://localhost:8010
uvicorn app.main:app --port 8010
```

> The API only serves the SPA when `frontend/dist` exists, so the backend runs
> fine without a build during pure-API development.

## Docker (single image: SPA + API)

A multi-stage [Dockerfile](Dockerfile) builds the React app, then serves it and the API
from one Python container. Needs a `.env` with `OPENAI_API_KEY`.

```bash
docker compose up --build      # then open http://localhost:8010
```

Or plain Docker:

```bash
docker build -t resume-parser .
docker run --rm --env-file .env -p 8010:8000 -v resume-data:/app/data resume-parser
```

The container listens on `8000` internally (mapped to `8010` on the host). The SQLite db
and uploads live in `/app/data` — mount a volume (as above) to persist them across restarts.

## API reference

### `POST /api/upload`

Upload a resume file (`multipart/form-data`, field name `file`).

```bash
curl -F "file=@/path/to/resume.pdf" http://localhost:8010/api/upload
```

Response `200`:

```json
{
  "document_id": "ba52b689-9bd1-41c2-8e80-57f9e8951162",
  "filename": "resume.pdf",
  "status": "success",
  "data": {
    "contact": { "name": "Michael Chen", "email": "michael.chen@email.com",
                 "phone": "(212) 555-0198", "location": "New York, NY" },
    "professional_summary": "Data scientist with 6 years…",
    "work_experience": [ { "company": "DataWorks Inc", "role": "Lead Data Scientist",
        "duration": "2021–Present", "responsibilities": ["…"] } ],
    "education": [ { "degree": "M.S. Statistics", "institution": "Columbia University", "year": "2018" } ],
    "skills_technical": ["Python", "SQL"],
    "skills_soft": ["communication"],
    "certifications": ["Google Cloud Professional Data Engineer"]
  }
}
```

Errors: `400` (unsupported/empty file), `413` (>5 MB), `422` (no readable text,
e.g. scanned PDF), `502` (OpenAI failure).

### `GET /api/resume/{document_id}`

```bash
curl http://localhost:8010/api/resume/ba52b689-9bd1-41c2-8e80-57f9e8951162
```

Returns the stored record (same shape plus `created_at`), or `404` if not found.

### `GET /health`

Liveness check → `{"status": "ok"}`.

## Tests

```bash
source .venv/bin/activate
pytest -q
```

Tests mock the OpenAI call, so they need no network access or API key.

## Known limitations / future work

- **Scanned/image PDFs** return no text → `422`. OCR (e.g. Tesseract) is future work.
- **Storage** is local SQLite; a managed Postgres would be needed to scale out.
- **Deployment** (Docker + a host like Render/Railway/Fly.io) is out of scope for
  the POC — see [BUILD_GUIDE.md](BUILD_GUIDE.md) Phase 10.
- No auth, editing, or bulk upload — single-resume POC by design.
