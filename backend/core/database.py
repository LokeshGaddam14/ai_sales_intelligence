from sqlalchemy import create_engine, Column, String, Text, Integer, Float, Boolean, DateTime
from sqlalchemy.orm import sessionmaker, declarative_base
from datetime import datetime, timezone
import json
import uuid

try:
    from backend.core.config import DATABASE_URL
except ModuleNotFoundError:
    from core.config import DATABASE_URL

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in (DATABASE_URL or "") else {}
)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


class Lead(Base):
    __tablename__ = "leads"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, index=True)
    title = Column(String)
    company = Column(String, index=True)
    email = Column(String, index=True)
    website = Column(String)
    linkedin = Column(String)
    
    # 5-Dimension Lead Scoring
    score = Column(Integer, default=0)
    score_tier = Column(String, default="Cold")  # Hot, Warm, Cold
    scoring_breakdown = Column(Text, default="{}")  # JSON string of scores + reasoning per dimension
    
    # Enrichment & Deep Multi-Agent Research
    company_summary = Column(Text, default="")
    target_customer = Column(Text, default="")
    pain_points = Column(Text, default="[]")  # JSON array
    tech_stack = Column(Text, default="[]")  # JSON array
    growth_signals = Column(Text, default="[]")  # JSON array
    person_research = Column(Text, default="{}")  # JSON string
    research_report = Column(Text, default="")  # Full synthesized briefing doc
    personalization_hook = Column(Text, default="")
    
    # 3-Email Sequence & Evals
    # email_sequence stores array: [{step: 1, type: "pattern_interrupt", subject: "...", body: "...", day: 1, eval: {...}}, ...]
    email_sequence = Column(Text, default="[]")
    avg_eval_score = Column(Float, default=0.0)
    eval_breakdown = Column(Text, default="{}")  # JSON summary of evals & rewrites
    
    # Integrations (HubSpot & Smartlead)
    contact_id = Column(String, default="")  # HubSpot Contact ID
    hubspot_status = Column(String, default="")  # NEW, CONNECTED, etc.
    smartlead_campaign_id = Column(String, default="")
    smartlead_lead_id = Column(String, default="")
    reply_received = Column(Boolean, default=False)
    
    status = Column(String, default="pending")  # pending, scored, skipped_cold, researched, sequenced, sent, replied, error
    error_message = Column(Text, default="")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    smartlead_campaign_id = Column(String, unique=True, index=True)
    name = Column(String)
    icp_target = Column(Text, default="")
    status = Column(String, default="active")
    total_leads = Column(Integer, default=0)
    sent_count = Column(Integer, default=0)
    open_count = Column(Integer, default=0)
    reply_count = Column(Integer, default=0)
    bounce_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class JobRun(Base):
    __tablename__ = "job_runs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    job_id = Column(String, unique=True, index=True)
    icp = Column(Text, default="{}")
    status = Column(String, default="queued")  # queued, running, completed, failed
    total_discovered = Column(Integer, default=0)
    hot_count = Column(Integer, default=0)
    warm_count = Column(Integer, default=0)
    cold_count = Column(Integer, default=0)
    sequenced_count = Column(Integer, default=0)
    error = Column(Text, default="")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


def init_db():
    Base.metadata.create_all(bind=engine)


def lead_to_dict(l: Lead) -> dict:
    return {
        "id": l.id,
        "name": l.name or "",
        "title": l.title or "",
        "company": l.company or "",
        "email": l.email or "",
        "website": l.website or "",
        "linkedin": l.linkedin or "",
        "score": l.score or 0,
        "score_tier": l.score_tier or "Cold",
        "scoring_breakdown": json.loads(l.scoring_breakdown or "{}"),
        "company_summary": l.company_summary or "",
        "target_customer": l.target_customer or "",
        "pain_points": json.loads(l.pain_points or "[]"),
        "tech_stack": json.loads(l.tech_stack or "[]"),
        "growth_signals": json.loads(l.growth_signals or "[]"),
        "person_research": json.loads(l.person_research or "{}"),
        "research_report": l.research_report or "",
        "personalization_hook": l.personalization_hook or "",
        "email_sequence": json.loads(l.email_sequence or "[]"),
        "avg_eval_score": l.avg_eval_score or 0.0,
        "eval_breakdown": json.loads(l.eval_breakdown or "{}"),
        "contact_id": l.contact_id or "",
        "hubspot_status": l.hubspot_status or "",
        "smartlead_campaign_id": l.smartlead_campaign_id or "",
        "smartlead_lead_id": l.smartlead_lead_id or "",
        "reply_received": bool(l.reply_received),
        "status": l.status or "",
        "error_message": l.error_message or "",
        "created_at": str(l.created_at) if l.created_at else ""
    }


