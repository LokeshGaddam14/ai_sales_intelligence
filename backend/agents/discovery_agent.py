import urllib.parse
import random
from apify_client import ApifyClient

try:
    from backend.core.config import APIFY_API_KEY, DEMO_MODE
    from backend.core.database import get_all_leads
except ModuleNotFoundError:
    from core.config import APIFY_API_KEY, DEMO_MODE
    from core.database import get_all_leads

client = ApifyClient(APIFY_API_KEY) if APIFY_API_KEY else None

INDUSTRY_CONFIG = {
    "SaaS": {
        "apollo_keywords": ["SaaS", "B2B Software", "Cloud Software", "Enterprise Tech"],
        "technographics": ["Salesforce", "HubSpot", "Segment", "Stripe", "Postgres", "AWS", "Snowflake"],
        "titles": [
            "Head of Growth", "VP of Sales", "Chief Revenue Officer",
            "Director of Revenue Operations", "Head of Marketing",
            "VP of Marketing", "Founder", "CEO", "Director of Sales",
            "Growth Lead", "Head of Sales", "Sales Director"
        ]
    },
    "Fintech": {
        "apollo_keywords": ["Fintech", "Financial Technology", "Payments", "Banking"],
        "technographics": ["Plaid", "Stripe", "Adyen", "Kafka", "AWS", "Datadog"],
        "titles": [
            "Chief Financial Officer", "Head of Payments", "VP of Finance",
            "Director of Partnerships", "Head of Business Development",
            "Founder", "CEO", "COO", "VP of Operations", "Head of Product"
        ]
    },
    "AI / Developer Tools": {
        "apollo_keywords": ["Artificial Intelligence", "Machine Learning", "Developer Tools", "LLM"],
        "technographics": ["OpenAI", "Anthropic", "Kubernetes", "Pinecone", "LangChain", "Vercel", "Docker"],
        "titles": [
            "Head of Developer Relations", "VP of Engineering", "CTO",
            "Founder", "CEO", "Head of Product", "VP of Product",
            "Director of Engineering", "Head of AI", "Principal Engineer"
        ]
    },
    "HealthTech": {
        "apollo_keywords": ["Healthcare", "Health Technology", "MedTech", "Digital Health"],
        "technographics": ["Epic", "Cerner", "AWS Healthcare", "HIPAA Compliant Cloud"],
        "titles": [
            "Chief Medical Officer", "Head of Clinical Operations", "CEO",
            "Founder", "VP of Healthcare", "Director of Patient Experience",
            "Head of Growth", "VP of Sales", "Head of Partnerships"
        ]
    },
    "E-commerce": {
        "apollo_keywords": ["E-commerce", "Retail Technology", "DTC", "Shopify Plus"],
        "technographics": ["Shopify", "Klaviyo", "Gorgias", "Triple Whale", "Recharge"],
        "titles": [
            "Head of E-commerce", "Director of Digital", "VP of Marketing",
            "Founder", "CEO", "Head of Growth", "VP of Revenue",
            "Director of Customer Experience", "Head of Merchandising"
        ]
    },
    "Cybersecurity": {
        "apollo_keywords": ["Cybersecurity", "Information Security", "Cloud Security", "SecOps"],
        "technographics": ["Okta", "CrowdStrike", "Splunk", "SentinelOne", "Wiz", "Palo Alto"],
        "titles": [
            "Chief Information Security Officer", "CISO", "Head of Security",
            "VP of Engineering", "Founder", "CEO", "CTO",
            "Director of Security Operations", "Head of Compliance"
        ]
    }
}


