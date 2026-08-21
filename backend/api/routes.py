from fastapi import APIRouter, BackgroundTasks
from pydantic import BaseModel
import uuid

try:
    from backend.core.pipeline import run_pipeline
    from backend.core.database import get_all_leads, get_hot_leads, get_lead_by_id, update_lead_status_db
    from backend.integrations.instantly import get_campaign_stats
except ModuleNotFoundError:
    from core.pipeline import run_pipeline
    from core.database import get_all_leads, get_hot_leads, get_lead_by_id, update_lead_status_db
    from integrations.instantly import get_campaign_stats

router = APIRouter()

# in-memory job store
jobs = {}


class ICPRequest(BaseModel):
    industry: str = "SaaS"
    employee_range: str = "50-200"
    keywords: list[str] = ["sales automation", "CRM", "revenue operations"]
    max_leads: int = 3


class StatusUpdate(BaseModel):
    status: str


def run_pipeline_job(job_id: str, icp: dict, max_leads: int):
    jobs[job_id]["status"] = "running"
    try:
        result = run_pipeline(icp=icp, max_leads=max_leads)
        jobs[job_id]["status"] = "completed"
        jobs[job_id]["result"] = result
        jobs[job_id]["total_discovered"] = result.get("total_discovered", 0)
        jobs[job_id]["hot_count"] = result.get("hot_count", 0)
        jobs[job_id]["warm_count"] = result.get("warm_count", 0)
        jobs[job_id]["cold_count"] = result.get("cold_count", 0)
        jobs[job_id]["sequenced_count"] = result.get("sequenced_count", 0)
    except Exception as e:
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["error"] = str(e)


# --- Health ---
@router.get("/health")
def health():
    return {
        "status": "ok",
        "version": "2.0.0",
        "agents": ["discovery", "scoring", "research", "sequence_writer", "eval"],
        "integrations": ["hunter", "instantly", "hubspot"],
        "mcp_tools": 5
    }


# --- Pipeline ---
@router.post("/pipeline/run")
def start_pipeline(request: ICPRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())[:8]
    jobs[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "total_discovered": 0,
        "hot_count": 0,
        "warm_count": 0,
        "cold_count": 0,
        "sequenced_count": 0
    }
    icp = {
        "industry": request.industry,
        "employee_range": request.employee_range,
        "keywords": request.keywords
    }
    background_tasks.add_task(run_pipeline_job, job_id, icp, request.max_leads)
    return {"job_id": job_id, "message": "Pipeline started"}


@router.get("/pipeline/status/{job_id}")
def get_job_status(job_id: str):
    if job_id not in jobs:
        return {"error": "Job not found"}
    return jobs[job_id]


# --- Leads ---
@router.get("/leads")
def get_leads():
    return get_all_leads()


@router.get("/leads/hot")
def get_hot():
    return get_hot_leads(limit=20)


@router.get("/leads/{lead_id}")
def get_lead(lead_id: str):
    lead = get_lead_by_id(lead_id)
    if not lead:
        return {"error": "Lead not found"}
    return lead


@router.patch("/leads/{lead_id}/status")
def update_status(lead_id: str, body: StatusUpdate):
    ok = update_lead_status_db(lead_id, body.status)
    return {"success": ok, "lead_id": lead_id, "new_status": body.status}


# --- Analytics ---
@router.get("/analytics/summary")
def get_analytics():
    leads = get_all_leads()
    if not leads:
        return {
            "total_leads": 0,
            "hot": 0,
            "warm": 0,
            "cold": 0,
            "sequenced": 0,
            "success_rate": 0,
            "avg_score": 0
        }

    total = len(leads)
    hot = len([l for l in leads if l.get("score_tier") == "Hot"])
    warm = len([l for l in leads if l.get("score_tier") == "Warm"])
    cold = len([l for l in leads if l.get("score_tier") == "Cold"])
    sequenced = len([l for l in leads if l.get("status") == "sequenced_active"])
    scores = [l.get("score", 0) for l in leads if l.get("score", 0) > 0]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0

    return {
        "total_leads": total,
        "hot": hot,
        "warm": warm,
        "cold": cold,
        "sequenced": sequenced,
        "success_rate": round(sequenced / total * 100, 1) if total else 0,
        "avg_score": avg_score
    }


@router.get("/analytics/scoring")
def get_score_distribution():
    leads = get_all_leads()
    buckets = {"0-25": 0, "26-50": 0, "51-75": 0, "76-100": 0}
    for l in leads:
        score = l.get("score", 0)
        if score <= 25:
            buckets["0-25"] += 1
        elif score <= 50:
            buckets["26-50"] += 1
        elif score <= 75:
            buckets["51-75"] += 1
        else:
            buckets["76-100"] += 1
    return buckets


# --- Campaigns ---
@router.get("/campaigns/stats")
def campaign_stats():
    return get_campaign_stats()


# --- Webhooks ---
@router.post("/webhooks/instantly/reply")
async def handle_reply(payload: dict):
    """
    Instantly POSTs here when a lead replies.
    Updates lead status to REPLIED in database.
    """
    email = payload.get("email", "")
    leads = get_all_leads()
    matched = [l for l in leads if l.get("email") == email]
    if matched:
        lead_id = matched[0]["id"]
        update_lead_status_db(lead_id, "REPLIED")
        print(f"Reply received from {email} — status updated to REPLIED")
        return {"success": True, "lead_id": lead_id}
    return {"success": False, "message": "Lead not found"}
