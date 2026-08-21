import json
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate

try:
    from backend.core.config import GROQ_API_KEY, DEFAULT_GROQ_MODEL, SCORING_THRESHOLDS
except ModuleNotFoundError:
    from core.config import GROQ_API_KEY, DEFAULT_GROQ_MODEL, SCORING_THRESHOLDS


def get_llm():
    return ChatGroq(
        api_key=GROQ_API_KEY,
        model=DEFAULT_GROQ_MODEL,
        temperature=0.1
    )


def calculate_tier(score: int) -> str:
    if score >= SCORING_THRESHOLDS["HOT_MIN"]:
        return "Hot"
    elif score >= SCORING_THRESHOLDS["WARM_MIN"]:
        return "Warm"
    else:
        return "Cold"


def score_lead(lead: dict, icp: dict = None) -> dict:
    """
    Scores a lead on 5 dimensions (0-20 each = 0-100 total):
    1. ICP Fit — does title + company match our target?
    2. Company Growth — hiring, expansion, funding signals?
    3. Tech Stack Match — do they use tools we complement?
    4. Intent Signals — buying intent indicators?
    5. Engagement Potential — seniority, decision-making power?
    """
    print(f"  Scoring: {lead.get('name')} @ {lead.get('company')}")

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a GTM lead scoring specialist.
Score this lead on exactly 5 dimensions, each 0-20 points.

Dimensions:
1. ICP Fit (0-20): Does their title and company match a B2B SaaS GTM target?
2. Company Growth (0-20): Any signals of growth, hiring, funding, or expansion?
3. Tech Stack Match (0-20): Do their tools suggest they need GTM automation?
4. Intent Signals (0-20): Evidence of active buying intent or pain?
5. Engagement Potential (0-20): Are they senior enough to make or influence decisions?

Respond ONLY in this exact JSON format:
{{
    "icp_fit": {{"score": 0, "reason": ""}},
    "company_growth": {{"score": 0, "reason": ""}},
    "tech_stack_match": {{"score": 0, "reason": ""}},
    "intent_signals": {{"score": 0, "reason": ""}},
    "engagement_potential": {{"score": 0, "reason": ""}},
    "total_score": 0,
    "summary_reasoning": ""
}}"""),
        ("human", """Lead name: {name}
Title: {title}
Company: {company}
Website: {website}
Tech stack: {technographics}
Intent signals: {intent_signals}
Target ICP: {icp}""")
    ])

    chain = prompt | get_llm()

    response = chain.invoke({
        "name": lead.get("name", ""),
        "title": lead.get("title", ""),
        "company": lead.get("company", ""),
        "website": lead.get("website", ""),
        "technographics": json.dumps(lead.get("technographics", [])),
        "intent_signals": json.dumps(lead.get("intent_signals", [])),
        "icp": json.dumps(icp or {"industry": "SaaS", "employee_range": "50-200"})
    })

    try:
        text = response.content.strip()
        if "```" in text:
            text = text.split("```")[1].replace("json", "").strip()
        breakdown = json.loads(text)
    except Exception as e:
        print(f"  Score parse error: {e}")
        breakdown = {
            "icp_fit": {"score": 10, "reason": "parse error fallback"},
            "company_growth": {"score": 10, "reason": "parse error fallback"},
            "tech_stack_match": {"score": 10, "reason": "parse error fallback"},
            "intent_signals": {"score": 10, "reason": "parse error fallback"},
            "engagement_potential": {"score": 10, "reason": "parse error fallback"},
            "total_score": 50,
            "summary_reasoning": "fallback score due to parse error"
        }

    total = breakdown.get("total_score", 0)
    tier = calculate_tier(total)

    print(f"  Score: {total}/100 — Tier: {tier}")

    return {
        **lead,
        "score": total,
        "score_tier": tier,
        "scoring_breakdown": breakdown
    }


if __name__ == "__main__":
    import sys
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    test_lead = {
        "name": "Crawford How",
        "title": "Sales Representative",
        "company": "Vendella",
        "email": "",
        "website": "http://www.vendella.co.nz",
        "linkedin": "",
        "technographics": ["Postgres", "AWS", "Stripe", "Salesforce"],
        "intent_signals": ["Active on LinkedIn", "Recent hiring activity in sales/ops"]
    }

    try:
        from backend.core.config import DEFAULT_ICP
    except ModuleNotFoundError:
        from core.config import DEFAULT_ICP
    result = score_lead(test_lead, DEFAULT_ICP)

    print("\n--- SCORING RESULT ---")
    print(f"Name: {result['name']}")
    print(f"Score: {result['score']}/100")
    print(f"Tier: {result['score_tier']}")
    print(f"Reasoning: {result['scoring_breakdown']['summary_reasoning']}")
    print("\nBreakdown:")
    for dim in ["icp_fit", "company_growth", "tech_stack_match", "intent_signals", "engagement_potential"]:
        d = result["scoring_breakdown"].get(dim, {})
        print(f"  {dim}: {d.get('score')}/20 — {d.get('reason')}")
