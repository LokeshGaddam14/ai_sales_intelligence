from fastmcp import FastMCP
import json
import os
import sys

# Add backend directory to sys.path if running as standalone
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

try:
    from backend.agents.scoring_agent import score_lead as agent_score_lead
    from backend.core.database import get_hot_leads as db_get_hot_leads, get_lead_by_id, update_lead_status_db, init_db
    from backend.core.pipeline import run_pipeline as core_run_pipeline
    from backend.integrations.smartlead import get_campaign_stats as sl_get_campaign_stats
    from backend.integrations.hubspot import update_lead_status as hs_update_status
except ModuleNotFoundError:
    from agents.scoring_agent import score_lead as agent_score_lead
    from core.database import get_hot_leads as db_get_hot_leads, get_lead_by_id, update_lead_status_db, init_db
    from core.pipeline import run_pipeline as core_run_pipeline
    from integrations.smartlead import get_campaign_stats as sl_get_campaign_stats
    from integrations.hubspot import update_lead_status as hs_update_status

# Initialize MCP Server
mcp = FastMCP("SalesIntelligenceMCP")

# Ensure database tables exist
init_db()


@mcp.tool()
def run_pipeline(industry: str = "SaaS", employee_range: str = "50-200", max_leads: int = 3) -> str:
    """
    Triggers the full AI Sales Intelligence Pipeline:
    Discovers prospects, scores them (0-100), executes deep research,
    generates 3-email sequences with evals/guardrails, and pushes to Smartlead + HubSpot.
    """
    icp = {
        "industry": industry,
        "employee_range": employee_range,
        "keywords": ["sales automation", "CRM", "revenue operations"]
    }
    result = core_run_pipeline(icp=icp, max_leads=max_leads)
    return json.dumps({
        "status": result.get("status"),
        "total_discovered": result.get("total_discovered"),
        "hot_count": result.get("hot_count"),
        "warm_count": result.get("warm_count"),
        "cold_count": result.get("cold_count"),
        "sequenced_count": result.get("sequenced_count"),
        "smartlead_campaign_id": result.get("smartlead_campaign_id"),
        "leads_preview": [
            {
                "name": l.get("name"),
                "company": l.get("company"),
                "score": l.get("score"),
                "tier": l.get("score_tier"),
                "status": l.get("status")
            }
            for l in result.get("leads", [])
        ]
    }, indent=2)


@mcp.tool()
def score_lead(name: str, title: str, company: str, website: str = "", technographics: list[str] = None, intent_signals: list[str] = None) -> str:
    """
    Evaluates a single lead profile across 5 dimensions (ICP fit, Growth, Tech Stack, Intent, Engagement).
    Returns score (0-100), Tier (Hot / Warm / Cold), and structured reasoning per dimension.
    """
    lead_input = {
        "name": name,
        "title": title,
        "company": company,
        "website": website,
        "technographics": technographics or [],
        "intent_signals": intent_signals or []
    }
    scored = agent_score_lead(lead_input)
    return json.dumps({
        "name": scored.get("name"),
        "company": scored.get("company"),
        "score": scored.get("score"),
        "score_tier": scored.get("score_tier"),
        "scoring_breakdown": scored.get("scoring_breakdown"),
        "summary_reasoning": scored.get("summary_reasoning")
    }, indent=2)


@mcp.tool()
def get_hot_leads(limit: int = 10) -> str:
    """
    Fetches the highest-scoring Hot leads from the database with their generated 3-email sequences and research dossiers.
    """
    hot = db_get_hot_leads(limit=limit)
    return json.dumps(hot, indent=2)


@mcp.tool()
def get_campaign_stats(campaign_id: str = "") -> str:
    """
    Fetches outbound campaign performance stats from Smartlead (sent count, open rate %, reply rate %, bounce rate %).
    """
    stats = sl_get_campaign_stats(campaign_id or None)
    return json.dumps(stats, indent=2)


@mcp.tool()
def update_lead_status(lead_id: str, status: str) -> str:
    """
    Updates the status of a lead across both the database and HubSpot CRM (e.g. 'CONNECTED', 'REPLIED', 'UNQUALIFIED').
    """
    db_ok = update_lead_status_db(lead_id, status)
    lead_obj = get_lead_by_id(lead_id)
    hs_ok = False
    if lead_obj and lead_obj.get("contact_id"):
        hs_ok = hs_update_status(lead_obj["contact_id"], status)
    
    return json.dumps({
        "success": db_ok,
        "lead_id": lead_id,
        "new_status": status,
        "database_updated": db_ok,
        "hubspot_updated": hs_ok
    }, indent=2)


if __name__ == "__main__":
    print("Starting FastMCP Sales Intelligence Server...")
    mcp.run()
