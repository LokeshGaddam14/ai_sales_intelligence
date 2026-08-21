from fastapi import APIRouter, BackgroundTasks, HTTPException, Body
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
import json

try:
    from backend.core.pipeline import run_pipeline
    from backend.agents.scoring_agent import score_lead as agent_score_lead
    from backend.core.database import get_all_leads, get_hot_leads, get_lead_by_id, update_lead_status_db
    from backend.integrations.smartlead import get_campaign_stats, setup_reply_webhook
    from backend.integrations.hubspot import update_lead_status as hs_update_status
except ModuleNotFoundError:
    from core.pipeline import run_pipeline
    from agents.scoring_agent import score_lead as agent_score_lead
    from core.database import get_all_leads, get_hot_leads, get_lead_by_id, update_lead_status_db
    from integrations.smartlead import get_campaign_stats, setup_reply_webhook
    from integrations.hubspot import update_lead_status as hs_update_status

router = APIRouter()

# In-memory background jobs tracking
jobs: Dict[str, Dict[str, Any]] = {}


class ICPRequest(BaseModel):
    industry: str = Field(default="SaaS", description="Target industry")
    employee_range: str = Field(default="50-200", description="Target company employee size")
    keywords: List[str] = Field(default=["sales automation", "CRM", "revenue operations"])
    max_leads: int = Field(default=5, ge=1, le=20)


class SingleLeadScoreRequest(BaseModel):
    name: str
    title: str
    company: str
    website: Optional[str] = ""
    technographics: Optional[List[str]] = []
    intent_signals: Optional[List[str]] = []


class UpdateStatusRequest(BaseModel):
    status: str
    hubspot_status: Optional[str] = None


def run_pipeline_background(job_id: str, icp: dict, max_leads: int):
    jobs[job_id]["status"] = "running"
    try:
        res = run_pipeline(icp=icp, max_leads=max_leads)
        jobs[job_id]["status"] = "completed"
        jobs[job_id]["result"] = res
        jobs[job_id]["total_processed"] = res.get("total_processed", 0)
        jobs[job_id]["hot_count"] = res.get("hot_count", 0)
        jobs[job_id]["warm_count"] = res.get("warm_count", 0)
        jobs[job_id]["cold_count"] = res.get("cold_count", 0)
        jobs[job_id]["sequenced_count"] = res.get("sequenced_count", 0)
    except Exception as e:
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["error"] = str(e)


@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "system": "AI Sales Intelligence Agent",
        "version": "2.0.0",
        "agents": ["discovery", "scoring", "deep_research_graph", "sequence_writer", "eval_agent"],
        "integrations": ["smartlead", "hubspot", "apollo_apify", "hunter", "groq_llama33"],
        "mcp_enabled": True
    }


@router.post("/pipeline/run")
def trigger_pipeline(request: ICPRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())[:8]
    jobs[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "icp": request.dict(),
        "total_processed": 0,
        "result": None
    }
    background_tasks.add_task(run_pipeline_background, job_id, request.dict(), request.max_leads)
    return {"job_id": job_id, "status": "queued", "message": f"Pipeline started for ICP: {request.industry}"}


@router.get("/pipeline/status/{job_id}")
def get_job_status(job_id: str):
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return jobs[job_id]


@router.get("/leads")
def list_leads():
    return get_all_leads()


@router.get("/leads/hot")
def list_hot_leads(limit: int = 20):
    return get_hot_leads(limit=limit)


@router.get("/leads/{lead_id}")
def get_lead_detail(lead_id: str):
    lead = get_lead_by_id(lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return lead


@router.patch("/leads/{lead_id}/status")
def update_lead(lead_id: str, payload: UpdateStatusRequest):
    success = update_lead_status_db(lead_id, payload.status, payload.hubspot_status)
    if not success:
        raise HTTPException(status_code=404, detail="Lead not found or update failed")
    
    lead = get_lead_by_id(lead_id)
    if lead and lead.get("contact_id"):
        hs_update_status(lead["contact_id"], payload.hubspot_status or payload.status)
    return {"message": "Status updated successfully", "lead_id": lead_id, "status": payload.status}


@router.post("/leads/score-single")
def score_single_lead(payload: SingleLeadScoreRequest):
    scored = agent_score_lead(payload.dict())
    return scored


@router.get("/analytics/summary")
def get_analytics_summary():
    leads = get_all_leads()
    total = len(leads)
    hot = len([l for l in leads if l.get("score_tier") == "Hot"])
    warm = len([l for l in leads if l.get("score_tier") == "Warm"])
    cold = len([l for l in leads if l.get("score_tier") == "Cold"])
    sequenced = len([l for l in leads if l.get("email_sequence") and len(l.get("email_sequence", [])) > 0])
    replied = len([l for l in leads if l.get("reply_received") or l.get("status") == "replied"])

    avg_score = round(sum(l.get("score", 0) for l in leads) / total, 1) if total > 0 else 0
    avg_eval = round(sum(l.get("avg_eval_score", 0) for l in leads if l.get("avg_eval_score")) / sequenced, 1) if sequenced > 0 else 0

    return {
        "total_leads": total,
        "hot_leads": hot,
        "warm_leads": warm,
        "cold_leads": cold,
        "sequenced_leads": sequenced,
        "replies_received": replied,
        "average_lead_score": avg_score,
        "average_eval_score": avg_eval,
        "conversion_rate": round((replied / sequenced * 100), 1) if sequenced > 0 else 0.0
    }


@router.get("/analytics/scoring")
def get_scoring_distribution():
    leads = get_all_leads()
    tiers = {"Hot": 0, "Warm": 0, "Cold": 0}
    score_buckets = {"0-25": 0, "26-50": 0, "51-75": 0, "76-100": 0}
    
    for l in leads:
        tier = l.get("score_tier", "Cold")
        tiers[tier] = tiers.get(tier, 0) + 1
        s = l.get("score", 0)
        if s <= 25:
            score_buckets["0-25"] += 1
        elif s <= 50:
            score_buckets["26-50"] += 1
        elif s <= 75:
            score_buckets["51-75"] += 1
        else:
            score_buckets["76-100"] += 1

    return {
        "tier_distribution": tiers,
        "score_buckets": score_buckets
    }


@router.get("/campaigns")
def list_campaigns():
    # Return active campaign stats
    stats = get_campaign_stats()
    return [stats]


@router.get("/campaigns/{campaign_id}/stats")
def get_single_campaign_stats(campaign_id: str):
    return get_campaign_stats(campaign_id)


@router.post("/webhooks/smartlead/reply")
async def handle_smartlead_reply_webhook(payload: Dict[str, Any] = Body(...)):
    """
    Webhook triggered when a prospect replies to a Smartlead campaign email.
    1. Extracts lead email
    2. Updates status to 'REPLIED' in database
    3. Updates HubSpot CRM contact status to 'CONNECTED'
    """
    print(f"Smartlead Reply Webhook received payload: {payload}")
    email = payload.get("lead_email") or payload.get("email") or payload.get("to_email")
    if not email:
        return {"status": "ignored", "reason": "No email in payload"}

    # Update in database
    db_updated = update_lead_status_db(email, "REPLIED", hubspot_status="CONNECTED")
    
    # Update in HubSpot
    lead = get_lead_by_id(email)
    if lead and lead.get("contact_id"):
        hs_update_status(lead["contact_id"], "CONNECTED")

    print(f"Updated lead {email} -> Status: REPLIED, HubSpot: CONNECTED")
    return {"status": "success", "email": email, "updated": db_updated}
