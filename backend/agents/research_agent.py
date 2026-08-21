import json
import time
from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

try:
    from backend.core.scraper import scrape_website
    from backend.core.config import GROQ_API_KEY, DEFAULT_GROQ_MODEL, FAST_GROQ_MODEL, GROQ_REQUEST_TIMEOUT
except ModuleNotFoundError:
    from core.scraper import scrape_website
    from core.config import GROQ_API_KEY, DEFAULT_GROQ_MODEL, FAST_GROQ_MODEL, GROQ_REQUEST_TIMEOUT


def get_llm():
    if not GROQ_API_KEY:
        return None
    try:
        return ChatGroq(api_key=GROQ_API_KEY, model=DEFAULT_GROQ_MODEL, temperature=0.2, request_timeout=GROQ_REQUEST_TIMEOUT)
    except Exception as e:
        print(f"Error initializing ChatGroq in research agent: {e}")
        return None


# --- State Definition for Multi-Agent Graph ---
class ResearchState(TypedDict):
    lead: Dict[str, Any]
    website_raw_text: str
    company_intel: Dict[str, Any]
    person_intel: Dict[str, Any]
    synthesized_report: Dict[str, Any]
    full_report_text: str
    error: str


# --- Agent 1: Company Researcher Node ---
def company_research_node(state: ResearchState) -> ResearchState:
    lead = state.get("lead", {})
    website = lead.get("website", "")
    company = lead.get("company", "Target Company")
    
    print(f"\n  [Deep Research 1/3] Company Researcher analyzing: {company} ({website})")
    
    # 1. Scrape website content
    raw_text = scrape_website(website)
    if not raw_text:
        raw_text = f"{company} is a high-growth technology company focusing on {lead.get('title', 'enterprise software')}."
    
    llm = None if lead.get("disable_llm") else get_llm()
    if not llm:
        fallback_company = {
            "company_summary": f"{company} delivers enterprise software solutions.",
            "target_customer": "Mid-market & enterprise B2B organizations",
            "pain_points": [
                f"Scaling outbound revenue operations without ballooning headcount at {company}",
                "Pipeline visibility and CRM data fragmentation",
                "Repetitive SDR prospecting bottlenecks"
            ],
            "tech_stack": lead.get("technographics", ["Salesforce", "PostgreSQL", "AWS"]),
            "growth_signals": lead.get("intent_signals", ["Active hiring in GTM team"])
        }
        return {**state, "website_raw_text": raw_text, "company_intel": fallback_company}

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are Agent 1: Company Intelligence Specialist.
Scrape and analyze the company website context to extract:
1. company_summary: What the company does in 1 clear, punchy sentence.
2. target_customer: Who they sell to.
3. pain_points: Top 3 likely growth, sales, operations, or pipeline challenges they face right now.
4. tech_stack: Key tools, frameworks, and infrastructure they rely on.
5. growth_signals: Hiring, expansion, market positioning, or funding indicators.

