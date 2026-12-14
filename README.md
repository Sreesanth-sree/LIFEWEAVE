# LIFEWEAVE

AI-powered personal assistance platform: assistant chat (text + voice, English / Telugu / Hindi), document understanding, daily planner, user-approved memory, and expense organizer.

FastAPI + SQLAlchemy backend, React + Vite frontend, SQLite for local development and PostgreSQL for production.

---

## Features

- **AI Assistant** – rule-based intent detection for English, Telugu and Hindi. Add tasks, log expenses, plan the day, save memories and get document help from natural language.
- **Documents** – upload PDF, image (OCR) or text files and get an extractive summary plus key terms.
- **Planner** – tasks with priority, deadline and duration; auto-generated daily schedule.
- **Memory** – the assistant proposes memories, the user explicitly approves them before they are used.
- **Expenses** – automatic categorisation and monthly totals by category with a chart.
- **Auth** – email/password registration with Argon2 hashing and JWT bearer tokens. All data is scoped per user.
- **Dashboard** – live overview of tasks, documents, memories and spending.

## Tech stack

| Layer    | Technology |
| -------- | ---------- |
| Backend  | FastAPI, SQLAlchemy 2, Pydantic v2, PyJWT, pwdlib (Argon2) |
| Database | SQLite (dev) / PostgreSQL (production) |
| Frontend | React 18, Vite 5, Recharts |
| Deploy   | Docker, Docker Compose, nginx |

## Project structure

```
LIFEWEAVE/
├── backend/
│   ├── app/
│   │   ├── ai/             # intent detection, summarizer, planner, categorizer
│   │   ├── auth/           # JWT + password hashing
│   │   ├── database/       # engine, session, migrations
│   │   ├── models/         # SQLAlchemy models
│   │   ├── routes/         # API endpoints
│   │   ├── services/       # document text extraction / OCR
│   │   ├── config.py       # env-driven settings
│   │   └── main.py         # FastAPI app
│   ├── tests/              # pytest smoke tests
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── requirements-ai.txt # optional PyTorch model
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── modules/        # Dashboard, Assistant, Documents, Planner, Memory, Expenses
│   │   └── services/api.js
│   ├── Dockerfile
│   ├── nginx.conf
│   └── .env.example
├── docker-compose.yml
└── .env.example
```

---

## Prerequisites

- Python **3.11+**
- Node.js **18+** (npm)
- Optional: PostgreSQL 14+ (production / persistent data)
- Optional: Tesseract OCR with `eng`, `tel`, `hin` language packs (image uploads)

---

## Quick start (local development)

### 1. Backend

```bash
cd backend
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
copy .env.example .env      # Windows  (cp on macOS/Linux)
uvicorn app.main:app --reload --port 8000
```

The API is at <http://localhost:8000>, interactive docs at <http://localhost:8000/docs>, health check at <http://localhost:8000/health>.

> `requirements.txt` no longer installs PyTorch. Only if you enable the optional transformer intent model (`USE_TRANSFORMER=1`) run `pip install -r requirements-ai.txt` — it downloads ~1 GB.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. Vite proxies `/api` to `http://localhost:8000`, so no CORS setup is needed in development.

### 3. Enable OCR (optional)

Install Tesseract and its language data:

