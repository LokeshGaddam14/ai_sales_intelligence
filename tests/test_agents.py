import pytest
import os
import sys

# Ensure backend path is available
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.agents.scoring_agent import score_lead, calculate_tier, heuristic_lead_scoring
from backend.agents.eval_agent import evaluate_email, count_words, rule_based_eval
from backend.agents.sequence_writer import generate_sequence, generate_single_email_draft
from backend.agents.research_agent import research_lead
from backend.core.database import init_db, save_lead, get_all_leads


@pytest.fixture(autouse=True)
def setup_database():
    init_db()


def test_scoring_returns_valid_tier():
    """
    Test 1: Assert scoring computes valid 0-100 score and proper Hot/Warm/Cold tier with 5 dimensions.
    """
    sample_lead = {
        "name": "Sarah Jenkins",
        "title": "VP of Revenue Operations",
        "company": "Veloce Cloud",
        "website": "https://velocecloud.io",
        "technographics": ["Salesforce", "HubSpot", "Segment", "PostgreSQL"],
        "intent_signals": ["Recently expanded sales team", "Evaluating AI SDR tooling"]
    }
    
    result = score_lead(sample_lead)
    
    assert "score" in result
    assert 0 <= result["score"] <= 100
    assert result["score_tier"] in ["Hot", "Warm", "Cold"]
    assert result["score_tier"] == "Hot" or result["score_tier"] == "Warm"
    
    breakdown = result.get("scoring_breakdown", {})
    for dim in ["icp_fit", "growth_signals", "tech_stack_match", "intent_signals", "engagement_potential"]:
        assert dim in breakdown
        assert "score" in breakdown[dim]
        assert 0 <= breakdown[dim]["score"] <= 20


def test_eval_catches_bad_email():
    """
    Test 2: Assert eval agent penalizes a bloated, generic email with multiple questions and fails it (< 70).
    """
    bad_email = {
        "subject": "Quick inquiry regarding synergy and various offerings we have",
        "body": """Dear Valued Customer,
I am reaching out from our global enterprise solutions conglomerate because we provide a wide array of end-to-end cloud consulting, marketing operations, staffing, offshore development, database tuning, and CRM configuration. We have over 500 features and 20 modules that can revolutionize your enterprise from top to bottom. Are you available for a 45 minute demo on Monday? Or would you prefer Tuesday? Also, who handles your cloud billing? Can you send me their contact info?
Sincerely,
Sales Representative"""
    }
    
    lead_context = {
        "name": "David Thorne",
        "company": "PulseMetrics",
        "title": "Head of Growth",
        "personalization_hook": "PulseMetrics $12M Series A"
    }
    
    eval_result = evaluate_email(bad_email, step_num=1, lead=lead_context)
    
    assert eval_result["score"] < 70
    assert eval_result["passed"] is False
    assert eval_result["word_count"] > 65
    assert "critique" in eval_result


def test_guardrail_triggers_valid_sequence():
    """
    Test 3: Assert sequence writer produces 3 distinct emails with evaluations and metadata.
    """
    sample_lead = {
        "name": "Elena Rostova",
        "title": "Director of Sales",
        "company": "AuraHealth Tech",
        "website": "https://aurahealthtech.com",
        "personalization_hook": "AuraHealth Tech expanding sales capacity",
        "company_summary": "AuraHealth Tech provides clinical workflow software.",
        "pain_points": ["SDR manual outreach fatigue", "CRM data hygiene"]
    }
    
    result = generate_sequence(sample_lead)
    
    assert "email_sequence" in result
    seq = result["email_sequence"]
    assert len(seq) == 3
    
    # Step 1: Pattern Interrupt (Day 1)
    assert seq[0]["step"] == 1
    assert seq[0]["type"] == "pattern_interrupt"
    assert seq[0]["day"] == 1
    assert "eval" in seq[0]
    
    # Step 2: Value Proof (Day 3)
    assert seq[1]["step"] == 2
    assert seq[1]["type"] == "value_proof"
    assert seq[1]["day"] == 3
    
    # Step 3: Breakup (Day 7)
    assert seq[2]["step"] == 3
    assert seq[2]["type"] == "breakup"
    assert seq[2]["day"] == 7
    
    assert result["avg_eval_score"] >= 65


def test_deep_research_graph_state():
    """
    Test 4: Assert 3-agent LangGraph research flow creates unified synthesis brief.
    """
    sample_lead = {
        "name": "Marcus Vance",
        "title": "CTO",
        "company": "Apex Security",
        "website": "https://apexsec.com",
        "technographics": ["Kubernetes", "AWS", "Datadog"]
    }
    
    researched = research_lead(sample_lead)
    
    assert "company_summary" in researched
    assert "research_report" in researched
    assert "personalization_hook" in researched
    assert len(researched["research_report"]) > 50


def test_database_persistence():
    """
    Test 5: Assert saving leads to DB and retrieving them works accurately.
    """
    test_lead = {
        "name": "Unit Test Lead",
        "title": "Head of Pipeline",
        "company": "TestCorp AI",
        "email": "unittest@testcorp.ai",
        "website": "https://testcorp.ai",
        "score": 92,
        "score_tier": "Hot",
        "status": "sequenced_active",
        "email_sequence": [{"step": 1, "subject": "test", "body": "test body", "day": 1}]
    }
    
    saved = save_lead(test_lead)
    assert saved.id is not None
    
    all_leads = get_all_leads()
    assert any(l["email"] == "unittest@testcorp.ai" for l in all_leads)
