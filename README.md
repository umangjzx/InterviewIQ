# InterviewIQ

An AI interview platform. Organizations create interviews, candidates apply and, once approved, take a question-and-answer interview in the browser. Answers are scored by an LLM, with optional follow-up questions and a final evaluation. Django REST backend, React/Vite frontend.

## Status

Working end to end in development and covered by 26 automated tests (no network, fake LLM). Several AI-dependent parts have not been run against a live model; see [Verification status](#verification-status) and [Known limitations](#known-limitations). Treat it as a prototype, not a production-ready service.

## Features

- Accounts for candidates and organizations: registration with an emailed verification code, login/logout (token auth), password reset by emailed code, profile editing.
- Organizations create, edit and delete interviews (custom questions, DSA topics), review applications and approve them, and view a per-interview leaderboard.
- Candidates browse interviews, apply (with an optional resume), and start a session once approved.
- Interview sessions: questions are answered one at a time; each answer is scored 0-10 by an LLM; a follow-up decider can ask up to a few follow-ups; a final evaluator summarizes the session.
- On application, the resume (fetched from the allow-listed upload URL) is run through an LLM-backed extractor that produces a standardized resume, a score, a shortlisting decision and feedback. If extraction fails the application is still created.
- DSA questions with per-topic scores recorded for a session.
- In-browser proctoring wrapper on the interview route (camera access, focus detection, optional face-api.js models served from `public/models`).
- Server-side AI proxy and file-upload endpoints, so no LLM or Pinata key is shipped to the browser.

## Architecture

```mermaid
flowchart LR
    subgraph Browser["React + Vite frontend (src/)"]
        UI[Pages and forms]
        PROC[Proctoring wrapper<br/>camera, focus, face-api.js]
        AIAPI[utils/aiApi.js]
    end

    subgraph Django["Django + DRF backend"]
        USERS[users app<br/>auth, profiles, email codes]
        ORG[organization app]
        INT[interview app<br/>interviews, applications, sessions, DSA]
        PROXY[interview/ai_proxy.py<br/>/api/ai/complete, /api/ai/upload]
        AGENTS[utils/ Evaluator, FollowUpdecider,<br/>FinalEvaluator, ResumeExtractor]
        LLM[utils/llm.py<br/>provider layer]
        DB[(SQLite db.sqlite3)]
    end

    UI -- "REST + Authorization: Token" --> USERS
    UI --> ORG
    UI --> INT
    PROC --- UI
    AIAPI --> PROXY
    INT --> AGENTS
    AGENTS --> LLM
    PROXY --> LLM
    USERS --> DB
    ORG --> DB
    INT --> DB
    LLM -- "Groq or OpenRouter" --> EXT1[(LLM provider)]
    PROXY -- "Pinata JWT" --> EXT2[(Pinata / IPFS)]
```

Each view enforces authentication and ownership checks on the server. The default database is SQLite (`core/settings.py`).

## Quick start

Requirements: Python (the repo's `pyproject.toml` asks for 3.12+) and Node.js with npm. See [HOW_TO_RUN.md](HOW_TO_RUN.md) for more detail.

Backend (from the repository root):

```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then edit; see Configuration
python manage.py migrate
python manage.py runserver    # http://127.0.0.1:8000
```

Frontend (also from the repository root, where `package.json` lives; `VITE_API_URL` must be set, e.g. `http://localhost:8000/api`, see `.env.example`):

```bash
npm install
npm run dev       # Vite dev server, default http://localhost:5173
npm run build     # production build
npm run lint
```

## Configuration

Backend settings come from environment variables (a `.env` in the repo root is loaded; it is gitignored). Copy `.env.example` as a starting point. Never commit real values.

| Variable | Purpose | Required |
|---|---|---|
| `DEBUG` | Debug mode; off unless set to `true`/`1`/`yes` | Optional |
| `SECRET_KEY` | Django secret key | Required unless `DEBUG` is on |
| `ALLOWED_HOSTS` | Comma-separated hosts (default: localhost, 127.0.0.1, testserver) | Optional |
| `CORS_ALLOWED_ORIGINS` | Comma-separated allowed frontend origins | Optional (defaults to `http://localhost:5173` and `http://127.0.0.1:5173`) |
| `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | SMTP credentials for verification/reset codes; if empty, codes are printed to the server console | Optional in dev, needed for real email |
| `LLM_PROVIDER` | `groq` or `openrouter`; defaults to `groq` if `GROQ_API_KEY` is set, else `openrouter` | Optional |
| `GROQ_API_KEY`, `GROQ_MODEL` | Groq key and model | Needed when using Groq |
| `OPENROUTER_API_KEY` | OpenRouter key | Needed when using OpenRouter |
| `OPENROUTER_MODEL` | Comma-separated model list; later entries are fallbacks | Optional |
| `PINATA_JWT` | Pinata token for file uploads | Needed for uploads |
| `AI_RATE_LIMIT`, `UPLOAD_RATE_LIMIT` | Per-user throttles (defaults `30/min`, `20/hour`) | Optional |
| `AI_MAX_PROMPT_CHARS`, `UPLOAD_MAX_BYTES` | Prompt and upload size caps (defaults 8000 chars, 5 MiB) | Optional |
| `VITE_API_URL` | Backend API base URL for the frontend (non-secret) | Required for the frontend |

Do not put secrets in `VITE_*` variables: Vite publishes them to every visitor.

## API overview

All routes are under the backend root. Interview, organization, AI and most user routes require `Authorization: Token <token>`.

- `api/users/`: `register/`, `verify-email/`, `resend-code/`, `login/`, `logout/`, `forgot-password/`, `verify-reset-code/`, `resend-reset-code/`, `reset-password/`, `profile/`, `profile/<id>/`, `check-user/<id>/`, `get-id/`
- `api/organization/`: `create-org/`, `org/<id>/`, `update/`, `get-org-id/`, `is-org/`, `check-org/<id>/`
- `api/interview/`: `create-interview/`, `edit-interview/<id>/`, `delete-interview/<id>/`, `get-interview/<id>/`, `get-interviews/`, `get-all-interviews/`, `apply-interview/<id>/`, `get-applications/<id>/`, `update-application/<id>/`, `interview-session-initializer/<id>/`, `interview-session/<session_id>/`, `get-session-result/<session_id>/`, `leaderboard/<id>/`, `get-dsa-questions/<session_id>/`, `add-dsa-scores/<session_id>/<topic_id>/`
- `api/ai/complete/`: POST `{prompt, temperature}` returns `{content}`
- `api/ai/upload/`: POST multipart `file` (png, jpeg, webp, gif, pdf) returns `{url}`
- `admin/`: Django admin

## Security model

- `DEBUG` defaults to off; `SECRET_KEY` is required when it is off; `ALLOWED_HOSTS` and CORS origins come from the environment (no wildcard).
- DRF `TokenAuthentication`, with per-view ownership checks: only the owning organization can approve applications, list applicants or see the leaderboard; only the candidate who owns a session can answer in it or score it; candidates do not receive the answer key.
- LLM and Pinata keys stay on the server. The AI proxy and upload endpoints require login, are rate limited (`AI_RATE_LIMIT`, `UPLOAD_RATE_LIMIT`), and check prompt length, file size and file type. Provider errors are not leaked to the client.
- Resume URLs must start with `https://gateway.pinata.cloud/ipfs/` (SSRF protection).
- Answers are capped at 4000 characters.
- Scoring fails safe: the evaluator raises on out-of-range scores, and a failed evaluation stores "Evaluation unavailable." with a null score rather than a made-up one.

If a key was ever present in a built or deployed frontend bundle, treat it as exposed and rotate it.

## Testing

```bash
python manage.py test
```

26 tests in `users/tests.py` and `interview/tests.py` (the last run passed with `DEBUG=True`; without `DEBUG` set you need a `SECRET_KEY`). They use a fake LLM and no network. They cover registration/verification/login, organization and interview CRUD and permissions, authorization rules (answer key hidden, no self-approval, session ownership, resume URL allow-list), a full interview flow, evaluator failure and out-of-range scores, answer length limits, the AI proxy (auth, validation, rate limiting, upload checks, hidden errors), settings hardening and provider selection. There are no frontend tests.

## Verification status

Run: the 26 automated tests, and a small live check of the answer evaluator (8 calls on OpenRouter free models): a correct TCP-vs-UDP answer scored 9.0, wrong or nonsense answers and prompt-injection attempts scored 1.0-1.5. That is a sanity check, not a benchmark.

Not verified live: the follow-up decider, the final evaluator, resume extraction, the proctoring (camera/face-api.js/TensorFlow.js) behavior, and a real Pinata upload.

## Known limitations

- DSA scores are computed client-side and sent by the client, so a candidate can forge the score for their own session.
- Free LLM models are rate limited and sometimes return errors (429); the fallback model list mitigates this.
- Registration needs working SMTP credentials; otherwise codes only appear in the server console.
- Proctoring runs in the browser and is not tamper-proof.
- SQLite is the configured database; no production deployment setup is included.
- `HOW_TO_RUN.md` is partly generic (it mentions PostgreSQL, Redis and `cd src` before `npm install`); the commands above reflect the repository layout.

## License

No license file is present in the repository; all rights are reserved by default until one is added.
