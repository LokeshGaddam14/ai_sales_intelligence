import httpx

try:
    from backend.core.config import HUNTER_API_KEY
except ModuleNotFoundError:
    from core.config import HUNTER_API_KEY


def find_email(first_name: str, last_name: str, domain: str) -> str:
    try:
        url = "https://api.hunter.io/v2/email-finder"
        params = {
            "first_name": first_name,
            "last_name": last_name,
            "domain": domain,
            "api_key": HUNTER_API_KEY
        }
        response = httpx.get(url, params=params, timeout=10)
        data = response.json()
        email = data.get("data", {}).get("email", "")
        confidence = data.get("data", {}).get("score", 0)
        if email and confidence > 50:
            print(f"  Hunter found: {email} (confidence: {confidence}%)")
            return email
        print(f"  Hunter: no confident match found")
        return ""
    except Exception as e:
        print(f"  Hunter error: {e}")
        return ""


def extract_domain(website: str) -> str:
    domain = website.replace("https://", "").replace("http://", "").replace("www.", "")
    return domain.split("/")[0]
