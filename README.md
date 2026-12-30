# LIFEWEAVE

AI-powered personal assistance platform: assistant chat (text + voice, English / Telugu / Hindi), document understanding, daily planner, user-approved memory, and expense organizer.

FastAPI + SQLAlchemy backend on **PostgreSQL**, React + Vite frontend. The repository includes a one-click **Render Blueprint** (`render.yaml`) that provisions (or links an existing) Render Postgres, the FastAPI backend (Docker, with Tesseract OCR) and the static React frontend.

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
| Backend  | FastAPI, SQLAlchemy 2, Pydantic v2, PyJWT, pwdlib (Argon2), psycopg2 |
| Database | PostgreSQL 16 (SQLite only as an optional local-dev/test fallback) |
| Frontend | React 18, Vite 5, Recharts |
| Deploy   | Render Blueprint, Docker, Docker Compose, nginx |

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
│   │   ├── config.py       # env-driven settings (PostgreSQL)
│   │   └── main.py         # FastAPI app + /health
│   ├── tests/              # pytest smoke tests (PostgreSQL in CI)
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
├── render.yaml             # Render Blueprint: Postgres + backend + frontend
├── docker-compose.yml      # Self-hosted stack: Postgres + backend + nginx frontend
└── .env.example
```

---

## Quick start (local development with PostgreSQL)

### 1. Start PostgreSQL

Use Docker (no PostgreSQL install needed):

```bash
docker run --name lifeweave-pg \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=lifeweave \
  -p 5432:5432 -d postgres:16
```

Or use an existing PostgreSQL server and create a database:

```sql
CREATE DATABASE lifeweave;
```

### 2. Backend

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

`backend/.env.example` already points at `postgresql://postgres:postgres@localhost:5432/lifeweave`. Tables are created automatically on startup.

- API: <http://localhost:8000>
- Swagger docs: <http://localhost:8000/docs>
- Health check: <http://localhost:8000/health> (returns `"database": "postgresql"`)

> **No PostgreSQL running?** In development only you can put
> `DATABASE_URL=sqlite:///./lifeweave.db` in `backend/.env` for a quick test.
> This is rejected when `ENVIRONMENT=production`.

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. Vite proxies `/api` to `http://localhost:8000`, so no CORS setup is needed locally.

### 4. Enable OCR (optional)

Install Tesseract and its language data:

