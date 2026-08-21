import json
import sys
from typing import TypedDict, Dict, Any
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate

try:
    from backend.core.scraper import scrape_website
    from backend.core.config import GROQ_API_KEY, DEFAULT_GROQ_MODEL
except ModuleNotFoundError:
    from core.scraper import scrape_website
    from core.config import GROQ_API_KEY, DEFAULT_GROQ_MODEL


def get_llm():
    return ChatGroq(
        api_key=GROQ_API_KEY,
        model=DEFAULT_GROQ_MODEL,
        temperature=0.2
    )


# --- State ---
class ResearchState(TypedDict):
    lead: Dict[str, Any]
    company_intel: Dict[str, Any]
    person_intel: Dict[str, Any]
    synthesized_report: Dict[str, Any]
    error: str


# --- Agent 1: Company Researcher ---
def company_research_node(state: ResearchState) -> ResearchState:
    lead = state["lead"]
    company = lead.get("company", "")
    website = lead.get("website", "")

    print(f"\n  [Research Agent 1/3] Company Researcher — {company}")

    website_text = scrape_website(website)
    if not website_text:
        website_text = f"{company} is a technology company."

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are Agent 1: Company Intelligence Specialist.
Analyze the website content and extract key GTM intelligence.

Respond ONLY in this exact JSON format:
{{
    "company_summary": "",
    "target_customer": "",
    "pain_points": ["", "", ""],
    "tech_stack": [],
    "growth_signals": []
}}"""),
        ("human", "Company: {company}\nWebsite content: {content}")
    ])

    chain = prompt | get_llm()
    response = chain.invoke({
        "company": company,
        "content": website_text
    })

    try:
        text = response.content.strip()
        if "```" in text:
            text = text.split("```")[1].replace("json", "").strip()
        company_intel = json.loads(text)
    except Exception as e:
        print(f"  Company intel parse error: {e}")
        company_intel = {
            "company_summary": f"{company} is a technology company.",
            "target_customer": "B2B organizations",
            "pain_points": ["Scaling revenue operations", "Lead quality", "Pipeline visibility"],
            "tech_stack": lead.get("technographics", []),
            "growth_signals": lead.get("intent_signals", [])
        }

    print(f"  Agent 1 done — extracted {len(company_intel.get('pain_points', []))} pain points")
    return {**state, "company_intel": company_intel}


# --- Agent 2: Person Researcher ---
def person_research_node(state: ResearchState) -> ResearchState:
    lead = state["lead"]
    name = lead.get("name", "")
    title = lead.get("title", "")
    company = lead.get("company", "")
    company_intel = state.get("company_intel", {})

    print(f"  [Research Agent 2/3] Person Researcher — {name}")

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are Agent 2: Person Intelligence Specialist.
Based on the person's role and company context, infer their likely priorities,
challenges, and what kind of outreach would resonate with them.

Respond ONLY in this exact JSON format:
{{
    "likely_priorities": ["", "", ""],
    "likely_challenges": ["", ""],
    "what_resonates": "",
    "what_to_avoid": "",
    "best_angle": ""
}}"""),
        ("human", """Person: {name}
Title: {title}
Company: {company}
Company summary: {company_summary}
Company pain points: {pain_points}""")
    ])

    chain = prompt | get_llm()
    response = chain.invoke({
        "name": name,
        "title": title,
        "company": company,
        "company_summary": company_intel.get("company_summary", ""),
        "pain_points": json.dumps(company_intel.get("pain_points", []))
    })

    try:
        text = response.content.strip()
        if "```" in text:
            text = text.split("```")[1].replace("json", "").strip()
        person_intel = json.loads(text)
    except Exception as e:
        print(f"  Person intel parse error: {e}")
        person_intel = {
            "likely_priorities": ["Hitting quota", "Streamlining prospecting", "Better leads"],
            "likely_challenges": ["Manual research taking too long", "Low reply rates"],
            "what_resonates": "Time savings and pipeline impact",
            "what_to_avoid": "Technical jargon and long emails",
            "best_angle": "Show them a faster path to qualified meetings"
        }

    print(f"  Agent 2 done — best angle: {person_intel.get('best_angle', '')[:60]}")
    return {**state, "person_intel": person_intel}


# --- Agent 3: Synthesizer ---
def synthesizer_node(state: ResearchState) -> ResearchState:
    lead = state["lead"]
    company_intel = state.get("company_intel", {})
    person_intel = state.get("person_intel", {})

    print(f"  [Research Agent 3/3] Synthesizer — building intel report")

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are Agent 3: GTM Intelligence Synthesizer.
Combine company and person research into one actionable outreach brief.

Respond ONLY in this exact JSON format:
{{
    "personalization_hook": "",
    "primary_pain_point": "",
    "resonance_proof_point": "",
    "recommended_angle": "",
    "email_tone": "",
    "key_insight": ""
}}"""),
        ("human", """Lead: {name} — {title} @ {company}
Company intel: {company_intel}
Person intel: {person_intel}""")
    ])

    chain = prompt | get_llm()
    response = chain.invoke({
        "name": lead.get("name", ""),
        "title": lead.get("title", ""),
        "company": lead.get("company", ""),
        "company_intel": json.dumps(company_intel),
        "person_intel": json.dumps(person_intel)
    })

    try:
        text = response.content.strip()
        if "```" in text:
            text = text.split("```")[1].replace("json", "").strip()
        synthesized = json.loads(text)
    except Exception as e:
        print(f"  Synthesizer parse error: {e}")
        synthesized = {
            "personalization_hook": f"{lead.get('company')} seems to be scaling their sales ops",
            "primary_pain_point": "Manual prospecting taking too much time",
            "resonance_proof_point": "Teams like yours cut research time by 80% with AI automation",
            "recommended_angle": "Lead with time savings, follow with pipeline impact",
            "email_tone": "Direct and peer-level",
            "key_insight": "They are growing but likely doing things manually"
        }

    print(f"  Agent 3 done — hook: {synthesized.get('personalization_hook', '')[:60]}")
    return {**state, "synthesized_report": synthesized}


# --- Build LangGraph ---
def build_research_graph():
    graph = StateGraph(ResearchState)

    graph.add_node("company_research", company_research_node)
    graph.add_node("person_research", person_research_node)
    graph.add_node("synthesizer", synthesizer_node)

    graph.set_entry_point("company_research")
    graph.add_edge("company_research", "person_research")
    graph.add_edge("person_research", "synthesizer")
    graph.add_edge("synthesizer", END)

    return graph.compile()


def research_lead(lead: dict) -> dict:
    graph = build_research_graph()

    initial_state = {
        "lead": lead,
        "company_intel": {},
        "person_intel": {},
        "synthesized_report": {},
        "error": ""
    }

    result = graph.invoke(initial_state)

    return {
        **lead,
        "company_intel": result["company_intel"],
        "person_intel": result["person_intel"],
        "synthesized_report": result["synthesized_report"]
    }


if __name__ == "__main__":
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
        "intent_signals": ["Active on LinkedIn", "Recent hiring activity in sales/ops"],
        "score": 53,
        "score_tier": "Warm"
    }

    result = research_lead(test_lead)

    print("\n--- RESEARCH REPORT ---")
    print(f"Personalization Hook: {result['synthesized_report'].get('personalization_hook')}")
    print(f"Primary Pain Point: {result['synthesized_report'].get('primary_pain_point')}")
    print(f"Recommended Angle: {result['synthesized_report'].get('recommended_angle')}")
    print(f"Key Insight: {result['synthesized_report'].get('key_insight')}")
