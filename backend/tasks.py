import os
import numpy as np
from celery import Celery
from database import SessionLocal, init_db
from models import PullRequest, ReviewResult
from analyzers.security import analyze_security
from analyzers.style import analyze_style
from analyzers.performance import analyze_performance
from analyzers.risk_model import risk_classifier

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
celery_app = Celery("code_review", broker=REDIS_URL)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

ANALYZER_CONFIG = {
    "security": True,
    "style": True,
    "performance": True,
    "severity_thresholds": {
        "critical": True,
        "high": True,
        "medium": True,
        "low": True,
    },
}


@celery_app.task
def analyze_pr(pr_id: int):
    init_db()
    db = SessionLocal()
    try:
        pr = db.query(PullRequest).filter(PullRequest.id == pr_id).first()
        if not pr:
            return {"error": "PR not found"}

        pr.status = "analyzing"
        db.commit()

        all_issues = []

        if ANALYZER_CONFIG.get("security", True):
            security_issues = analyze_security(pr.diff_text)
            all_issues.extend(security_issues)

        if ANALYZER_CONFIG.get("style", True):
            style_issues = analyze_style(pr.diff_text)
            all_issues.extend(style_issues)

        if ANALYZER_CONFIG.get("performance", True):
            perf_issues = analyze_performance(pr.diff_text)
            all_issues.extend(perf_issues)

        thresholds = ANALYZER_CONFIG.get("severity_thresholds", {})
        if thresholds:
            all_issues = [
                i for i in all_issues
                if thresholds.get(i["severity"], True)
            ]

        features = _extract_features(pr)
        risk_result = risk_classifier.predict_risk(features)
        pr.risk_score = risk_result["risk_score"]

        existing = db.query(ReviewResult).filter(ReviewResult.pr_id == pr_id).first()
        if existing:
            existing.issues = all_issues
        else:
            result = ReviewResult(pr_id=pr_id, issues=all_issues)
            db.add(result)

        pr.status = "completed"
        db.commit()

        return {
            "pr_id": pr_id,
            "risk_score": risk_result["risk_score"],
            "issues_count": len(all_issues),
            "status": "completed",
        }

    except Exception as e:
        pr = db.query(PullRequest).filter(PullRequest.id == pr_id).first()
        if pr:
            pr.status = "failed"
            db.commit()
        return {"error": str(e)}
    finally:
        db.close()


@celery_app.task
def train_risk_model():
    init_db()
    db = SessionLocal()
    try:
        qty = db.query(PullRequest).count()
        if qty < 10 and not os.path.exists("models/risk_model.pkl"):
            _generate_training_data()
        else:
            X, y = _load_training_data(db)
            if len(X) >= 10:
                risk_classifier.train(X, y)
                return {"status": "trained", "samples": len(X)}
        return {"status": "no_training_needed"}
    finally:
        db.close()


def _extract_features(pr: PullRequest) -> dict:
    diff_lines = pr.diff_text.split("\n") if pr.diff_text else []
    added_lines = sum(1 for l in diff_lines if l.startswith("+") and not l.startswith("+++"))
    removed_lines = sum(1 for l in diff_lines if l.startswith("-") and not l.startswith("---"))
    files_changed = len(set(
        l for l in diff_lines if l.startswith("+++") or l.startswith("---")
    )) // 2 or 1

    complexity_delta = len([l for l in diff_lines if any(
        kw in l for kw in ["if ", "for ", "while ", "def ", "class ", "except", "try:", "elif "]
    )])

    has_test = any("test" in l.lower() for l in diff_lines if l.startswith("+"))

    import datetime
    hour = datetime.datetime.now().hour

    return {
        "lines_changed": added_lines + removed_lines,
        "files_changed": max(files_changed, 1),
        "complexity_delta": complexity_delta,
        "author_exp_days": 365,
        "time_of_day_hour": hour,
        "has_test": int(has_test),
    }


def _generate_training_data():
    np.random.seed(42)
    n = 200

    lines_changed = np.random.randint(1, 500, n)
    files_changed = np.random.randint(1, 20, n)
    complexity_delta = np.random.randint(0, 50, n)
    author_exp_days = np.random.randint(1, 1000, n)
    time_of_day_hour = np.random.randint(0, 24, n)
    has_test = np.random.randint(0, 2, n)

    X = np.column_stack([
        lines_changed, files_changed, complexity_delta,
        author_exp_days, time_of_day_hour, has_test
    ])

    risk_score_base = (
        lines_changed / 500.0 * 0.3 +
        files_changed / 20.0 * 0.2 +
        complexity_delta / 50.0 * 0.25 -
        author_exp_days / 1000.0 * 0.1 -
        has_test * 0.15
    )
    risk_score_base += np.random.normal(0, 0.1, n)
    risk_score_base = np.clip(risk_score_base, 0, 1)
    y = (risk_score_base > 0.5).astype(int)

    risk_classifier.train(X, y)


def _load_training_data(db):
    prs = db.query(PullRequest).filter(PullRequest.status == "completed").all()
    X = []
    y = []
    for pr in prs:
        result = db.query(ReviewResult).filter(ReviewResult.pr_id == pr.id).first()
        if result and result.issues:
            features = _extract_features(pr)
            X.append([features[k] for k in [
                "lines_changed", "files_changed", "complexity_delta",
                "author_exp_days", "time_of_day_hour", "has_test"
            ]])
            bug_label = 1 if pr.risk_score > 0.5 else 0
            y.append(bug_label)
    return np.array(X) if X else np.array([]), np.array(y) if y else np.array([])