- Windows: [UB Mannheim build](https://github.com/UB-Mannheim/tesseract/wiki) — select Telugu (`tel`) and Hindi (`hin`) during setup.
- Debian/Ubuntu: `sudo apt install tesseract-ocr tesseract-ocr-eng tesseract-ocr-tel tesseract-ocr-hin`
- macOS: `brew install tesseract tesseract-lang`

Without Tesseract, PDF and plain-text uploads still work; image uploads return a clear error.

---

## Configuration

Backend settings live in `backend/.env` (copy from `backend/.env.example`; the real file is git-ignored).

| Variable | Default | Description |
| -------- | ------- | ----------- |
| `DATABASE_URL` | `sqlite:///./lifeweave.db` | SQLAlchemy URL. Use `postgresql://user:pass@host:5432/lifeweave` in production. |
| `JWT_SECRET_KEY` | insecure dev value | **Required in production.** Long random string used to sign tokens. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | Token lifetime (24 hours). |
| `ENVIRONMENT` | `development` | Set to `production` to refuse startup with a default secret. |
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated allowed frontend origins. |
| `MAX_UPLOAD_MB` | `10` | Maximum document upload size. |
| `USE_TRANSFORMER` | `0` | `1` enables the optional PyTorch intent model. |

Generate a production secret with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Frontend build-time setting (`frontend/.env`):

| Variable | Default | Description |
| -------- | ------- | ----------- |
| `VITE_API_URL` | empty | Backend origin when the API is on a different host (e.g. `https://lifeweave-api.onrender.com`). Leave empty when nginx/Vite proxy `/api` on the same origin. |

Tables are created automatically on startup, and existing databases are migrated in place (the `user_id` columns).

---

## Testing

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

The suite covers registration/login, JWT protection, tasks and scheduling, assistant task/expense flows, memory approval, document upload/delete and OpenAPI generation. It uses an isolated SQLite database in the system temp directory, so it never touches your data.

Build check for the frontend:

```bash
cd frontend
npm run build      # output in frontend/dist
npm run preview    # serve the production build locally
```

A GitHub Actions workflow (`.github/workflows/ci.yml`) runs both on every push and pull request.

---

## Deployment

### Option A — Docker Compose (frontend + backend + PostgreSQL)

The repository ships with a production-ready stack: PostgreSQL, the FastAPI backend (including Tesseract OCR) and an nginx-served frontend that proxies `/api`.

```bash
# 1. Create the deployment environment file
copy .env.example .env     # cp on macOS/Linux

# 2. Edit .env and set strong values for
#    POSTGRES_PASSWORD and JWT_SECRET_KEY

# 3. Build and start
docker compose up --build -d
```

- Frontend: <http://localhost:8080>
- API: <http://localhost:8000> and <http://localhost:8000/docs>
- Frontend's `/api/*` requests are proxied to the backend container, so no CORS is involved.

Stop with `docker compose down`. Add `-v` only if you also want to delete the database volume.

### Option B — Backend on Render / Railway / Fly.io

Any Docker host can build `backend/Dockerfile` directly:

- Build context: `backend`
- Exposed port: `8000` (the container honours `$PORT`)
- Health check path: `/health`
- Required env vars: `DATABASE_URL`, `JWT_SECRET_KEY`, `ENVIRONMENT=production`, `CORS_ORIGINS=https://your-frontend-url`

> Free tiers often use an ephemeral filesystem. A SQLite database will be wiped on redeploy — use a managed PostgreSQL instance and set `DATABASE_URL` accordingly.

If the platform does not use Docker, use the start command:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

### Option C — Frontend on Vercel / Netlify / GitHub Pages

- Build command: `npm run build`
- Output directory: `dist`
- Root directory: `frontend`
- Environment variable: `VITE_API_URL=https://your-backend-url` (no trailing slash, no `/api`)

Then add the frontend origin to the backend's `CORS_ORIGINS`.

### Production checklist

- [ ] `JWT_SECRET_KEY` set to a long random value and **not** committed.
- [ ] `ENVIRONMENT=production`.
- [ ] PostgreSQL `DATABASE_URL` configured (persistent storage).
- [ ] `CORS_ORIGINS` contains only your real frontend origin(s).
- [ ] Reverse proxy / platform enforces HTTPS.
- [ ] `.env`, `*.db`, `node_modules/` and `dist/` are not tracked by git (already covered by `.gitignore`).
- [ ] `GET /health` returns `{"status": "ok"}` after deploy.

---

## API overview

All endpoints are prefixed with `/api` and, except for register/login, require `Authorization: Bearer <token>`.

| Method | Path | Purpose |
| ------ | ---- | ------- |
| POST | `/api/auth/register` | Create an account |
| POST | `/api/auth/login` | Obtain a JWT |
| GET | `/api/auth/me` | Current user |
| POST | `/api/assistant/chat` | Chat / intent handling |
| POST | `/api/documents/upload` | Upload and summarize a file |
| GET | `/api/documents` | List documents |
| GET/DELETE | `/api/documents/{id}` | Read / delete a document |
| GET/POST | `/api/planner/tasks` | List / create tasks |
| PATCH | `/api/planner/tasks/{id}/toggle` | Toggle completion |
| DELETE | `/api/planner/tasks/{id}` | Delete a task |
| GET | `/api/planner/schedule` | Generate today's schedule |
| GET/POST | `/api/memory` | List / add memories |
| PATCH | `/api/memory/{id}/approve` | Approve a memory |
| DELETE | `/api/memory/{id}` | Forget a memory |
| GET/POST | `/api/expenses` | List / add expenses |
| DELETE | `/api/expenses/{id}` | Delete an expense |
| GET | `/api/expenses/summary` | Monthly totals by category |
| GET | `/health` | Health check (no prefix) |

Full interactive reference: `/docs` (Swagger UI) or `/redoc`.

---

## Troubleshooting

| Problem | Fix |
| ------- | --- |
| `Email already registered` | Use another email or log in. |
| `401 Invalid or expired authentication token` | The token expired or the backend secret changed; log in again. |
| Frontend shows "Cannot reach the LIFEWEAVE server" | Backend not running / wrong `VITE_API_URL`. In dev, start uvicorn on port `8000`. |
| CORS error in the browser | Add the exact frontend origin (scheme + host + port) to `CORS_ORIGINS`. |
| Image upload says OCR unavailable | Install Tesseract plus `eng`, `tel`, `hin` language data. |
| `413 File is too large` | Raise `MAX_UPLOAD_MB` (and nginx `client_max_body_size`). |
| Port `8000` already in use | Stop the other process or run uvicorn on another port and update the Vite proxy. |
| `ENVIRONMENT=production` startup error | Set a real `JWT_SECRET_KEY`; the default is rejected on purpose. |

## Documentation

- Software requirements: [`documentation/LIFEWEAVE_SRS.md`](documentation/LIFEWEAVE_SRS.md)
- Research notes: `research/`
