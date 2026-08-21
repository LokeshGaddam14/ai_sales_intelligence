import httpx
import uuid

try:
    from backend.core.config import SMARTLEAD_API_KEY
except ModuleNotFoundError:
    from core.config import SMARTLEAD_API_KEY


SMARTLEAD_BASE = "https://server.smartlead.ai/api/v1"


def _mock_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def _key_missing() -> bool:
    return not SMARTLEAD_API_KEY or "your_smartlead" in SMARTLEAD_API_KEY


def create_campaign(name: str) -> str:
    if _key_missing():
        mock_id = _mock_id("sl_camp")
        print(f"  Smartlead key not set — mock campaign ID: {mock_id}")
        return mock_id

    try:
        url = f"{SMARTLEAD_BASE}/campaigns/create?api_key={SMARTLEAD_API_KEY}"
        payload = {
            "name": name,
            "schedule": {
                "timezone": "America/New_York",
                "days": [1, 2, 3, 4, 5],
                "start_hour": "09:00",
                "end_hour": "17:00",
                "min_time_btwn_emails": 15
            }
        }
        res = httpx.post(url, json=payload, timeout=12)
        if res.status_code in [200, 201]:
            campaign_id = str(res.json().get("id", ""))
            print(f"  Smartlead campaign created: {campaign_id}")
            return campaign_id
        else:
            print(f"  Smartlead campaign failed ({res.status_code}): {res.text}")
            return _mock_id("sl_camp")
    except Exception as e:
        print(f"  Smartlead exception: {e}")
        return _mock_id("sl_camp")


def add_lead_to_campaign(campaign_id: str, lead: dict, sequence: list) -> str:
    if _key_missing():
        mock_id = _mock_id("sl_lead")
        print(f"  Smartlead key not set — mock lead ID: {mock_id}")
        return mock_id

    try:
        # Step 1 — add lead to campaign
        url = f"{SMARTLEAD_BASE}/campaigns/{campaign_id}/leads?api_key={SMARTLEAD_API_KEY}"
        payload = {
            "lead_list": [{
                "email": lead.get("email", ""),
                "first_name": lead.get("name", "").split()[0],
                "last_name": " ".join(lead.get("name", "").split()[1:]),
                "company_name": lead.get("company", ""),
                "linkedin_profile": lead.get("linkedin", ""),
                "custom_fields": {
                    "title": lead.get("title", ""),
                    "score": str(lead.get("score", 0)),
                    "tier": lead.get("score_tier", "")
                }
            }]
        }
        res = httpx.post(url, json=payload, timeout=12)

        if res.status_code not in [200, 201]:
            print(f"  Smartlead add lead failed ({res.status_code}): {res.text}")
            return _mock_id("sl_lead")

        lead_id = str(res.json().get("id", _mock_id("sl_lead")))

        # Step 2 — attach email sequence
        seq_url = f"{SMARTLEAD_BASE}/campaigns/{campaign_id}/sequences?api_key={SMARTLEAD_API_KEY}"
        seq_payload = {
            "sequences": [
                {
                    "seq_number": email["step"],
                    "seq_delay_details": {"delay_in_days": email["day"]},
                    "subject": email["subject"],
                    "email_body": email["body"]
                }
                for email in sequence
            ]
        }
        httpx.post(seq_url, json=seq_payload, timeout=12)
        print(f"  Lead added to Smartlead campaign. Lead ID: {lead_id}")
        return lead_id

    except Exception as e:
        print(f"  Smartlead exception: {e}")
        return _mock_id("sl_lead")


def get_campaign_stats(campaign_id: str = None) -> dict:
    if _key_missing():
        return {
            "campaign_id": campaign_id or "mock",
            "sent": 0,
            "opened": 0,
            "replied": 0,
            "bounced": 0,
            "open_rate": 0,
            "reply_rate": 0
        }

    try:
        url = f"{SMARTLEAD_BASE}/campaigns/{campaign_id}/analytics?api_key={SMARTLEAD_API_KEY}"
        res = httpx.get(url, timeout=12)
        if res.status_code == 200:
            data = res.json()
            sent = data.get("sent_count", 0)
            return {
                "campaign_id": campaign_id,
                "sent": sent,
                "opened": data.get("open_count", 0),
                "replied": data.get("reply_count", 0),
                "bounced": data.get("bounce_count", 0),
                "open_rate": round(data.get("open_count", 0) / sent * 100, 1) if sent else 0,
                "reply_rate": round(data.get("reply_count", 0) / sent * 100, 1) if sent else 0
            }
        return {"campaign_id": campaign_id, "error": res.text}
    except Exception as e:
        return {"campaign_id": campaign_id, "error": str(e)}
