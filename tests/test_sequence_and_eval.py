import json

from backend.agents import eval_agent, sequence_writer as sw
from tests.helpers import fake_chat_model

LEAD = {"name": "Sam Lee", "company": "Acme", "synthesized_report": {
    "personalization_hook": "Acme matches invoices", "primary_pain_point": "manual matching",
    "recommended_angle": "time"}}
GOOD = json.dumps({"subject": "invoice matching", "preview": "p",
                   "body": "Hi Sam, Acme matches invoices for small teams. How do you handle the exceptions today? Worth a chat?"})


def test_eval_fails_a_bloated_generic_email():
    body = "I hope this finds you well. " + "We offer many features. " * 30 + "Would you like a demo? Let me know."
    r = eval_agent.evaluate_email({"step": 1, "body": body})
    assert r["passed"] is False and r["word_count"] > 80


def test_eval_passes_a_short_specific_email():
    assert eval_agent.evaluate_email({"step": 1, "body": "Hi Sam, Acme matches invoices. How do you handle exceptions today? Worth a chat?"})["passed"]


def test_no_proof_point_configured_means_no_result_claim_is_allowed(monkeypatch):
    calls = []
    monkeypatch.setattr(sw, "SENDER_PROOF_POINT", "")
    monkeypatch.setattr(sw, "get_llm", lambda: fake_chat_model({"Write Email 2": GOOD}, calls))
    sw.write_single_email(2, LEAD)
    assert "Do NOT claim any result" in calls[0]


def test_configured_proof_point_is_quoted_exactly(monkeypatch):
    calls = []
    monkeypatch.setattr(sw, "SENDER_PROOF_POINT", "Cut reconciliation from 6 hours to 20 minutes")
    monkeypatch.setattr(sw, "get_llm", lambda: fake_chat_model({"Write Email 2": GOOD}, calls))
    sw.write_single_email(2, LEAD)
    assert "Cut reconciliation from 6 hours to 20 minutes" in calls[0]


def test_unparseable_model_reply_is_a_failed_draft_not_a_generic_email(monkeypatch):
    monkeypatch.setattr(sw, "get_llm", lambda: fake_chat_model({"Write Email": "garbage"}))
    d = sw.write_single_email(1, LEAD)
    assert d["failed"] is True and d["body"] == ""


def test_sequence_with_a_failed_email_is_flagged_for_review(monkeypatch):
    monkeypatch.setattr(sw, "get_llm", lambda: fake_chat_model({"Write Email": "garbage"}))
    out = sw.generate_sequence(LEAD)
    assert out["sequence_needs_review"] is True and len(out["email_sequence"]) == 3


def test_clean_sequence_is_not_flagged(monkeypatch):
    monkeypatch.setattr(sw, "get_llm", lambda: fake_chat_model({"Write Email": GOOD}))
    out = sw.generate_sequence(LEAD)
    assert out["sequence_needs_review"] is False
