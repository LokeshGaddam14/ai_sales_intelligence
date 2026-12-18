import json

from backend.agents import scoring_agent as sa

LEAD = {"name": "Sam", "title": "VP of Sales", "company": "Acme", "website": "https://acme.com"}


def llm_returning(payload):
    return lambda system, user: payload if isinstance(payload, str) else json.dumps(payload)


def test_tiers_follow_config():
    assert sa.calculate_tier(80) == "Hot" and sa.calculate_tier(60) == "Warm" and sa.calculate_tier(10) == "Cold"


def test_lead_with_no_signals_is_scored_on_two_dimensions_only():
    assert sa.available_dimensions(LEAD) == ["icp_fit", "engagement_potential"]


def test_all_five_dimensions_when_real_signals_exist():
    lead = {**LEAD, "technographics": ["HubSpot"], "intent_signals": ["Hiring 3 SDRs"]}
    assert len(sa.available_dimensions(lead)) == 5


def test_total_is_computed_here_not_taken_from_the_model():
    reply = {"icp_fit": {"score": 20, "reason": "x"}, "engagement_potential": {"score": 10, "reason": "y"},
             "total_score": 99, "summary_reasoning": "ok"}
    out = sa.score_lead(LEAD, llm=llm_returning(reply))
    assert out["score"] == 75  # (20+10)/(20*2)*100, ignoring the model's 99
    assert out["scoring_breakdown"]["scored_by"] == "llm"


def test_unavailable_dimensions_are_marked_and_excluded():
    reply = {"icp_fit": {"score": 20}, "engagement_potential": {"score": 20}}
    b = sa.score_lead(LEAD, llm=llm_returning(reply))["scoring_breakdown"]
    assert set(b["dimensions_unavailable"]) == {"company_growth", "tech_stack_match", "intent_signals"}
    assert b["tech_stack_match"]["available"] is False


def test_out_of_range_scores_are_clamped():
    reply = {"icp_fit": {"score": 500}, "engagement_potential": {"score": -7}}
    b = sa.score_lead(LEAD, llm=llm_returning(reply))["scoring_breakdown"]
    assert b["icp_fit"]["score"] == 20 and b["engagement_potential"]["score"] == 0


def test_unusable_model_output_falls_back_to_heuristic_and_says_so():
    out = sa.score_lead(LEAD, llm=llm_returning("sorry, I cannot do that"))
    assert out["scoring_breakdown"]["scored_by"] == "heuristic"
    assert out["score"] > 0  # VP title earns seniority points; it is not a flat 50 for everyone


def test_model_error_falls_back_to_heuristic():
    def boom(system, user):
        raise RuntimeError("rate limited")
    assert sa.score_lead(LEAD, llm=boom)["scoring_breakdown"]["scored_by"] == "heuristic"


def test_missing_requested_dimension_is_treated_as_unusable():
    out = sa.score_lead(LEAD, llm=llm_returning({"icp_fit": {"score": 20}}))
    assert out["scoring_breakdown"]["scored_by"] == "heuristic"


def test_heuristic_ranks_seniority():
    ceo = sa.score_lead({**LEAD, "title": "Founder & CEO"}, llm=llm_returning("x"))["score"]
    mgr = sa.score_lead({**LEAD, "title": "Sales Manager"}, llm=llm_returning("x"))["score"]
    assert ceo > mgr


def test_parse_json_handles_fences_and_chatter():
    assert sa.parse_json('Sure!\n```json\n{"a": 1}\n```') == {"a": 1}
    assert sa.parse_json("nothing") == {}
