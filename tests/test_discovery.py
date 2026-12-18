import pytest

from backend.agents import discovery_agent as da
from backend.core.database import init_db

ITEMS = [{
    "name": "Priya Rao", "title": "Founder", "email": "email_not_unlocked@domain.com",
    "organization": {"name": "Beta Labs", "website_url": "https://betalabs.ai"},
    "linkedin_url": "https://linkedin.com/in/priya",
}]


class FakeApify:
    def __init__(self, items):
        self.items = items
    def actor(self, name): return self
    def call(self, run_input): return {"defaultDatasetId": "d1"}
    def dataset(self, dataset_id): return self
    def iterate_items(self): return iter(self.items)


@pytest.fixture(autouse=True)
def db():
    init_db()


def test_real_leads_carry_no_invented_signals(monkeypatch):
    monkeypatch.setattr(da, "client", FakeApify(ITEMS))
    monkeypatch.setattr(da, "APIFY_API_KEY", "x")
    leads = da.discover_leads({"industry": "SaaS"}, max_leads=3)
    assert len(leads) == 1
    assert leads[0]["technographics"] == [] and leads[0]["intent_signals"] == []
    assert leads[0]["email"] == ""  # a locked Apollo email is not treated as an email


def test_no_results_returns_empty_not_fake_leads(monkeypatch):
    monkeypatch.setattr(da, "client", FakeApify([]))
    monkeypatch.setattr(da, "APIFY_API_KEY", "x")
    monkeypatch.setattr(da, "DEMO_MODE", False)
    assert da.discover_leads({"industry": "SaaS"}, max_leads=3) == []


def test_demo_mode_returns_flagged_fictional_leads(monkeypatch):
    monkeypatch.setattr(da, "client", FakeApify([]))
    monkeypatch.setattr(da, "APIFY_API_KEY", "x")
    monkeypatch.setattr(da, "DEMO_MODE", True)
    leads = da.discover_leads({"industry": "SaaS"}, max_leads=3)
    assert leads and all(l["is_demo"] is True for l in leads)
