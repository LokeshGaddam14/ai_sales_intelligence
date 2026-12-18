import json

from backend.agents import research_agent as ra
from tests.helpers import fake_chat_model

LEAD = {"name": "Sam Lee", "title": "Founder", "company": "Acme", "website": "https://acme.com"}
COMPANY = json.dumps({"company_summary": "Acme matches invoices", "target_customer": "SMBs",
                      "pain_points": ["manual matching"], "tech_stack": [], "growth_signals": []})
PERSON = json.dumps({"likely_priorities": ["speed"], "likely_challenges": [], "what_resonates": "",
                     "what_to_avoid": "", "best_angle": "time saved"})
SYNTH = json.dumps({"personalization_hook": "Acme matches invoices automatically", "primary_pain_point": "manual matching",
                    "recommended_angle": "time", "email_tone": "direct", "key_insight": "x"})


def wire(monkeypatch, replies, scraped="Acme matches invoices for small teams.", calls=None):
    monkeypatch.setattr(ra, "scrape_website", lambda url: scraped)
    monkeypatch.setattr(ra, "get_llm", lambda: fake_chat_model(replies, calls))


def test_happy_path_runs_all_three_agents(monkeypatch):
    calls = []
    wire(monkeypatch, {"Agent 1": COMPANY, "Agent 2": PERSON, "Agent 3": SYNTH}, calls=calls)
    out = ra.research_lead(LEAD)
    assert out["research_ok"] is True and len(calls) == 3
    assert out["synthesized_report"]["personalization_hook"].startswith("Acme")


def test_unreachable_website_stops_the_graph_early(monkeypatch):
    calls = []
    wire(monkeypatch, {"Agent 1": COMPANY}, scraped="", calls=calls)
    out = ra.research_lead(LEAD)
    assert out["research_ok"] is False and out["research_error"] == "website_unreachable"
    assert calls == []  # no model was asked to "analyze" nothing


def test_garbled_company_output_stops_early_with_no_invented_fallback(monkeypatch):
    calls = []
    wire(monkeypatch, {"Agent 1": "not json at all"}, calls=calls)
    out = ra.research_lead(LEAD)
    assert out["research_ok"] is False and len(calls) == 1
    assert out["company_intel"] == {} and out["synthesized_report"] == {}


def test_garbled_synthesis_is_a_failure_not_a_canned_report(monkeypatch):
    wire(monkeypatch, {"Agent 1": COMPANY, "Agent 2": PERSON, "Agent 3": "oops"})
    out = ra.research_lead(LEAD)
    assert out["research_ok"] is False and out["synthesized_report"] == {}
    assert "80%" not in json.dumps(out) and "Teams like yours" not in json.dumps(out)


def test_person_agent_failure_is_not_fatal(monkeypatch):
    wire(monkeypatch, {"Agent 1": COMPANY, "Agent 2": "garbage", "Agent 3": SYNTH})
    out = ra.research_lead(LEAD)
    assert out["research_ok"] is True and out["person_intel"] == {}
