import json
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

try:
    from backend.core.config import GROQ_API_KEY, DEFAULT_GROQ_MODEL, FAST_GROQ_MODEL, GROQ_REQUEST_TIMEOUT, SCORING_THRESHOLDS, DEFAULT_ICP
except ModuleNotFoundError:
    from core.config import GROQ_API_KEY, DEFAULT_GROQ_MODEL, FAST_GROQ_MODEL, GROQ_REQUEST_TIMEOUT, SCORING_THRESHOLDS, DEFAULT_ICP


def get_llm():
    if not GROQ_API_KEY:
        return None
    try:
        return ChatGroq(api_key=GROQ_API_KEY, model=DEFAULT_GROQ_MODEL, temperature=0.2, request_timeout=GROQ_REQUEST_TIMEOUT)
    except Exception as e:
        print(f"Error initializing ChatGroq in scoring agent: {e}")
        return None


def calculate_tier(total_score: int) -> str:
    if total_score >= SCORING_THRESHOLDS.get("HOT_MIN", 75):
        return "Hot"
    elif total_score >= SCORING_THRESHOLDS.get("WARM_MIN", 50):
        return "Warm"
    else:
        return "Cold"


def heuristic_lead_scoring(lead: dict, icp: dict = None) -> dict:
    """
    Deterministic rule-based fallback if LLM is unavailable.
    """
    icp = icp or DEFAULT_ICP
    title = (lead.get("title") or "").lower()
    company = lead.get("company", "")
    technographics = lead.get("technographics", [])
    intent_signals = lead.get("intent_signals", [])

    # 1. ICP Fit (0-20)
    icp_score = 10
    if any(k in title for k in ["head of", "vp", "director", "cro", "founder", "chief"]):
        icp_score = 18
    elif any(k in title for k in ["manager", "lead", "engineer"]):
        icp_score = 14

    # 2. Company Growth Signals (0-20)
    growth_score = 12
    if any("fund" in s.lower() or "expand" in s.lower() or "hir" in s.lower() for s in intent_signals):
        growth_score = 18

    # 3. Tech Stack Match (0-20)
    tech_score = min(20, max(8, len(technographics) * 5))

    # 4. Intent Signals (0-20)
    intent_score = 10
    if any("evaluat" in s.lower() or "intent" in s.lower() or "sdr" in s.lower() for s in intent_signals):
        intent_score = 19
    elif intent_signals:
        intent_score = 15

    # 5. Engagement Potential (0-20)
    eng_score = 12
    if any(c in title for c in ["vp", "cro", "founder", "ceo", "chief", "director"]):
        eng_score = 19
    elif "manager" in title:
        eng_score = 13

    total = icp_score + growth_score + tech_score + intent_score + eng_score
    total = min(100, max(0, total))
    tier = calculate_tier(total)

    return {
        "score": total,
        "score_tier": tier,
        "scoring_breakdown": {
            "icp_fit": {"score": icp_score, "reasoning": f"Title '{lead.get('title')}' evaluated against ICP criteria."},
            "growth_signals": {"score": growth_score, "reasoning": "Detected relevant team expansion or funding velocity."},
            "tech_stack_match": {"score": tech_score, "reasoning": f"Tool stack matches modern SaaS ecosystem: {', '.join(technographics)}"},
            "intent_signals": {"score": intent_score, "reasoning": f"Observed intent signals: {'; '.join(intent_signals)}"},
            "engagement_potential": {"score": eng_score, "reasoning": f"Decision-maker level for role {lead.get('title')}."}
        },
        "summary_reasoning": f"Assigned {tier} tier ({total}/100) based on role seniority, active intent signals, and CRM/sales tooling alignment."
    }


