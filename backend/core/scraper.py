import httpx
from bs4 import BeautifulSoup
import re


def clean_html_text(html: str) -> str:
    """
    Cleans raw HTML and extracts readable textual content.
    """
    if not html:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    
    # remove scripts, styles, forms, and boilerplate
    for tag in soup(["script", "style", "nav", "footer", "noscript", "svg", "header", "form"]):
        tag.decompose()

    text = soup.get_text(separator=" ", strip=True)
    # clean extra whitespaces
    text = re.sub(r"\s+", " ", text).strip()
    return text


def scrape_website(url: str, max_chars: int = 4000) -> str:
    """
    Scrapes a company or prospect website and returns clean text content.
    """
    if not url:
        return ""
    try:
        if not url.startswith("http://") and not url.startswith("https://"):
            url = f"https://{url}"
            
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5"
        }
        
        with httpx.Client(timeout=12, follow_redirects=True) as client:
            response = client.get(url, headers=headers)
            if response.status_code >= 400:
                print(f"Scrape request returned status {response.status_code} for {url}")
                return ""
            
            clean_text = clean_html_text(response.text)
            return clean_text[:max_chars]

    except Exception as e:
        print(f"Failed to scrape {url}: {e}")
        return ""
