from fastmcp import FastMCP
import json
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

try:
    from backend.agents.scoring_agent import score_lead as agent_score_lead
    from backend.core.database import get_hot_leads, get_lead_by_id, update_lead_status_db, init_db, get_all_leads
    from backend.core.pipeline import run_pipeline as core_run_pipeline
    from backend.integrations.instantly import get_campaign_stats
    from backend.integrations.hubspot import update_lead_status
except ModuleNotFoundError:
    from agents.scoring_agent import score_lead as agent_score_lead
    from core.database import get_hot_leads, get_lead_by_id, update_lead_status_db, init_db, get_all_leads
    from core.pipeline import run_pipeline as core_run_pipeline
    from integrations.instantly import get_campaign_stats
    from integrations.hubspot import update_lead_status

mcp = FastMCP("SalesIntelligenceMCP")
init_db()


@mcp.tool()
def run_pipeline(
    industry: str = "SaaS",
    employee_range: str = "50-200",
    max_leads: int = 3
) -> str:
    """
    Triggers the full AI Sales Intelligence Pipeline.
    Discovers leads, scores them 0-100, runs 3-agent deep research,
    generates 3-email sequences with evals, pushes to Instantly and HubSpot.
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
        "instantly_campaign_id": result.get("instantly_campaign_id"),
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
def score_lead(
    name: str,
    title: str,
    company: str,
    website: str = "",
    technographics: list[str] = None,
    intent_signals: list[str] = None
) -> str:
    """
    Scores a single lead across 5 dimensions — ICP fit, company growth,
    tech stack match, intent signals, engagement potential.
    Returns score 0-100, tier (Hot/Warm/Cold), and reasoning per dimension.
    """
    lead = {
        "name": name,
        "title": title,
        "company": company,
        "website": website,
        "technographics": technographics or [],
        "intent_signals": intent_signals or []
    }
    result = agent_score_lead(lead)
    return json.dumps({
        "name": result.get("name"),
        "company": result.get("company"),
        "score": result.get("score"),
        "score_tier": result.get("score_tier"),
        "scoring_breakdown": result.get("scoring_breakdown"),
    }, indent=2)


@mcp.tool()
def get_hot_leads_tool(limit: int = 10) -> str:
    """
    Fetches the top Hot leads from the database with their
    3-email sequences and research reports.
    """
    leads = get_hot_leads(limit=limit)
    return json.dumps(leads, indent=2, default=str)


@mcp.tool()
def get_campaign_stats_tool(campaign_id: str = "") -> str:
    """
    Fetches outbound campaign performance from Instantly —
    sent count, open rate, reply rate, bounce rate.
    """
    stats = get_campaign_stats(campaign_id or None)
    return json.dumps(stats, indent=2)


@mcp.tool()
def update_lead_status_tool(lead_id: str, status: str) -> str:
    """
    Updates lead status in both the database and HubSpot CRM.
    Valid statuses: NEW, CONNECTED, REPLIED, UNQUALIFIED, BAD_TIMING
    """
    db_ok = update_lead_status_db(lead_id, status)
    lead = get_lead_by_id(lead_id)
    hs_ok = False
    if lead and lead.get("contact_id"):
        hs_ok = update_lead_status(lead["contact_id"], status)
    return json.dumps({
        "success": db_ok,
        "lead_id": lead_id,
        "new_status": status,
        "database_updated": db_ok,
        "hubspot_updated": hs_ok
    }, indent=2)


if __name__ == "__main__":
    print("Starting SalesIntelligence MCP Server...", flush=True)
    print("5 tools available:", flush=True)
    print("  - run_pipeline", flush=True)
    print("  - score_lead", flush=True)
    print("  - get_hot_leads_tool", flush=True)
    print("  - get_campaign_stats_tool", flush=True)
    print("  - update_lead_status_tool", flush=True)
    mcp.run()
