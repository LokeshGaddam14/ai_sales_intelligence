from dotenv import load_dotenv
import os

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
APIFY_API_KEY = os.getenv("APIFY_API_KEY", "")
HUBSPOT_API_KEY = os.getenv("HUBSPOT_API_KEY", "")
HUNTER_API_KEY = os.getenv("HUNTER_API_KEY", "")
SMARTLEAD_API_KEY = os.getenv("SMARTLEAD_API_KEY", "")
INSTANTLY_API_KEY = os.getenv("INSTANTLY_API_KEY", "")   # Instantly.ai — drop-in alt. for Smartlead
LANGSMITH_API_KEY = os.getenv("LANGSMITH_API_KEY", "")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./salesintelligence.db")

# LLM Models
DEFAULT_GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
FAST_GROQ_MODEL = os.getenv("FAST_GROQ_MODEL", "openai/gpt-oss-20b")
GROQ_REQUEST_TIMEOUT = 12

# Default ICP configuration
DEFAULT_ICP = {
    "industry": "SaaS",
    "employee_range": "50-200",
    "keywords": ["sales automation", "CRM", "revenue operations", "B2B SaaS"]
}

# Lead Scoring Thresholds
SCORING_THRESHOLDS = {
    "HOT_MIN": 75,
    "WARM_MIN": 50
}

# Evaluation Quality Thresholds
EVAL_PASS_SCORE = 70
MAX_REWRITE_ATTEMPTS = 2


# --- Safety switches (all default to the cautious setting) ---
# Leads from the demo generator are fictional. They only appear when this is true, and are flagged is_demo.
DEMO_MODE = os.getenv("DEMO_MODE", "false").lower() == "true"
# When false, the pipeline stops at "ready_for_review" and never pushes emails to a live campaign.
AUTO_PUSH_TO_CAMPAIGN = os.getenv("AUTO_PUSH_TO_CAMPAIGN", "false").lower() == "true"
# One REAL result you can stand behind, used in email 2. Leave empty and the writer makes no result claim.
SENDER_PROOF_POINT = os.getenv("SENDER_PROOF_POINT", "").strip()
