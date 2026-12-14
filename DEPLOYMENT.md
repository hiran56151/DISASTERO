# DISASTERO — Deployment & Operations Guide (`DEPLOYMENT.md`)

## 1. Local Development Startup (Zero Paid API Keys Required)

### Backend (FastAPI + SQLite + ML Engine)
```powershell
cd c:\Users\91797\Downloads\DISASTERO
& ".\backend\.venv\Scripts\python.exe" scripts/build_datasets.py
& ".\backend\.venv\Scripts\python.exe" ml/training/train_and_backtest.py
cd backend
& ".\.venv\Scripts\uvicorn.exe" app.main:app --host 127.0.0.1 --port 8000
```
API docs available at `http://127.0.0.1:8000/docs`.

### Frontend (Next.js App Router)
```powershell
cd c:\Users\91797\Downloads\DISASTERO\frontend
npm install
npm run build
npm run start
```
Application available at `http://127.0.0.1:3000`.

## 2. Docker & PostgreSQL/PostGIS Deployment
Copy `.env.example` to `.env`, set `POSTGRES_PASSWORD`, `JWT_SECRET` (>= 32 chars), and optional `GEMINI_API_KEY`, then run:
```bash
docker compose up --build
```
Run Alembic migrations against PostgreSQL when initializing a fresh managed database:
```bash
cd backend
alembic upgrade head
```

## 3. Render.com Blueprint & Hosted Cloud Architecture
This repository includes [render.yaml](render.yaml) for one-click **Render Blueprint** deployment:
1. On Render (`https://dashboard.render.com`), choose **New → Blueprint** and select `https://github.com/hiran56151/DISASTERO`.
2. Render automatically provisions:
   - `disastero-api` (FastAPI Docker service with `/api/v1/health` check and auto-generated `JWT_SECRET`)
   - `disastero-web` (Next.js frontend automatically wired to `disastero-api` via `fromService` `NEXT_PUBLIC_API_HOST`)
3. **Important Supabase Note for Render (IPv4):**
   - Supabase's direct host (`db.<project-ref>.supabase.co:5432`) is **IPv6-only** by default, whereas Render free/starter services run on **IPv4**.
   - In Supabase Dashboard → **Connect → Method: Session pooler** (or Transaction pooler), copy the IPv4 Pooler connection string (e.g. `postgresql://postgres.<ref>:<PASSWORD>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require`) and paste it into `DATABASE_URL` on `disastero-api`.
   - Set `GEMINI_API_KEY`, `GEMINI_API_KEY_FALLBACK`, `SUPABASE_URL`, and `SUPABASE_ANON_KEY` in the Render service Environment tab.

## 4. Backup & Recovery
- Datasets (`data/*.csv`) and ML evaluation artifacts (`ml/evaluation/*`) are deterministic and reproducible from `scripts/build_datasets.py` + `ml/training/train_and_backtest.py`.
- For PostgreSQL production instances, enable automated daily `pg_dump` snapshots and retain uploaded CSV increments in object storage.
