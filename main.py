import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Quota Gate Checker", version="1.0.0")

# =========================
# Models
# =========================

class QuotaCheckIn(BaseModel):
    promql: str
    threshold_ratio: float = 0.9

class QuotaCheckOut(BaseModel):
    allowed: bool
    usage_ratio: float
    wait_suggest_seconds: int
    reason: str

# =========================
# Lazy init helpers
# =========================

def _get_prometheus_session():
    """
    Lazy init Google auth ONLY when really needed.
    """
    import google.auth
    from google.auth.transport.requests import AuthorizedSession

    credentials, _ = google.auth.default(
        scopes=["https://www.googleapis.com/auth/monitoring.read"]
    )
    return AuthorizedSession(credentials)

def query_promql(project_id: str, promql: str) -> dict:
    session = _get_prometheus_session()

    url = (
        f"https://monitoring.googleapis.com/v1/projects/"
        f"{project_id}/location/global/prometheus/api/v1/query"
    )

    resp = session.get(url, params={"query": promql}, timeout=10)
    if resp.status_code != 200:
        raise HTTPException(
            status_code=500,
            detail=f"PromQL query failed: {resp.status_code} {resp.text}",
        )
    return resp.json()

def extract_usage_ratio(prom_resp: dict) -> float:
    try:
        results = prom_resp["data"]["result"]
        if not results:
            return 0.0
        return max(float(item["value"][1]) for item in results)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# =========================
# API
# =========================

@app.post("/", response_model=QuotaCheckOut)
def check_quota(body: QuotaCheckIn):
    # -------- MOCK MODE --------
    mock_mode = os.environ.get("MOCK_MODE", "false").lower() == "true"
    if mock_mode:
        mock_exceeded = os.environ.get("MOCK_QUOTA_EXCEEDED", "false").lower() == "true"
        usage_ratio = 0.95 if mock_exceeded else 0.3
        return QuotaCheckOut(
            allowed=not mock_exceeded,
            usage_ratio=usage_ratio,
            wait_suggest_seconds=60 if mock_exceeded else 0,
            reason="mock",
        )

    # -------- REAL MODE --------
    project_id = os.environ.get("METRICS_PROJECT_ID")
    if not project_id:
        raise HTTPException(status_code=500, detail="Missing METRICS_PROJECT_ID")

    prom_resp = query_promql(project_id, body.promql)
    usage_ratio = extract_usage_ratio(prom_resp)

    allowed = usage_ratio <= body.threshold_ratio
    return QuotaCheckOut(
        allowed=allowed,
        usage_ratio=usage_ratio,
        wait_suggest_seconds=0 if allowed else 60,
        reason="ok" if allowed else "quota too high",
    )

@app.get("/healthz")
def healthz():
    return {"ok": True}


# from fastapi import FastAPI

# app = FastAPI()

# @app.get("/")
# def root():
#     return {"hello": "world"}

# @app.get("/healthz")
# def healthz():
#     return {"ok": True}