def score_lead(lead: dict, icp: dict = None) -> dict:
    """
    Evaluates lead profile across 5 dimensions and returns 0-100 score + tier + reasoning.
    """
    icp = icp or DEFAULT_ICP
    print(f"\n=== [AGENT 2] LEAD SCORING AGENT ===")
    print(f"Evaluating: {lead.get('name')} | {lead.get('title')} @ {lead.get('company')}")

    llm = get_llm()
    if not llm:
        print("Using deterministic fallback scorer...")
        result = heuristic_lead_scoring(lead, icp)
        return {**lead, **result}

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an elite B2B Sales Lead Scoring AI.
Analyze the prospect profile against the target ICP and evaluate across exactly 5 dimensions:
1. icp_fit (0-20): Alignment with target industry, company size, and persona.
2. growth_signals (0-20): Evidence of hiring, funding, recent product launches, expansion.
3. tech_stack_match (0-20): Complementary sales/marketing/data stack tools.
4. intent_signals (0-20): Buying signals, LinkedIn discussions, pain point indicators.
5. engagement_potential (0-20): Authority, budget ownership, and responsiveness likelihood.

Total score is the sum (0-100).
Tier rules:
- 75-100: Hot
- 50-74: Warm
- 0-49: Cold

You MUST return ONLY valid, raw JSON matching this schema:
{{
    "score": 85,
    "score_tier": "Hot",
    "scoring_breakdown": {{
        "icp_fit": {{"score": 18, "reasoning": "..."}},
        "growth_signals": {{"score": 17, "reasoning": "..."}},
        "tech_stack_match": {{"score": 16, "reasoning": "..."}},
        "intent_signals": {{"score": 18, "reasoning": "..."}},
        "engagement_potential": {{"score": 16, "reasoning": "..."}}
    }},
    "summary_reasoning": "Concise 2-sentence executive summary of why this lead is Hot/Warm/Cold."
}}"""),
        ("human", """Target ICP:
{icp}

Prospect Data:
Name: {name}
Title: {title}
Company: {company}
Website: {website}
LinkedIn: {linkedin}
Technographics: {technographics}
Intent Signals: {intent_signals}
Additional Context: {context}""")
    ])

    chain = prompt | llm | StrOutputParser()

    try:
        raw_response = chain.invoke({
            "icp": json.dumps(icp),
            "name": lead.get("name", ""),
            "title": lead.get("title", ""),
            "company": lead.get("company", ""),
            "website": lead.get("website", ""),
            "linkedin": lead.get("linkedin", ""),
            "technographics": json.dumps(lead.get("technographics", [])),
            "intent_signals": json.dumps(lead.get("intent_signals", [])),
            "context": lead.get("company_summary", "")
        })

        clean_text = raw_response.strip()
        if "```" in clean_text:
            parts = clean_text.split("```")
            clean_text = parts[1]
            if clean_text.startswith("json"):
                clean_text = clean_text[4:]
            clean_text = clean_text.strip()

        scored_data = json.loads(clean_text)
        
        # Verify score math and tier consistency
        breakdown = scored_data.get("scoring_breakdown", {})
        computed_score = sum(
            int(breakdown.get(dim, {}).get("score", 0))
            for dim in ["icp_fit", "growth_signals", "tech_stack_match", "intent_signals", "engagement_potential"]
        )
        final_score = scored_data.get("score", computed_score)
        if computed_score > 0 and abs(final_score - computed_score) > 5:
            final_score = computed_score

        scored_data["score"] = min(100, max(0, final_score))
        scored_data["score_tier"] = calculate_tier(scored_data["score"])

        print(f"Scored: {scored_data['score']}/100 -> Tier: {scored_data['score_tier']}")
        return {**lead, **scored_data}

    except Exception as e:
        print(f"LLM Scoring failed ({e}), using heuristic scorer.")
        fallback = heuristic_lead_scoring(lead, icp)
        return {**lead, **fallback}


if __name__ == "__main__":
    sample = {
        "name": "Alex Mercer",
        "title": "VP of Revenue Operations",
        "company": "ScaleGrid Technologies",
        "website": "https://scalegrid.io",
        "technographics": ["HubSpot", "Salesforce", "Segment"],
        "intent_signals": ["Recently raised $15M Series A", "Actively hiring SDRs", "Posted about sales automation"]
    }
    result = score_lead(sample)
    print(json.dumps(result, indent=2))
