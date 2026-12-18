"""
Lead scoring.

Five dimensions, 0-20 each. A dimension is only scored if there is real input for it:

  icp_fit               needs: title + company          (always available)
  engagement_potential  needs: title                    (always available)
  company_growth        needs: intent_signals from a real source
  tech_stack_match      needs: technographics from a real source
  intent_signals        needs: intent_signals from a real source

Dimensions with no data are marked available=False and left OUT of the total.
The total is computed here from the dimension scores, never taken from the model's own arithmetic.
If the model fails or returns bad output, a deterministic heuristic scores the lead instead and says so.
"""
import json
import logging
import re
from typing import Callable

from langchain_groq import ChatGroq

try:
    from backend.core.config import GROQ_API_KEY, DEFAULT_GROQ_MODEL, SCORING_THRESHOLDS
except ModuleNotFoundError:
    from core.config import GROQ_API_KEY, DEFAULT_GROQ_MODEL, SCORING_THRESHOLDS

log = logging.getLogger(__name__)

DIMENSIONS = {
    "icp_fit": "Does their title and company match the target ICP?",
    "company_growth": "Do the provided signals show growth, hiring, funding or expansion?",
    "tech_stack_match": "Do the provided tools suggest they need this product?",
    "intent_signals": "Do the provided signals show active buying intent or a pain?",
    "engagement_potential": "Is the title senior enough to make or influence the decision?",
}
MAX_PER_DIM = 20

LLMCall = Callable[[str, str], str]


def get_llm():
    return ChatGroq(api_key=GROQ_API_KEY, model=DEFAULT_GROQ_MODEL, temperature=0.1)


def _default_llm(system: str, user: str) -> str:
    return get_llm().invoke([("system", system), ("human", user)]).content


def calculate_tier(score: int) -> str:
    if score >= SCORING_THRESHOLDS["HOT_MIN"]:
        return "Hot"
    if score >= SCORING_THRESHOLDS["WARM_MIN"]:
        return "Warm"
    return "Cold"


def available_dimensions(lead: dict) -> list[str]:
    dims = ["icp_fit", "engagement_potential"]
    if lead.get("intent_signals"):
        dims += ["company_growth", "intent_signals"]
    if lead.get("technographics"):
        dims.append("tech_stack_match")
    return [d for d in DIMENSIONS if d in dims]


def parse_json(text: str) -> dict:
    """First JSON object in a model reply, tolerant of code fences and chatter. {} if none."""
    if not text:
        return {}
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        return {}
    try:
        data = json.loads(text[start:end + 1])
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def _clamp(value) -> int:
    try:
        return max(0, min(MAX_PER_DIM, int(round(float(value)))))
    except (TypeError, ValueError):
        return 0


def compute_total(breakdown: dict) -> int:
    """0-100, scaled over the dimensions that actually had data."""
    scored = [d for d in DIMENSIONS if breakdown.get(d, {}).get("available")]
    if not scored:
        return 0
    return round(sum(breakdown[d]["score"] for d in scored) / (MAX_PER_DIM * len(scored)) * 100)


def _seniority_points(title: str) -> int:
    t = (title or "").lower()
    if re.search(r"\b(founder|co-founder|ceo|chief|cto|cro|coo|owner|president)\b", t):
        return 20
    if re.search(r"\b(vp|vice president|head)\b", t):
        return 17
    if "director" in t:
        return 14
    if "manager" in t or "lead" in t:
        return 9
    return 4


def heuristic_lead_scoring(lead: dict, icp: dict = None) -> dict:
    """Deterministic fallback: title seniority and title/ICP overlap only. Never calls a model."""
    title = lead.get("title", "")
    wanted = [str(t).lower() for t in (icp or {}).get("titles", [])]
    t = title.lower()
    icp_points = 20 if wanted and any(w in t or t in w for w in wanted if w) else 10
    breakdown = {d: {"score": 0, "reason": "No data available", "available": False} for d in DIMENSIONS}
    breakdown["icp_fit"] = {"score": icp_points, "reason": "Title vs target titles (heuristic)", "available": True}
    breakdown["engagement_potential"] = {"score": _seniority_points(title), "reason": "Title seniority (heuristic)", "available": True}
    return breakdown


def _finish(lead: dict, breakdown: dict, scored_by: str, summary: str) -> dict:
    total = compute_total(breakdown)
    breakdown["total_score"] = total
    breakdown["summary_reasoning"] = summary
    breakdown["scored_by"] = scored_by
    breakdown["dimensions_unavailable"] = [d for d in DIMENSIONS if not breakdown[d].get("available")]
    tier = calculate_tier(total)
    log.info("Scored %s @ %s: %s/100 (%s, by %s)", lead.get("name"), lead.get("company"), total, tier, scored_by)
    return {**lead, "score": total, "score_tier": tier, "scoring_breakdown": breakdown}


def score_lead(lead: dict, icp: dict = None, llm: LLMCall = None) -> dict:
    llm = llm or _default_llm
    dims = available_dimensions(lead)

    system = (
        "You are a GTM lead scoring specialist. Score ONLY the dimensions listed below, each 0-20 integer.\n"
        "Use ONLY the facts given. If a fact is not given, do not assume it. Never invent signals.\n\n"
        + "\n".join(f"- {d}: {DIMENSIONS[d]}" for d in dims)
        + '\n\nReturn ONLY JSON: {"<dimension>": {"score": 0, "reason": ""}, ..., "summary_reasoning": ""}'
    )
    user = (
        f"Lead: {lead.get('name', '')}\nTitle: {lead.get('title', '')}\nCompany: {lead.get('company', '')}\n"
        f"Website: {lead.get('website', '')}\n"
        f"Provided tech stack: {json.dumps(lead.get('technographics') or [])}\n"
        f"Provided intent/growth signals: {json.dumps(lead.get('intent_signals') or [])}\n"
        f"Target ICP: {json.dumps(icp or {})}"
    )

    try:
        data = parse_json(llm(system, user))
    except Exception as e:  # network, rate limit, bad key
        log.warning("Scoring model call failed: %s", type(e).__name__)
        data = {}

    if not all(isinstance(data.get(d), dict) and "score" in data[d] for d in dims):
        log.warning("Model output unusable for %s; using heuristic scoring", lead.get("company"))
        return _finish(lead, heuristic_lead_scoring(lead, icp), "heuristic",
                       "Model output was unusable, so only title-based scoring was applied.")

    breakdown = {d: {"score": 0, "reason": "No data available", "available": False} for d in DIMENSIONS}
    for d in dims:
        breakdown[d] = {"score": _clamp(data[d]["score"]), "reason": str(data[d].get("reason", ""))[:300], "available": True}
    return _finish(lead, breakdown, "llm", str(data.get("summary_reasoning", ""))[:500])
