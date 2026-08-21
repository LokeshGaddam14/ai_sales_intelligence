import httpx

try:
    from backend.core.config import HUNTER_API_KEY
except ModuleNotFoundError:
    from core.config import HUNTER_API_KEY


def extract_domain(website: str) -> str:
    """
    Extracts clean domain from URL.
    """
    if not website:
        return ""
    domain = website.replace("https://", "").replace("http://", "").replace("www.", "")
    return domain.split("/")[0].strip()


def find_email(first_name: str, last_name: str, domain: str) -> str:
    """
    Finds email for a person at a company domain using Hunter.io.
    """
    if not HUNTER_API_KEY or HUNTER_API_KEY == "your_key_here" or not domain:
        return ""

    try:
        url = "https://api.hunter.io/v2/email-finder"
        params = {
            "first_name": first_name,
            "last_name": last_name,
            "domain": domain,
            "api_key": HUNTER_API_KEY
        }
        response = httpx.get(url, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            email = data.get("data", {}).get("email", "")
            score = data.get("data", {}).get("score", 0)
            if email and score > 40:
                print(f"Hunter.io verified email: {email} (confidence: {score}%)")
                return email
        return ""
    except Exception as e:
        print(f"Hunter.io lookup notice: {e}")
        return ""
