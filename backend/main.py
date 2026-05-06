import hashlib
import hmac
import json
import os
from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, Request, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import SessionLocal, engine, init_db, get_db
from models import Base, Repository, PullRequest, ReviewResult
from tasks import celery_app, analyze_pr, train_risk_model, ANALYZER_CONFIG

app = FastAPI(title="AI Code Review Pipeline", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()
    if not os.path.exists(os.path.join(os.path.dirname(__file__), "models", "risk_model.pkl")):
        train_risk_model.delay()


# ----- Pydantic Schemas -----

class RepoCreate(BaseModel):
    owner: str
    name: str
    webhook_secret: str


class RepoResponse(BaseModel):
    id: int
    owner: str
    name: str
    created_at: datetime

    class Config:
        from_attributes = True


class PRResponse(BaseModel):
    id: int
    repo_id: int
    pr_number: int
    title: str
    status: str
    risk_score: float
    author: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ReviewResponse(BaseModel):
    id: int
    pr_id: int
    issues: list
    created_at: datetime

    class Config:
        from_attributes = True


class ConfigUpdate(BaseModel):
    analyzers: Optional[dict] = None
    severity_thresholds: Optional[dict] = None


# ----- Webhook -----

@app.post("/api/webhook")
async def github_webhook(request: Request, db: Session = Depends(get_db)):
    body_bytes = await request.body()
    body_str = body_bytes.decode("utf-8")
    signature = request.headers.get("X-Hub-Signature-256", "")
    event_type = request.headers.get("X-GitHub-Event", "")

    try:
        payload = json.loads(body_str)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    repo_full_name = payload.get("repository", {}).get("full_name", "")
    if repo_full_name:
        owner, name = repo_full_name.split("/", 1)
        repo = db.query(Repository).filter(
            Repository.owner == owner, Repository.name == name
        ).first()
    else:
        repo = None

    if repo and repo.webhook_secret:
        expected = hmac.new(
            repo.webhook_secret.encode(),
            body_bytes,
            hashlib.sha256
        ).hexdigest()
        if signature != f"sha256={expected}":
            raise HTTPException(status_code=403, detail="Invalid signature")

    if event_type in ("pull_request",):
        action = payload.get("action", "")
        if action in ("opened", "synchronize"):
            pr_data = payload.get("pull_request", {})
            return await _handle_pr_event(repo, pr_data, db, payload)

    return {"status": "ignored", "event": event_type}


async def _handle_pr_event(repo, pr_data: dict, db: Session, payload: dict):
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not registered")

    pr_number = pr_data.get("number", 0)
    title = pr_data.get("title", "Untitled")
    author = pr_data.get("user", {}).get("login", "unknown")

    diff_url = pr_data.get("diff_url", "")
    diff_text = ""
    if diff_url:
        import httpx
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.get(diff_url)
                diff_text = resp.text
            except Exception:
                diff_text = str(pr_data)

    existing = db.query(PullRequest).filter(
        PullRequest.repo_id == repo.id,
        PullRequest.pr_number == pr_number
    ).first()

    if existing:
        existing.diff_text = diff_text
        existing.title = title
        existing.status = "pending"
        db.commit()
        pr_id = existing.id
    else:
        pr = PullRequest(
            repo_id=repo.id,
            pr_number=pr_number,
            title=title,
            diff_text=diff_text,
            author=author,
        )
        db.add(pr)
        db.commit()
        db.refresh(pr)
        pr_id = pr.id

    analyze_pr.delay(pr_id)
    return {"status": "queued", "pr_id": pr_id}


# ----- Repositories -----

@app.get("/api/repos")
def list_repos(db: Session = Depends(get_db)):
    return db.query(Repository).order_by(Repository.created_at.desc()).all()


@app.post("/api/repos", response_model=RepoResponse)
def create_repo(repo: RepoCreate, db: Session = Depends(get_db)):
    existing = db.query(Repository).filter(
        Repository.owner == repo.owner,
        Repository.name == repo.name
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Repository already exists")
    db_repo = Repository(**repo.model_dump())
    db.add(db_repo)
    db.commit()
    db.refresh(db_repo)
    return db_repo


# ----- Pull Requests -----

@app.get("/api/repos/{repo_id}/prs")
def list_prs(repo_id: int, status: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(PullRequest).filter(PullRequest.repo_id == repo_id)
    if status:
        q = q.filter(PullRequest.status == status)
    return q.order_by(PullRequest.created_at.desc()).all()


@app.get("/api/prs/{pr_id}", response_model=PRResponse)
def get_pr(pr_id: int, db: Session = Depends(get_db)):
    pr = db.query(PullRequest).filter(PullRequest.id == pr_id).first()
    if not pr:
        raise HTTPException(status_code=404, detail="PR not found")
    return pr


@app.get("/api/prs/{pr_id}/status")
def get_pr_status(pr_id: int, db: Session = Depends(get_db)):
    pr = db.query(PullRequest).filter(PullRequest.id == pr_id).first()
    if not pr:
        raise HTTPException(status_code=404, detail="PR not found")
    return {"status": pr.status, "risk_score": pr.risk_score}


@app.get("/api/prs/{pr_id}/results")
def get_pr_results(pr_id: int, db: Session = Depends(get_db)):
    pr = db.query(PullRequest).filter(PullRequest.id == pr_id).first()
    if not pr:
        raise HTTPException(status_code=404, detail="PR not found")
    results = db.query(ReviewResult).filter(ReviewResult.pr_id == pr_id).all()
    return {
        "pr": pr,
        "results": results,
    }


# ----- Manual Analysis -----

@app.post("/api/analyze")
def manual_analyze(pr_id: int = Query(...), db: Session = Depends(get_db)):
    pr = db.query(PullRequest).filter(PullRequest.id == pr_id).first()
    if not pr:
        raise HTTPException(status_code=404, detail="PR not found")
    analyze_pr.delay(pr_id)
    return {"status": "queued", "pr_id": pr_id}


# ----- Dashboard -----

@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db)):
    total_prs = db.query(PullRequest).count()
    completed_prs = db.query(PullRequest).filter(PullRequest.status == "completed").count()
    failed_prs = db.query(PullRequest).filter(PullRequest.status == "failed").count()
    pending_prs = db.query(PullRequest).filter(PullRequest.status.in_(["pending", "analyzing"])).count()

    all_completed = db.query(PullRequest).filter(PullRequest.status == "completed").order_by(PullRequest.created_at.desc()).limit(30).all()
    avg_risk = sum(p.risk_score for p in all_completed) / len(all_completed) if all_completed else 0

    risk_trend = [
        {
            "date": p.created_at.strftime("%Y-%m-%d") if p.created_at else "",
            "risk_score": p.risk_score,
            "pr_id": p.id,
        }
        for p in all_completed
    ]

    total_issues = 0
    categories = {"security": 0, "style": 0, "performance": 0}
    severities = {"critical": 0, "high": 0, "medium": 0, "low": 0}

    results = db.query(ReviewResult).all()
    for r in results:
        if r.issues:
            total_issues += len(r.issues)
            for issue in r.issues:
                cat = issue.get("category", "other")
                categories[cat] = categories.get(cat, 0) + 1
                sev = issue.get("severity", "low")
                severities[sev] = severities.get(sev, 0) + 1

    pr_volume = []
    from collections import defaultdict
    by_date = defaultdict(int)
    for pr in db.query(PullRequest).filter(
        PullRequest.created_at != None
    ).order_by(PullRequest.created_at).all():
        if pr.created_at:
            by_date[pr.created_at.strftime("%Y-%m-%d")] += 1
    pr_volume = [{"date": k, "count": v} for k, v in sorted(by_date.items())[-30:]]

    return {
        "total_prs": total_prs,
        "completed_prs": completed_prs,
        "failed_prs": failed_prs,
        "pending_prs": pending_prs,
        "avg_risk_score": round(avg_risk, 3),
        "total_issues": total_issues,
        "risk_trend": risk_trend,
        "issues_by_category": categories,
        "issues_by_severity": severities,
        "pr_volume": pr_volume,
    }


# ----- Config -----

@app.get("/api/config")
def get_config():
    return ANALYZER_CONFIG


@app.put("/api/config")
def update_config(config: ConfigUpdate):
    if config.analyzers:
        ANALYZER_CONFIG["security"] = config.analyzers.get("security", ANALYZER_CONFIG.get("security", True))
        ANALYZER_CONFIG["style"] = config.analyzers.get("style", ANALYZER_CONFIG.get("style", True))
        ANALYZER_CONFIG["performance"] = config.analyzers.get("performance", ANALYZER_CONFIG.get("performance", True))
    if config.severity_thresholds:
        ANALYZER_CONFIG["severity_thresholds"] = config.severity_thresholds
    return ANALYZER_CONFIG


# ----- Health Check -----

@app.get("/api/health")
def health_check():
    return {"status": "ok", "timestamp": datetime.now(timezone.utc).isoformat()}