Respond ONLY with valid JSON:
{{
    "company_summary": "...",
    "target_customer": "...",
    "pain_points": ["...", "...", "..."],
    "tech_stack": ["..."],
    "growth_signals": ["..."]
}}"""),
        ("human", "Company: {company}\nWebsite: {website}\nWebsite Scraped Context:\n{context}")
    ])

    chain = prompt | llm | StrOutputParser()
    try:
        res = chain.invoke({"company": company, "website": website, "context": raw_text[:2500]})
        text = res.strip()
        if "```" in text:
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
            text = text.strip()
        company_intel = json.loads(text)
    except Exception as e:
        print(f"Company Researcher parse error: {e}")
        company_intel = {
            "company_summary": f"{company} builds innovative solutions in the modern tech ecosystem.",
            "target_customer": "B2B growth teams",
            "pain_points": [f"Scaling revenue operations at {company}", "Sales data enrichment hurdles"],
            "tech_stack": lead.get("technographics", []),
            "growth_signals": lead.get("intent_signals", [])
        }

    return {**state, "website_raw_text": raw_text, "company_intel": company_intel}


# --- Agent 2: Person Researcher Node ---
def person_research_node(state: ResearchState) -> ResearchState:
    lead = state.get("lead", {})
    name = lead.get("name", "Prospect")
    title = lead.get("title", "Executive")
    company = lead.get("company", "")
    linkedin = lead.get("linkedin", "")
    company_intel = state.get("company_intel", {})

    print(f"  [Deep Research 2/3] Person Researcher profiling: {name} ({title})")

    llm = None if lead.get("disable_llm") else get_llm()
    if not llm:
        fallback_person = {
            "role_focus": f"Leads strategic initiatives in {title} at {company}",
            "core_priorities": ["Pipeline velocity", "Team quota attainment", "Process automation"],
            "communication_style": "Direct, metric-driven, appreciates concise ROI points",
            "recent_context": f"Active in {company}'s current expansion and GTM strategy"
        }
        return {**state, "person_intel": fallback_person}

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are Agent 2: Prospect Persona & Psychology Specialist.
Analyze the executive persona, role seniority, and company backdrop to uncover:
1. role_focus: Their exact operational mandate and what they are measured on.
2. core_priorities: 3 high-stakes objectives on their desk right now.
3. communication_style: How an executive in this role prefers to be approached (e.g. data-backed, zero fluff, pattern interrupt).
4. recent_context: Key insights regarding their role tenure or leadership context.

Respond ONLY with valid JSON:
{{
    "role_focus": "...",
    "core_priorities": ["...", "...", "..."],
    "communication_style": "...",
    "recent_context": "..."
}}"""),
        ("human", "Prospect: {name}\nTitle: {title}\nCompany: {company}\nLinkedIn: {linkedin}\nCompany Summary: {summary}")
    ])

    chain = prompt | llm | StrOutputParser()
    try:
        res = chain.invoke({
            "name": name,
            "title": title,
            "company": company,
            "linkedin": linkedin,
            "summary": company_intel.get("company_summary", "")
        })
        text = res.strip()
        if "```" in text:
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
            text = text.strip()
        person_intel = json.loads(text)
    except Exception as e:
        print(f"Person Researcher parse error: {e}")
        person_intel = {
            "role_focus": f"Drives key outcomes as {title} at {company}.",
            "core_priorities": ["Revenue efficiency", "Operational scaling"],
            "communication_style": "Direct, executive brevity",
            "recent_context": f"Spearheading {company}'s expansion"
        }

    return {**state, "person_intel": person_intel}


# --- Agent 3: Synthesizer Node ---
def synthesizer_node(state: ResearchState) -> ResearchState:
    lead = state.get("lead", {})
    name = lead.get("name", "Prospect")
    company = lead.get("company", "Company")
    company_intel = state.get("company_intel", {})
    person_intel = state.get("person_intel", {})

    print(f"  [Deep Research 3/3] Synthesizer assembling unified GTM dossier for: {name} @ {company}")

    llm = None if lead.get("disable_llm") else get_llm()
    if not llm:
        fallback_synth = {
            "primary_angle": f"Helping {company} automate outbound prospecting and CRM enrichment with zero extra headcount.",
            "resonance_proof_point": f"Case study demonstrating 4.2x higher conversion with AI-scored outbound sequences.",
            "what_not_to_say": "Avoid generic 'touching base' phrases or lengthy feature brochures.",
            "hooks": {
                "email_1_pattern_interrupt": f"Noticed {company}'s recent growth signals and your focus as {lead.get('title')}.",
                "email_2_value_proof": "How a peer B2B SaaS reduced outbound CAC by 38% using automated lead scoring.",
                "email_3_breakup": "Respecting your schedule—closing the loop if outbound automation isn't top of mind."
            }
        }
        report_text = f"""### AI SALES INTELLIGENCE BRIEFING: {name} ({company})
**Role:** {lead.get('title')}
**Company Mandate:** {company_intel.get('company_summary')}
**Best Approach Angle:** {fallback_synth['primary_angle']}
**Proof Point:** {fallback_synth['resonance_proof_point']}
**Guardrail (What NOT to say):** {fallback_synth['what_not_to_say']}"""
        return {**state, "synthesized_report": fallback_synth, "full_report_text": report_text}

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are Agent 3: Master GTM Synthesizer.
Combine Company Intelligence and Prospect Psychology into an actionable sales brief:
1. primary_angle: The single most compelling hook/value proposition for this prospect.
2. resonance_proof_point: A specific, credible metric/result (e.g. 'How [peer company] lifted pipeline 3.4x').
3. what_not_to_say: Pitfalls to avoid based on their seniority and industry jargon.
4. hooks: Tailored hooks for a 3-step sequence:
   - email_1_pattern_interrupt: Specific, non-pitchy observation (max 20 words).
   - email_2_value_proof: Relevant outcome/case study hook.
   - email_3_breakup: Graceful closing trigger.

Respond ONLY with valid JSON:
{{
    "primary_angle": "...",
    "resonance_proof_point": "...",
    "what_not_to_say": "...",
    "hooks": {{
        "email_1_pattern_interrupt": "...",
        "email_2_value_proof": "...",
        "email_3_breakup": "..."
    }}
}}"""),
        ("human", """Lead: {name}, {title} @ {company}
Company Intel:
{company_intel}