def build_apollo_url(industry: str, existing_companies: set) -> str:
    config = INDUSTRY_CONFIG.get(industry, INDUSTRY_CONFIG["SaaS"])
    all_titles = config["titles"]

    num_titles = random.randint(3, 4)
    selected_titles = random.sample(all_titles, min(num_titles, len(all_titles)))
    page = random.randint(1, 5)
    sort_by = random.choice(["recommendations_score", "updated_at", "created_at"])

    titles_query = "&".join([
        f"personTitles[]={urllib.parse.quote(t)}" for t in selected_titles
    ])

    emp_range = random.choice([
        "20%2C100",
        "51%2C200",
        "100%2C500",
        "20%2C500"
    ])

    url = (
        f"https://app.apollo.io/#/people"
        f"?sortByField={sort_by}"
        f"&sortAscending=false"
        f"&page={page}"
        f"&prospectedByCurrentTeam[]=no"
        f"&{titles_query}"
        f"&organizationNumEmployeesRanges[]={emp_range}"
    )

    print(f"Apollo query generated: page={page}, sort={sort_by}, titles={', '.join(selected_titles)}")
    return url


def get_mock_leads(industry: str, max_leads: int = 5) -> list[dict]:
    """
    FICTIONAL leads for demos and offline testing only. Never shown unless DEMO_MODE=true.
    """
    config = INDUSTRY_CONFIG.get(industry, INDUSTRY_CONFIG["SaaS"])
    tools = config.get("technographics", ["HubSpot", "Postgres", "AWS"])

    sample_pool = [
        {
            "name": "Sarah Jenkins",
            "title": "VP of Revenue Operations",
            "company": "Veloce Cloud",
            "email": "sarah.jenkins@velocecloud.io",
            "website": "https://velocecloud.io",
            "linkedin": "https://www.linkedin.com/in/sarah-jenkins-revops",
            "technographics": tools[:3],
            "intent_signals": ["Recently expanded sales team by 35%", "Evaluating AI outbound tooling", "Posted on LinkedIn seeking RevOps automation"]
        },
        {
            "name": "David Thorne",
            "title": "Head of Growth",
            "company": "PulseMetrics",
            "email": "david.t@pulsemetrics.ai",
            "website": "https://pulsemetrics.ai",
            "linkedin": "https://www.linkedin.com/in/davidthorne-growth",
            "technographics": tools[1:4],
            "intent_signals": ["Announced $12M Series A funding", "Scaling outbound outbound pipeline", "Active on LinkedIn discussing SDR efficiency"]
        },
        {
            "name": "Elena Rostova",
            "title": "Director of Sales",
            "company": "AuraHealth Tech",
            "email": "elena@aurahealthtech.com",
            "website": "https://aurahealthtech.com",
            "linkedin": "https://www.linkedin.com/in/elena-rostova-sales",
            "technographics": tools[:2],
            "intent_signals": ["Migrating CRM from legacy to modern stack", "Hiring 5 Account Executives"]
        },
        {
            "name": "Marcus Vance",
            "title": "Chief Technology Officer",
            "company": "Apex Security Labs",
            "email": "marcus.vance@apexsec.com",
            "website": "https://apexsec.com",
            "linkedin": "https://www.linkedin.com/in/marcus-vance-tech",
            "technographics": tools,
            "intent_signals": ["Launched new enterprise compliance module", "Mentioned automation bottleneck in podcast interview"]
        },
        {
            "name": "Chloe Bennett",
            "title": "Marketing Coordinator",
            "company": "SmallLocalStore",
            "email": "chloe@smalllocalstore.com",
            "website": "https://smalllocalstore.com",
            "linkedin": "https://www.linkedin.com/in/chloebennett-marketing",
            "technographics": ["WordPress"],
            "intent_signals": ["No recent growth or hiring activity"]
        }
    ]
    return sample_pool[:max_leads]