- Windows: [UB Mannheim build](https://github.com/UB-Mannheim/tesseract/wiki) — select Telugu (`tel`) and Hindi (`hin`) during setup.
- Debian/Ubuntu: `sudo apt install tesseract-ocr tesseract-ocr-eng tesseract-ocr-tel tesseract-ocr-hin`
- macOS: `brew install tesseract tesseract-lang`

The backend Docker image already includes Tesseract with `eng`, `tel` and `hin`. Without Tesseract, PDF and plain-text uploads still work; image uploads return a clear error.

---

## Configuration

Backend settings live in environment variables (or `backend/.env` locally; the real `.env` is git-ignored).

| Variable | Default | Description |
| -------- | ------- | ----------- |
| `DATABASE_URL` | `postgresql://postgres:postgres@localhost:5432/lifeweave` (dev only) | **Required in production.** PostgreSQL URL. `postgres://` is normalized to `postgresql://` automatically (Render/Heroku style). |
| `DB_SSLMODE` | empty | Optional libpq SSL mode (e.g. `require`) for external/managed databases. Ignored if the URL already has `?sslmode=`. |
| `JWT_SECRET_KEY` | insecure dev value | **Required in production.** Random string of at least 32 characters used to sign tokens. Example placeholders are rejected. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | Token lifetime (24 hours). |
| `ENVIRONMENT` | `development` | Set to `production` to refuse startup with a weak/placeholder secret, a missing `DATABASE_URL`, or a non-PostgreSQL database. Render (`RENDER=true`) is always treated and reported as `production`. |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` (dev); `https://lifeweave-frontend.onrender.com` (Render) | Comma-separated allowed frontend origins. Whitespace, duplicate entries and trailing slashes are normalized. |
| `MAX_UPLOAD_MB` | `10` | Maximum document upload size. |
| `USE_TRANSFORMER` | `0` | `1` enables the optional PyTorch intent model. |

Generate a production secret with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Frontend build-time setting (`frontend/.env`, optional):

| Variable | Behavior |
| -------- | -------- |
| `VITE_API_URL` not set | `npm run dev` uses the Vite proxy; a production build falls back to `https://lifeweave.onrender.com` |
| `VITE_API_URL=https://api.example.com` | Calls that backend origin |
| `VITE_API_URL=` (empty) | Calls `/api` on the same origin (nginx reverse proxy in docker-compose) |

The database schema is created on backend startup, and existing databases are migrated in place (adds missing `user_id` columns/indexes on both PostgreSQL and SQLite).

---

## Testing

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

By default the suite uses a throwaway SQLite database so it works anywhere. To run the exact same tests against PostgreSQL (recommended, same as CI and Render):

```bash
# create the test database once (e.g. inside your local PostgreSQL)
#   CREATE DATABASE lifeweave_test;

# macOS / Linux
TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/lifeweave_test pytest

# Windows PowerShell
$env:TEST_DATABASE_URL="postgresql://postgres:postgres@localhost:5432/lifeweave_test"; pytest
```

`TEST_DATABASE_URL` is **wiped** by the test suite — only ever point it at a disposable database.

GitHub Actions (`.github/workflows/ci.yml`) runs the backend tests against a `postgres:16` service container and builds the frontend on every push and pull request.

Frontend build check:

```bash
cd frontend
npm run build
npm run preview
```

---

## Deploy on Render (PostgreSQL)

`render.yaml` at the repository root is a complete Render Blueprint: it provisions/links the PostgreSQL database, the FastAPI backend and the static React frontend, and wires `DATABASE_URL` and `JWT_SECRET_KEY` automatically. **No manual environment variables are needed when you deploy with the Blueprint.**

### Recommended — Render Blueprint (one click)

1. Push the repository to GitHub (`git push origin main`).
2. In the [Render Dashboard](https://dashboard.render.com): **New +** → **Blueprint** → select the LIFEWEAVE repository → **Apply**.
3. Render reads `render.yaml` and configures these resources in **Oregon**:

   | Resource | What it is |
   | --- | --- |
   | `life_wave_postgre` | Render Postgres (free plan). If a Postgres with this name already exists in your workspace, Render **links the existing database** instead of creating a second one. |
   | `lifeweave` | FastAPI backend, built from `backend/Dockerfile` (includes Tesseract OCR). Health check path: `/health`. |
   | `lifeweave-frontend` | Static React frontend, built from `frontend/`. |

   Render injects `DATABASE_URL` into the backend from the database above and generates a strong `JWT_SECRET_KEY`. `ENVIRONMENT=production` and `CORS_ORIGINS=https://lifeweave-frontend.onrender.com,http://localhost:5173` are set in the Blueprint too.
4. Wait for the first build to finish (a few minutes), then verify:
   - Health: <https://lifeweave.onrender.com/health> → `{"status":"ok","database":"postgresql","environment":"production",...}`
   - Swagger docs: <https://lifeweave.onrender.com/docs>
   - Frontend: <https://lifeweave-frontend.onrender.com>
5. Tables are created automatically on the first backend startup. Deploy logs should include lines like `[startup] database: postgresql://... (environment=production)` and `[startup] CORS allowed origins: ['https://lifeweave-frontend.onrender.com', ...]` — **not** `localhost:5432`.
6. If you changed environment variables or `render.yaml` on an existing service, trigger **Manual Deploy → Deploy latest commit** and confirm the running commit in the Render dashboard.

Notes:

- **One free Postgres per workspace:** if your existing free Render Postgres has a different name than `life_wave_postgre`, change the name in `render.yaml` (in both the `databases` entry and `fromDatabase.name`), or keep your database and set `DATABASE_URL` manually as described below.
- **Existing manual services:** Render matches resources by name. If your current backend service is named `lifeweave`, the Blueprint updates it in place; if it has another name, the Blueprint creates `lifeweave` and you can delete the old service.
- **CORS configuration:** the frontend origin is `https://lifeweave-frontend.onrender.com`, not `https://lifeweave-web.onrender.com`. `render.yaml` sets `CORS_ORIGINS=https://lifeweave-frontend.onrender.com,http://localhost:5173`; if you manage the backend manually, set the same value (or an explicit comma-separated list of your own origins).
- **Service names already taken:** choose unique names in `render.yaml` and update `CORS_ORIGINS` (backend) and `VITE_API_URL` (frontend) to the new URLs.
- **Frontend hosted elsewhere** (Vercel, Netlify, GitHub Pages, etc.): set `VITE_API_URL=https://<your-backend>.onrender.com` there and add that frontend origin to `CORS_ORIGINS` in Render.

### Alternative — configure an existing manual backend service

If you created the Render Web Service manually instead of using the Blueprint, open it in the Render Dashboard → **Environment** and add/verify these variables, then redeploy:

| Key | Value |
| --- | --- |
| `DATABASE_URL` | Database **Internal Database URL** (Postgres → Connect). Must contain `postgresql://` and the correct password. |
| `JWT_SECRET_KEY` | Long random string (at least 32 characters): `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `ENVIRONMENT` | `production` |
| `CORS_ORIGINS` | Exact frontend origin(s), comma-separated, e.g. `https://lifeweave-frontend.onrender.com` (scheme + host, no trailing slash) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` |
| `MAX_UPLOAD_MB` | `10` |
| `USE_TRANSFORMER` | `0` |

After saving the variables, click **Manual Deploy → Deploy latest commit** and check the deploy logs for the startup database/CORS lines.

Backend service settings: **Runtime** Docker, **Root Directory** `backend`, **Dockerfile Path** `./Dockerfile`, **Region** Oregon (same as the database), **Health Check Path** `/health`.

> **Region mismatch?** Render's *Internal* Database URL only works between services in the same region. If the backend is not in Oregon, use the **External Database URL** (`...@dpg-xxxx-a.oregon-postgres.render.com/dbname`) instead; the app automatically adds `sslmode=require` for `*.render.com` hosts.

**Why "connection to localhost:5432 failed" happens on Render:** that error means `DATABASE_URL` is missing from the backend service's environment, so the app used its local-dev fallback. With the latest code, a missing `DATABASE_URL` on Render instead stops immediately with a clear `DATABASE_URL is not set...` message in the deploy logs. Add the variable above (or deploy via the Blueprint) to fix it.

**Frontend static site (if created manually):**

- Root Directory: `frontend`
- Build Command: `npm ci && npm run build`
- Publish Directory: `dist`
- Environment variable: `VITE_API_URL=https://<your-backend>.onrender.com` (no trailing slash, no `/api`)
- Rewrite rule: `/*` → `/index.html`
- Rebuild/redeploy the static site after changing `VITE_API_URL`.

**Free plan notes:** Free web services spin down after 15 minutes without traffic (next request takes ~1 minute to wake up), uploaded files/documents are stored in PostgreSQL so they persist, and **free Render Postgres databases expire 30 days after creation** (upgrade to a paid plan to keep data; after a 14-day grace period an expired free database is deleted).

### Self-hosted — Docker Compose (PostgreSQL + nginx)

```bash
copy .env.example .env     # cp on macOS/Linux
# Edit .env and set strong values for POSTGRES_PASSWORD and JWT_SECRET_KEY

docker compose up --build -d
```

- Frontend: <http://localhost:8080>
- API: <http://localhost:8000> and <http://localhost:8000/docs>
- Frontend `/api/*` requests are proxied to the backend container, so no CORS is involved.

Stop with `docker compose down`. Add `-v` only if you also want to delete the database volume.

### Production checklist

- [ ] `DATABASE_URL` points to PostgreSQL (required in production; non-PostgreSQL URLs are rejected).
- [ ] `JWT_SECRET_KEY` is a random value of at least 32 characters and **not** committed.
- [ ] `ENVIRONMENT=production` (Render is treated as production automatically).
- [ ] `CORS_ORIGINS` contains your real frontend origin(s), e.g. `https://lifeweave-frontend.onrender.com`.
- [ ] `DB_SSLMODE=require` only if your provider's URL does not already include `sslmode` (Render's internal URL works without it).
- [ ] Reverse proxy / platform enforces HTTPS (Render does automatically).
- [ ] `GET /health` returns `{"status":"ok","database":"postgresql",...}` after deploy.
- [ ] `.env`, `*.db`, `node_modules/` and `dist/` are not tracked by git (already covered by `.gitignore`).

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
| GET | `/health` | Health check incl. DB ping (no prefix) |

Full interactive reference: `/docs` (Swagger UI) or `/redoc`.

---

## Troubleshooting

| Problem | Fix |
| ------- | --- |
| `DATABASE_URL is not set. On Render...` or `DATABASE_URL must be set...` | The web service has no `DATABASE_URL` env var, so it would fall back to `localhost:5432`. Add `DATABASE_URL` in Render → Web Service → Environment (use the Internal Database URL from your Postgres), then redeploy. Blueprint deployments do this automatically via `fromDatabase`. |
| `connection to server at "localhost" (::1), port 5432 failed: Connection refused` on Render | Same cause: `DATABASE_URL` is missing from the backend service's environment. It is **not** using your Render Postgres. Add the database URL and redeploy. |
| `JWT_SECRET_KEY must be set to a strong random value (at least 32 characters)...` | Add a random `JWT_SECRET_KEY` of at least 32 characters under Web Service → Environment (replace placeholder values), or let the Blueprint generate one. |
| `SQLite is not supported when ENVIRONMENT=production` | Use a PostgreSQL `DATABASE_URL`; SQLite is only for local development/tests. |
| Render deploy fails health check | Open the deploy logs and `GET /health`. Usually `DATABASE_URL` is wrong, missing, or the database is in another region/workspace (use the External URL + SSL, or move the service to the same region). |
| `connection refused` / timeout locally | PostgreSQL is not running or the URL/password is wrong. Start it (`docker run ... postgres:16`) or, in development only, use `sqlite:///./lifeweave.db`. |
| `Email already registered` | Use another email or log in. |
| `401 Invalid or expired authentication token` | The token expired or `JWT_SECRET_KEY` changed; log in again. |
| CORS error in the browser / `Disallowed CORS origin` | Add the exact frontend origin (scheme + host + port, e.g. `https://lifeweave-frontend.onrender.com`, no trailing slash) to `CORS_ORIGINS`, save, and **Manual Deploy → Deploy latest commit**. Verify startup log shows the origin and the service is running the latest commit. |
| Frontend shows "Cannot reach the LIFEWEAVE server" | Backend is waking up (free tier, wait ~1 min), or `VITE_API_URL` is wrong. Rebuild the static site after changing `VITE_API_URL`. |
| Free Render Postgres stopped working after a month | Free databases expire 30 days after creation; upgrade the database to a paid plan within the 14-day grace period. |
| Image upload says OCR unavailable | Install Tesseract with `eng`, `tel`, `hin` language packs (already included in the backend Docker image). |
| `413 File is too large` | Raise `MAX_UPLOAD_MB` (and nginx `client_max_body_size` when using compose). |
| Port `8000` already in use | Stop the other process or run uvicorn on another port and update the Vite proxy. |

## Documentation

- Software requirements: [`documentation/LIFEWEAVE_SRS.md`](documentation/LIFEWEAVE_SRS.md)
- Research notes: `research/`
