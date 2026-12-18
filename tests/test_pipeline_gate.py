import pytest

from backend.core import pipeline as pl

LEAD = {"name": "Sam Lee", "company": "Acme", "title": "Founder", "website": "https://acme.com", "email": "sam@acme.com"}


@pytest.fixture
def rig(monkeypatch):
    spy = {"saved": [], "campaigns": 0, "pushed": 0, "sequenced": 0}
    state = {"tier": "Hot", "research_ok": True, "needs_review": False, "campaign_id": "camp_real_123"}

    monkeypatch.setattr(pl, "init_db", lambda: None)
    monkeypatch.setattr(pl, "discover_leads", lambda icp, max_leads=3: [dict(LEAD)])
    monkeypatch.setattr(pl, "score_lead", lambda lead, icp: {**lead, "score": 90, "score_tier": state["tier"]})
    monkeypatch.setattr(pl, "research_lead", lambda lead: {**lead, "research_ok": state["research_ok"],
                        "research_error": "" if state["research_ok"] else "website_unreachable",
                        "synthesized_report": {"personalization_hook": "x"}})

    def seq(lead):
        spy["sequenced"] += 1
        return {**lead, "email_sequence": [{"step": 1}], "sequence_needs_review": state["needs_review"]}
    monkeypatch.setattr(pl, "generate_sequence", seq)

    def camp(name):
        spy["campaigns"] += 1
        return state["campaign_id"]
    monkeypatch.setattr(pl, "create_campaign", camp)
    monkeypatch.setattr(pl, "add_lead_to_campaign", lambda cid, lead, s: spy.__setitem__("pushed", spy["pushed"] + 1) or "lead_1")
    monkeypatch.setattr(pl, "create_contact", lambda lead: "")
    monkeypatch.setattr(pl, "save_lead", lambda lead: spy["saved"].append(lead))
    monkeypatch.setattr(pl.time, "sleep", lambda s: None)
    return spy, state


def status(spy):
    return spy["saved"][-1]["status"]


def test_default_stops_at_review_and_never_touches_the_campaign(rig, monkeypatch):
    spy, _ = rig
    monkeypatch.setattr(pl, "AUTO_PUSH_TO_CAMPAIGN", False)
    pl.run_pipeline(max_leads=1)
    assert status(spy) == "ready_for_review" and spy["campaigns"] == 0 and spy["pushed"] == 0


def test_push_only_when_enabled(rig, monkeypatch):
    spy, _ = rig
    monkeypatch.setattr(pl, "AUTO_PUSH_TO_CAMPAIGN", True)
    pl.run_pipeline(max_leads=1)
    assert status(spy) == "sequenced_active" and spy["pushed"] == 1


def test_placeholder_campaign_id_is_never_reported_as_a_push(rig, monkeypatch):
    spy, state = rig
    state["campaign_id"] = "inst_camp_abc"  # what the Instantly wrapper returns when the API call failed
    monkeypatch.setattr(pl, "AUTO_PUSH_TO_CAMPAIGN", True)
    pl.run_pipeline(max_leads=1)
    assert status(spy) == "ready_for_review" and spy["pushed"] == 0


def test_failed_research_never_reaches_the_email_writer(rig, monkeypatch):
    spy, state = rig
    state["research_ok"] = False
    monkeypatch.setattr(pl, "AUTO_PUSH_TO_CAMPAIGN", True)
    pl.run_pipeline(max_leads=1)
    assert status(spy) == "research_failed" and spy["sequenced"] == 0 and spy["pushed"] == 0


def test_flagged_sequence_is_held_back_even_with_auto_push_on(rig, monkeypatch):
    spy, state = rig
    state["needs_review"] = True
    monkeypatch.setattr(pl, "AUTO_PUSH_TO_CAMPAIGN", True)
    pl.run_pipeline(max_leads=1)
    assert status(spy) == "needs_review" and spy["pushed"] == 0


def test_cold_leads_are_stored_and_skipped(rig, monkeypatch):
    spy, state = rig
    state["tier"] = "Cold"
    pl.run_pipeline(max_leads=1)
    assert status(spy) == "skipped_cold" and spy["sequenced"] == 0