Person Intel:
{person_intel}""")
    ])

    chain = prompt | llm | StrOutputParser()
    try:
        res = chain.invoke({
            "name": name,
            "title": lead.get("title", ""),
            "company": company,
            "company_intel": json.dumps(company_intel),
            "person_intel": json.dumps(person_intel)
        })
        text = res.strip()
        if "```" in text:
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
            text = text.strip()
        synthesized_report = json.loads(text)
    except Exception as e:
        print(f"Synthesizer parse error: {e}")
        synthesized_report = {
            "primary_angle": f"Automating pipeline generation for {company}.",
            "resonance_proof_point": "3.5x lift in meeting booked rate.",
            "what_not_to_say": "Generic pitches.",
            "hooks": {
                "email_1_pattern_interrupt": f"Saw {company}'s current growth in {lead.get('title')}.",
                "email_2_value_proof": "Sharing our B2B pipeline benchmark.",
                "email_3_breakup": "Last note from my end."
            }
        }

    full_report_text = f"""# SALES INTEL REPORT: {name} @ {company}
**Target Role:** {lead.get('title')} | **Website:** {lead.get('website')}

### 1. Company Overview
- **Summary:** {company_intel.get('company_summary', 'N/A')}
- **Target Customer:** {company_intel.get('target_customer', 'N/A')}
- **Identified Pain Points:** {', '.join(company_intel.get('pain_points', []))}
- **Tech Stack:** {', '.join(company_intel.get('tech_stack', []))}
- **Growth Signals:** {', '.join(company_intel.get('growth_signals', []))}

### 2. Prospect Persona & Psychology
- **Role Focus:** {person_intel.get('role_focus', 'N/A')}
- **Priorities:** {', '.join(person_intel.get('core_priorities', []))}
- **Communication Style:** {person_intel.get('communication_style', 'N/A')}

### 3. Outreach Strategy & Angles
- **Primary Angle:** {synthesized_report.get('primary_angle', 'N/A')}
- **Resonance Proof Point:** {synthesized_report.get('resonance_proof_point', 'N/A')}
- **Guardrails (What NOT to say):** {synthesized_report.get('what_not_to_say', 'N/A')}
- **Email 1 Hook:** {synthesized_report.get('hooks', {}).get('email_1_pattern_interrupt', 'N/A')}
- **Email 2 Hook:** {synthesized_report.get('hooks', {}).get('email_2_value_proof', 'N/A')}
- **Email 3 Hook:** {synthesized_report.get('hooks', {}).get('email_3_breakup', 'N/A')}
"""

    return {**state, "synthesized_report": synthesized_report, "full_report_text": full_report_text}


# --- Build LangGraph StateGraph ---
def build_research_graph():
    workflow = StateGraph(ResearchState)
    workflow.add_node("company_research", company_research_node)
    workflow.add_node("person_research", person_research_node)
    workflow.add_node("synthesizer", synthesizer_node)

    workflow.set_entry_point("company_research")
    workflow.add_edge("company_research", "person_research")
    workflow.add_edge("person_research", "synthesizer")
    workflow.add_edge("synthesizer", END)

    return workflow.compile()


def research_lead(lead: dict) -> dict:
    """
    Executes the 3-agent deep research LangGraph pipeline on a lead.
    """
    graph = build_research_graph()
    initial_state = {
        "lead": lead,
        "website_raw_text": "",
        "company_intel": {},
        "person_intel": {},
        "synthesized_report": {},
        "full_report_text": "",
        "error": ""
    }
    
    start_time = time.time()
    result = graph.invoke(initial_state)
    duration = round(time.time() - start_time, 2)
    print(f"  [Deep Research Complete] Graph executed in {duration}s")

    company_intel = result.get("company_intel", {})
    synthesized = result.get("synthesized_report", {})
    hooks = synthesized.get("hooks", {})

    return {
        **lead,
        "company_summary": company_intel.get("company_summary", ""),
        "target_customer": company_intel.get("target_customer", ""),
        "pain_points": company_intel.get("pain_points", []),
        "tech_stack": company_intel.get("tech_stack", []),
        "growth_signals": company_intel.get("growth_signals", []),
        "person_research": result.get("person_intel", {}),
        "research_report": result.get("full_report_text", ""),
        "personalization_hook": hooks.get("email_1_pattern_interrupt", synthesized.get("primary_angle", "")),
        "synthesized_report": synthesized
    }


if __name__ == "__main__":
    sample_lead = {
        "name": "Sarah Jenkins",
        "title": "VP of Revenue Operations",
        "company": "Veloce Cloud",
        "website": "https://velocecloud.io",
        "linkedin": "https://linkedin.com/in/sarah-jenkins"
    }
    res = research_lead(sample_lead)
    print("\n--- INTEL REPORT ---")
    print(res.get("research_report"))