def discover_leads(icp: dict, max_leads: int = 5, exclude_existing: bool = True) -> list[dict]:
    """
    Discovers fresh B2B leads from Apollo via Apify with technographic & LinkedIn signals.
    Deduplicates against the local database.
    """
    industry = icp.get("industry", "SaaS")
    print(f"\n=== [AGENT 1] LEAD DISCOVERY AGENT ===")
    print(f"Target Industry: {industry}")

    existing_names = set()
    existing_emails = set()
    existing_companies = set()

    if exclude_existing:
        try:
            saved = get_all_leads()
            for s in saved:
                name = (s.get("name") or "").strip().lower()
                company = (s.get("company") or "").strip().lower()
                email = (s.get("email") or "").strip().lower()
                if name and company:
                    existing_names.add(f"{name}::{company}")
                if email:
                    existing_emails.add(email)
                if company:
                    existing_companies.add(company)
            print(f"Deduplication index loaded: {len(existing_names)} prospects in database")
        except Exception as e:
            print(f"Deduplication notice: {e}")

    items = []
    if client and APIFY_API_KEY:
        try:
            search_url = build_apollo_url(industry, existing_companies)
            run_input = {
                "searchUrl": search_url,
                "maxItems": max(20, max_leads * 3)
            }
            print("Querying Apollo scraper via Apify actor 'coladeu/apollo-people-leads-scraper'...")
            run = client.actor("coladeu/apollo-people-leads-scraper").call(run_input=run_input)
            dataset_id = (
                getattr(run, "default_dataset_id", None)
                or (run.get("defaultDatasetId") if isinstance(run, dict) else None)
            )
            if dataset_id:
                items = list(client.dataset(dataset_id).iterate_items())
                print(f"Apollo returned {len(items)} raw leads")
        except Exception as e:
            print(f"Apify call failed or rate-limited: {e}")

    EXCLUDED_COMPANIES = [
        "microsoft", "google", "apple", "amazon", "meta",
        "gates foundation", "hyundai", "hyundai motor",
        "blackrock", "tesla", "mckinsey", "deloitte",
        "goldman sachs", "jpmorgan", "walmart", "samsung"
    ]

    EXCLUDED_TITLES = [
        "co-chair", "chairman", "general purchase",
        "customs", "board of directors"
    ]

    leads = []

    for item in items:
        org = item.get("organization") or {}
        email = item.get("email", "")
        website = org.get("website_url") or item.get("organization_website_url", "")
        company = (org.get("name") or item.get("organization_name", "")).strip()
        name = (item.get("name") or "").strip()

        if not website or not name or not company:
            continue

        company_lower = company.lower()
        title_lower = item.get("title", "").lower()

        if any(ex in company_lower for ex in EXCLUDED_COMPANIES):
            continue

        if any(ex in title_lower for ex in EXCLUDED_TITLES):
            continue

        if "email_not_unlocked" in str(email):
            email = ""

        identifier = f"{name.lower()}::{company.lower()}"
        if identifier in existing_names:
            continue
        if email and email.lower() in existing_emails:
            continue

        leads.append({
            "name": name,
            "title": item.get("title", ""),
            "company": company,
            "email": email,
            "website": website,
            "linkedin": item.get("linkedin_url", ""),
            # Apollo people search does not tell us the tech stack or buying intent.
            # Leave these empty instead of inventing them; the scorer treats empty as "no data".
            "technographics": [],
            "intent_signals": []
        })

        if len(leads) >= max_leads:
            break

    if not leads:
        if DEMO_MODE:
            print("DEMO_MODE is on: returning FICTIONAL demo leads (flagged is_demo).")
            leads = [{**l, "is_demo": True} for l in get_mock_leads(industry, max_leads=max_leads)]
        else:
            print("No real leads found (Apollo returned nothing). Returning an empty list. Set DEMO_MODE=true for fictional demo data.")

    print(f"Lead Discovery completed: {len(leads)} qualified leads returned.\n")
    return leads


if __name__ == "__main__":
    try:
        from backend.core.config import DEFAULT_ICP
    except ModuleNotFoundError:
        from core.config import DEFAULT_ICP
    leads = discover_leads(DEFAULT_ICP, max_leads=3)
    for lead in leads:
        print(lead)
