import httpx
from datetime import datetime, timezone

try:
    from backend.core.config import HUBSPOT_API_KEY
except ModuleNotFoundError:
    from core.config import HUBSPOT_API_KEY

BASE_URL = "https://api.hubapi.com"
headers = {
    "Authorization": f"Bearer {HUBSPOT_API_KEY}",
    "Content-Type": "application/json"
}


def create_contact(lead: dict) -> str:
    url = f"{BASE_URL}/crm/v3/objects/contacts"
    name_parts = lead.get("name", "").split()
    payload = {
        "properties": {
            "firstname": name_parts[0] if name_parts else "",
            "lastname": " ".join(name_parts[1:]) if len(name_parts) > 1 else "",
            "email": lead.get("email", ""),
            "jobtitle": lead.get("title", ""),
            "company": lead.get("company", ""),
            "website": lead.get("website", ""),
            "hs_lead_status": "NEW"
        }
    }
    res = httpx.post(url, json=payload, headers=headers)
    if res.status_code == 201:
        contact_id = res.json()["id"]
        print(f"  HubSpot contact created: {lead.get('name')} (ID: {contact_id})")
        return contact_id
    elif res.status_code == 409:
        print(f"  HubSpot contact already exists: {lead.get('name')}")
        return _get_existing_contact(lead.get("email", ""))
    else:
        print(f"  HubSpot contact failed: {res.status_code}")
        return ""


def _get_existing_contact(email: str) -> str:
    url = f"{BASE_URL}/crm/v3/objects/contacts/search"
    payload = {
        "filterGroups": [{
            "filters": [{
                "propertyName": "email",
                "operator": "EQ",
                "value": email
            }]
        }]
    }
    res = httpx.post(url, json=payload, headers=headers)
    results = res.json().get("results", [])
    return results[0]["id"] if results else ""


def log_sequence_activity(contact_id: str, lead: dict) -> bool:
    if not contact_id:
        return False

    sequence = lead.get("email_sequence", [])
    sequence_text = "\n\n".join([
        f"EMAIL {e['step']} (Day {e['day']}) — {e['subject']}\n{e['body']}"
        for e in sequence
    ])

    note = f"""SALESINTELLIGENCE OUTREACH LOG
Score: {lead.get('score', 0)}/100 — Tier: {lead.get('score_tier', '')}
Campaign: {lead.get('smartlead_campaign_id') or lead.get('instantly_campaign_id', '')}

PERSONALIZATION HOOK:
{lead.get('synthesized_report', {}).get('personalization_hook', '')}

3-EMAIL SEQUENCE:
{sequence_text}"""

    url = f"{BASE_URL}/crm/v3/objects/notes"
    payload = {
        "properties": {
            "hs_note_body": note,
            "hs_timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        }
    }
    res = httpx.post(url, json=payload, headers=headers)
    if res.status_code == 201:
        note_id = res.json()["id"]
        assoc_url = f"{BASE_URL}/crm/v3/objects/notes/{note_id}/associations/contacts/{contact_id}/note_to_contact"
        httpx.put(assoc_url, headers=headers)
        print(f"  HubSpot sequence logged for contact {contact_id}")
        return True
    print(f"  HubSpot note failed: {res.status_code}")
    return False


def update_lead_status(contact_id: str, status: str) -> bool:
    if not contact_id:
        return False
    url = f"{BASE_URL}/crm/v3/objects/contacts/{contact_id}"
    res = httpx.patch(url, json={"properties": {"hs_lead_status": status}}, headers=headers)
    return res.status_code == 200
