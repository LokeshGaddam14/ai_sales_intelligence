"""
Three-agent research graph (LangGraph).

    company_research --(ok)--> person_research --> synthesizer --> END
          |
          +--(website unreachable or model output unusable)--> END   (research_ok = False)

Rules every agent follows:
  - Use only what the website text actually says. Empty beats invented.
  - No fallback text. If a model reply cannot be parsed, the step reports failure and the
    pipeline marks the lead "research_failed" instead of writing emails from made-up context.
"""
import logging
import sys
from typing import Any, Dict, TypedDict

from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langgraph.graph import END, StateGraph

try:
    from backend.agents.scoring_agent import parse_json
    from backend.core.config import DEFAULT_GROQ_MODEL, GROQ_API_KEY
    from backend.core.scraper import scrape_website
except ModuleNotFoundError:
    from agents.scoring_agent import parse_json
    from core.config import DEFAULT_GROQ_MODEL, GROQ_API_KEY
    from core.scraper import scrape_website

log = logging.getLogger(__name__)


def get_llm():
    return ChatGroq(api_key=GROQ_API_KEY, model=DEFAULT_GROQ_MODEL, temperature=0.2)


class ResearchState(TypedDict):
    lead: Dict[str, Any]
    company_intel: Dict[str, Any]
    person_intel: Dict[str, Any]
    synthesized_report: Dict[str, Any]
    error: str


GROUNDING = (
    "Use ONLY information stated in the provided text. If something is not stated, leave it empty. "
    "Never invent statistics, customers, funding, results or quotes."
)


def _run(system: str, human: str, **values) -> dict:
    prompt = ChatPromptTemplate.from_messages([("system", system), ("human", human)])
    response = (prompt | get_llm()).invoke(values)
    return parse_json(getattr(response, "content", str(response)))


# --- Agent 1: Company Researcher ---
def company_research_node(state: ResearchState) -> ResearchState:
    lead = state["lead"]
    company, website = lead.get("company", ""), lead.get("website", "")
    log.info("[Research 1/3] Company researcher: %s", company)

    website_text = scrape_website(website)
    if not website_text:
        return {**state, "company_intel": {}, "error": "website_unreachable"}

    intel = _run(
        f"""You are Agent 1: Company Intelligence Specialist. Extract GTM facts from the website text.
{GROUNDING}

Respond ONLY with JSON:
{{{{"company_summary": "", "target_customer": "", "pain_points": [], "tech_stack": [], "growth_signals": []}}}}""",
        "Company: {company}\nWebsite content: {content}",
        company=company, content=website_text,
    )
    if not intel.get("company_summary"):
        return {**state, "company_intel": {}, "error": "company_intel_unusable"}
    return {**state, "company_intel": intel}


# --- Agent 2: Person Researcher ---
def person_research_node(state: ResearchState) -> ResearchState:
    lead = state["lead"]
    intel = state.get("company_intel", {})
    log.info("[Research 2/3] Person researcher: %s", lead.get("name"))

    person = _run(
        """You are Agent 2: Person Intelligence Specialist. From the person's title and the company facts,
infer what this role usually cares about. These are HYPOTHESES about a role, not facts about the individual.
Do not claim anything about the person's career, posts, or opinions.

Respond ONLY with JSON:
{{"likely_priorities": [], "likely_challenges": [], "what_resonates": "", "what_to_avoid": "", "best_angle": ""}}""",
        "Person: {name}\nTitle: {title}\nCompany: {company}\nCompany summary: {summary}\nCompany pain points: {pains}",
        name=lead.get("name", ""), title=lead.get("title", ""), company=lead.get("company", ""),
        summary=intel.get("company_summary", ""), pains=str(intel.get("pain_points", [])),
    )
    # Non-fatal: the synthesizer can still work from company facts alone.
    return {**state, "person_intel": person}


# --- Agent 3: Synthesizer ---
def synthesizer_node(state: ResearchState) -> ResearchState:
    lead = state["lead"]
    log.info("[Research 3/3] Synthesizer")

    report = _run(
        f"""You are Agent 3: GTM Intelligence Synthesizer. Combine company facts and role hypotheses into one outreach brief.
{GROUNDING}
The personalization_hook must point to a specific detail from the company intel, not a compliment.
Do NOT include any proof point, statistic or customer claim.

Respond ONLY with JSON:
{{{{"personalization_hook": "", "primary_pain_point": "", "recommended_angle": "", "email_tone": "", "key_insight": ""}}}}""",
        "Lead: {name}, {title} at {company}\nCompany intel: {company_intel}\nPerson hypotheses: {person_intel}",
        name=lead.get("name", ""), title=lead.get("title", ""), company=lead.get("company", ""),
        company_intel=str(state.get("company_intel", {})), person_intel=str(state.get("person_intel", {})),
    )
    if not report.get("personalization_hook"):
        return {**state, "synthesized_report": {}, "error": "synthesis_unusable"}
    return {**state, "synthesized_report": report}


def route_after_company(state: ResearchState) -> str:
    return END if state.get("error") else "person_research"


def build_research_graph():
    graph = StateGraph(ResearchState)
    graph.add_node("company_research", company_research_node)
    graph.add_node("person_research", person_research_node)
    graph.add_node("synthesizer", synthesizer_node)
    graph.set_entry_point("company_research")
    graph.add_conditional_edges("company_research", route_after_company,
                                {"person_research": "person_research", END: END})
    graph.add_edge("person_research", "synthesizer")
    graph.add_edge("synthesizer", END)
    return graph.compile()


def research_lead(lead: dict) -> dict:
    result = build_research_graph().invoke({
        "lead": lead, "company_intel": {}, "person_intel": {}, "synthesized_report": {}, "error": "",
    })
    ok = bool(result["synthesized_report"]) and not result["error"]
    return {
        **lead,
        "company_intel": result["company_intel"],
        "person_intel": result["person_intel"],
        "synthesized_report": result["synthesized_report"],
        "research_ok": ok,
        "research_error": result["error"],
    }
