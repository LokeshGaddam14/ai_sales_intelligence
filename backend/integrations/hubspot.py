import httpx
from datetime import datetime, timezone
import json

try:
    from backend.core.config import HUBSPOT_API_KEY
except ModuleNotFoundError:
    from core.config import HUBSPOT_API_KEY

BASE_URL = "https://api.hubapi.com"


def _headers():
    return {
        "Authorization": f"Bearer {HUBSPOT_API_KEY}",
        "Content-Type": "application/json"
    }


def _get_timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def create_contact(lead: dict) -> str:
    """
    Creates or updates contact in HubSpot with lead scoring and company metadata.
    Returns contact_id string if successful, empty string otherwise.
    """
    if not HUBSPOT_API_KEY or HUBSPOT_API_KEY == "your_key_here":
        print("HubSpot API key not configured. Mocking contact ID.")
        import uuid
        return f"mock_hs_{uuid.uuid4().hex[:8]}"

    email = lead.get("email")
    if not email:
        print("No email available for HubSpot contact creation.")
        return ""

    name_parts = (lead.get("name") or "").split()
    first_name = name_parts[0] if name_parts else ""
    last_name = " ".join(name_parts[1:]) if len(name_parts) > 1 else ""

    url = f"{BASE_URL}/crm/v3/objects/contacts"
    payload = {
        "properties": {
            "email": email,
            "firstname": first_name,
            "lastname": last_name,
            "jobtitle": lead.get("title", ""),
            "company": lead.get("company", ""),
            "website": lead.get("website", ""),
            "hs_lead_status": "NEW"
        }
    }

    try:
        response = httpx.post(url, json=payload, headers=_headers(), timeout=12)
        if response.status_code == 201:
            contact_id = response.json()["id"]
            print(f"HubSpot contact created: ID {contact_id}")
            return contact_id
        elif response.status_code == 409:
            # Contact already exists - fetch ID from error or search
            print(f"Contact {email} already exists in HubSpot.")
            search_url = f"{BASE_URL}/crm/v3/objects/contacts/search"
            search_payload = {
                "filterGroups": [{
                    "filters": [{"propertyName": "email", "operator": "EQ", "value": email}]
                }]
            }
            s_res = httpx.post(search_url, json=search_payload, headers=_headers(), timeout=10)
            if s_res.status_code == 200 and s_res.json().get("results"):
                return s_res.json()["results"][0]["id"]
            return "existing_hs_contact"
        else:
            print(f"HubSpot contact error: {response.status_code} - {response.text}")
            return ""
    except Exception as e:
        print(f"HubSpot exception: {e}")
        return ""


def log_sequence_activity(contact_id: str, lead: dict) -> bool:
    """
    Logs an engagement note in HubSpot containing:
    - 5-Dimension Lead Score & Tier
    - Deep Research Intel Summary
    - Full 3-Email Sequence with Eval Scores
    """
    if not HUBSPOT_API_KEY or not contact_id:
        return True

    url = f"{BASE_URL}/crm/v3/objects/notes"
    sequence = lead.get("email_sequence", [])
    
    seq_text = ""
    for s in sequence:
        seq_text += f"\n--- STEP {s.get('step')} ({s.get('type', '').upper()}) [Day {s.get('day')}] (Eval: {s.get('eval', {}).get('score', 'N/A')}/100) ---\n"
        seq_text += f"Subject: {s.get('subject')}\n\n{s.get('body')}\n"

    note_body = f"""AI SALES INTELLIGENCE DOSSIER
======================================
Prospect: {lead.get('name')} | {lead.get('title')} @ {lead.get('company')}
Score: {lead.get('score')}/100 ({lead.get('score_tier')} Tier)
Avg Email Eval Score: {lead.get('avg_eval_score')}/100

RESEARCH SUMMARY:
{lead.get('company_summary', '')}
Pain Points: {', '.join(lead.get('pain_points', []))}
Primary Angle: {lead.get('personalization_hook', '')}

3-EMAIL OUTBOUND SEQUENCE:
{seq_text}
======================================
"""

    payload = {
        "properties": {
            "hs_note_body": note_body,
            "hs_timestamp": _get_timestamp()
        }
    }

    try:
        response = httpx.post(url, json=payload, headers=_headers(), timeout=10)
        if response.status_code == 201:
            note_id = response.json()["id"]
            assoc_url = f"{BASE_URL}/crm/v3/objects/notes/{note_id}/associations/contacts/{contact_id}/note_to_contact"
            httpx.put(assoc_url, headers=_headers(), timeout=10)
            print(f"Logged 3-email sequence note to HubSpot contact {contact_id}")
            return True
        return False
    except Exception as e:
        print(f"Failed to log note in HubSpot: {e}")
        return False


def update_lead_status(contact_id: str, status: str) -> bool:
    """
    Updates lead status in HubSpot (e.g., NEW, CONNECTED, ATTEMPTED_TO_CONTACT, REPLIED).
    """
    if not HUBSPOT_API_KEY or not contact_id or contact_id.startswith("mock_"):
        return True
    try:
        url = f"{BASE_URL}/crm/v3/objects/contacts/{contact_id}"
        payload = {"properties": {"hs_lead_status": status}}
        res = httpx.patch(url, json=payload, headers=_headers(), timeout=10)
        return res.status_code in [200, 204]
    except Exception as e:
        print(f"Failed to update status in HubSpot: {e}")
        return False