def save_lead(lead_data: dict) -> Lead:
    db = SessionLocal()
    try:
        lead_id = lead_data.get("id")
        record = None
        if lead_id:
            record = db.query(Lead).filter(Lead.id == lead_id).first()
        if not record and lead_data.get("email"):
            record = db.query(Lead).filter(Lead.email == lead_data.get("email")).first()

        if not record:
            record = Lead(id=lead_id or str(uuid.uuid4()))
            db.add(record)

        # Update fields
        record.name = lead_data.get("name", record.name)
        record.title = lead_data.get("title", record.title)
        record.company = lead_data.get("company", record.company)
        record.email = lead_data.get("email", record.email)
        record.website = lead_data.get("website", record.website)
        record.linkedin = lead_data.get("linkedin", record.linkedin)
        record.score = lead_data.get("score", record.score)
        record.score_tier = lead_data.get("score_tier", record.score_tier)
        
        if "scoring_breakdown" in lead_data:
            sb = lead_data["scoring_breakdown"]
            record.scoring_breakdown = json.dumps(sb) if isinstance(sb, (dict, list)) else str(sb)
            
        record.company_summary = lead_data.get("company_summary", record.company_summary)
        record.target_customer = lead_data.get("target_customer", record.target_customer)
        
        if "pain_points" in lead_data:
            pp = lead_data["pain_points"]
            record.pain_points = json.dumps(pp) if isinstance(pp, list) else str(pp)
        if "tech_stack" in lead_data:
            ts = lead_data["tech_stack"]
            record.tech_stack = json.dumps(ts) if isinstance(ts, list) else str(ts)
        if "growth_signals" in lead_data:
            gs = lead_data["growth_signals"]
            record.growth_signals = json.dumps(gs) if isinstance(gs, list) else str(gs)
        if "person_research" in lead_data:
            pr = lead_data["person_research"]
            record.person_research = json.dumps(pr) if isinstance(pr, (dict, list)) else str(pr)
            
        record.research_report = lead_data.get("research_report", record.research_report)
        record.personalization_hook = lead_data.get("personalization_hook", record.personalization_hook)
        
        if "email_sequence" in lead_data:
            seq = lead_data["email_sequence"]
            record.email_sequence = json.dumps(seq) if isinstance(seq, list) else str(seq)
            
        record.avg_eval_score = lead_data.get("avg_eval_score", record.avg_eval_score)
        
        if "eval_breakdown" in lead_data:
            eb = lead_data["eval_breakdown"]
            record.eval_breakdown = json.dumps(eb) if isinstance(eb, (dict, list)) else str(eb)
            
        record.contact_id = lead_data.get("contact_id", record.contact_id)
        record.hubspot_status = lead_data.get("hubspot_status", record.hubspot_status)
        record.smartlead_campaign_id = lead_data.get("smartlead_campaign_id", record.smartlead_campaign_id)
        record.smartlead_lead_id = lead_data.get("smartlead_lead_id", record.smartlead_lead_id)
        
        if "reply_received" in lead_data:
            record.reply_received = bool(lead_data["reply_received"])
            
        record.status = lead_data.get("status", record.status)
        record.error_message = lead_data.get("error_message", record.error_message)

        db.commit()
        db.refresh(record)
        return record
    except Exception as e:
        print(f"DB save error: {e}")
        db.rollback()
        raise e
    finally:
        db.close()


def get_all_leads() -> list[dict]:
    db = SessionLocal()
    try:
        leads = db.query(Lead).order_by(Lead.created_at.desc()).all()
        return [lead_to_dict(l) for l in leads]
    finally:
        db.close()


def get_hot_leads(limit: int = 10) -> list[dict]:
    db = SessionLocal()
    try:
        leads = db.query(Lead).filter(Lead.score_tier == "Hot").order_by(Lead.score.desc()).limit(limit).all()
        return [lead_to_dict(l) for l in leads]
    finally:
        db.close()


def get_lead_by_id(lead_id: str) -> dict | None:
    db = SessionLocal()
    try:
        lead = db.query(Lead).filter(Lead.id == lead_id).first()
        return lead_to_dict(lead) if lead else None
    finally:
        db.close()


def update_lead_status_db(lead_id: str, status: str, hubspot_status: str = None) -> bool:
    db = SessionLocal()
    try:
        lead = db.query(Lead).filter(Lead.id == lead_id).first()
        if not lead:
            # Also try matching by email or contact_id
            lead = db.query(Lead).filter((Lead.email == lead_id) | (Lead.contact_id == lead_id)).first()
        if lead:
            lead.status = status
            if hubspot_status:
                lead.hubspot_status = hubspot_status
            if status.upper() == "REPLIED":
                lead.reply_received = True
            db.commit()
            return True
        return False
    except Exception as e:
        print(f"Error updating lead status: {e}")
        db.rollback()
        return False
    finally:
        db.close()
