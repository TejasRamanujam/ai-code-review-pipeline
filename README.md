# AI Code Review Pipeline

An automated code review service that reviews GitHub pull requests using ML (XGBoost) to predict bug risk, plus static analysis for security, style, and performance issues.

## Architecture

- **Backend**: FastAPI + Celery (Redis broker) + SQLite + XGBoost
- **Frontend**: React + TypeScript + Vite + Recharts
- **Infrastructure**: Docker Compose (backend, Celery worker, Redis, frontend via nginx)

## Features

- GitHub webhook integration for automatic PR review on open/sync
- ML-based risk scoring using XGBoost
- Static analysis: security (SQL injection, XSS, secrets, command injection), style, performance
- Dashboard with KPI cards, risk trend charts, issue breakdowns
- Interactive diff viewer with inline issue annotations
- Configurable analyzer rules and severity thresholds

## Quick Start

```bash
docker compose up --build
```

- Frontend: http://localhost
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Local Development

### Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Celery Worker

```bash
cd backend
celery -A tasks.celery_app worker --loglevel=info
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | /api/webhook | GitHub webhook receiver |
| GET | /api/repos | List repositories |
| POST | /api/repos | Add a repository |
| GET | /api/repos/{id}/prs | List PRs for a repo |
| GET | /api/prs/{id} | Get PR detail |
| GET | /api/prs/{id}/status | Poll analysis status |
| GET | /api/prs/{id}/results | Get review results |
| POST | /api/analyze | Manual trigger analysis |
| GET | /api/dashboard | Aggregate dashboard stats |
| GET/PUT | /api/config | View/update analyzer config |

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| REDIS_URL | redis://localhost:6379/0 | Redis broker URL for Celery |
| DATABASE_URL | sqlite:///./code_review.db | SQLite database URL |
