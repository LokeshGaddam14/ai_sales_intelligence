"""Hits the real Groq API. Skipped unless you run:  RUN_LIVE_TESTS=1 GROQ_API_KEY=... pytest tests/test_live_smoke.py"""
import os

import pytest

from backend.agents.scoring_agent import score_lead

pytestmark = pytest.mark.skipif(os.getenv("RUN_LIVE_TESTS") != "1", reason="live API test, set RUN_LIVE_TESTS=1")


def test_live_scoring_returns_a_valid_shape():
    out = score_lead({"name": "Sam", "title": "VP of Sales", "company": "Acme", "website": "https://acme.com"},
                     {"industry": "SaaS"})
    assert 0 <= out["score"] <= 100 and out["score_tier"] in ("Hot", "Warm", "Cold")
