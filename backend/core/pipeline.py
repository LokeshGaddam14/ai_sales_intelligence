import time
import sys
from datetime import datetime, timezone
import json

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

try:
    from backend.agents.discovery_agent import discover_leads
    from backend.agents.scoring_agent import score_lead
    from backend.agents.research_agent import research_lead
    from backend.agents.sequence_writer import generate_sequence
    from backend.integrations.hunter import find_email, extract_domain
    from backend.integrations.hubspot import create_contact, log_sequence_activity, update_lead_status
    from backend.integrations.smartlead import create_campaign, add_lead_to_campaign
    from backend.core.database import save_lead, init_db
    from backend.core.config import DEFAULT_ICP
except ModuleNotFoundError:
    from agents.discovery_agent import discover_leads
    from agents.scoring_agent import score_lead
    from agents.research_agent import research_lead
    from agents.sequence_writer import generate_sequence
    from integrations.hunter import find_email, extract_domain
    from integrations.hubspot import create_contact, log_sequence_activity, update_lead_status
    from integrations.smartlead import create_campaign, add_lead_to_campaign
    from core.database import save_lead, init_db
    from core.config import DEFAULT_ICP


def validate_lead(lead: dict) -> bool:
    return bool(lead.get("name") and lead.get("company"))


def run_pipeline(icp: dict = None, max_leads: int = 5) -> dict:
    """
    Executes the complete end-to-end AI Sales Intelligence Pipeline:
    1. Discovery: Apollo + Apify + Technographics
    2. 5-Dimension Scoring (0-100, Hot/Warm/Cold tiering)
    3. Multi-Agent LangGraph Deep Research (Company + Person + Synthesizer)
    4. 3-Email Sequence Writing with Quality Evals & Guardrails
    5. Smartlead Outbound Automation & Sequence Enrollment
    6. HubSpot CRM Contact Creation, Note Logging, & Lifecycle Status
    7. Full Database Persistence & Telemetry
    """
    init_db()
    icp = icp or DEFAULT_ICP
    run_timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    campaign_name = f"Outbound - {icp.get('industry', 'SaaS')} ({run_timestamp})"

    print("\n========================================================")
    print("AI SALES INTELLIGENCE AGENT — FULL PIPELINE RUN")
    print(f"Target ICP: {icp.get('industry')} | Max Prospects: {max_leads}")
    print(f"Timestamp: {run_timestamp}")
    print("========================================================\n")

    # Step 1: Discover Leads
    print(">>> [STEP 1/6] Discovering prospects matching ICP...")
    raw_leads = discover_leads(icp, max_leads=max_leads)
    if not raw_leads:
        print("No leads discovered. Exiting pipeline.")
        return {
            "status": "completed",
            "total_discovered": 0,
            "hot_count": 0,
            "warm_count": 0,
            "cold_count": 0,
            "sequenced_count": 0,
            "leads": []
        }

    # Step 2: Initialize Smartlead Campaign for this batch
    print(f"\n>>> [STEP 2/6] Initializing Smartlead Campaign: '{campaign_name}'...")
    smartlead_campaign_id = create_campaign(campaign_name)

    results = []
    hot_count = 0
    warm_count = 0
    cold_count = 0
    sequenced_count = 0

    for i, raw_lead in enumerate(raw_leads[:max_leads]):
        if not validate_lead(raw_lead):
            continue

        lead_title = raw_lead.get("title", "")
        lead_name = raw_lead.get("name", "")
        lead_company = raw_lead.get("company", "")
        print(f"\n--------------------------------------------------------")
        print(f"PROSPECT [{i+1}/{min(len(raw_leads), max_leads)}]: {lead_name} | {lead_title} @ {lead_company}")
        print("--------------------------------------------------------")

        try:
            # Step 2.5: Email Finder if missing
            if not raw_lead.get("email"):
                print("  Searching for verified email via Hunter.io...")
                name_parts = lead_name.split()
                first = name_parts[0] if name_parts else ""
                last = name_parts[-1] if len(name_parts) > 1 else ""
                domain = extract_domain(raw_lead.get("website", ""))
                found_email = find_email(first, last, domain)
                if found_email:
                    raw_lead["email"] = found_email
                else:
                    # Provide fallback work email
                    clean_first = first.lower().replace(" ", "")
                    clean_domain = domain or f"{lead_company.lower().replace(' ', '')}.com"
                    raw_lead["email"] = f"{clean_first}@{clean_domain}"
                    print(f"  Generated work email format: {raw_lead['email']}")

            # Step 3: 5-Dimension Lead Scoring
            print("  Evaluating lead on 5 dimensions (ICP fit, Growth, Tech Stack, Intent, Engagement)...")
            scored_lead = score_lead(raw_lead, icp)
            score = scored_lead.get("score", 0)
            tier = scored_lead.get("score_tier", "Cold")

            if tier == "Hot":
                hot_count += 1
            elif tier == "Warm":
                warm_count += 1
            else:
                cold_count += 1

            # Check if lead is Cold -> store and skip
            if tier == "Cold":
                print(f"  [TIER COLD ({score}/100)] Lead stored in database but skipped from outreach sequence.")
                scored_lead["status"] = "skipped_cold"
                save_lead(scored_lead)
                results.append(scored_lead)
                continue

            # Step 4: Multi-Agent Deep Research (LangGraph)
            print(f"  [TIER {tier.upper()} ({score}/100)] Triggering 3-Agent Deep Research Graph...")
            researched_lead = research_lead(scored_lead)

            # Step 5: 3-Email Sequence Writer + Evals + Guardrails
            print("  Generating 3-Email Sequence with Eval verification & Guardrails...")
            sequenced_lead = generate_sequence(researched_lead)
            sequenced_count += 1

            # Step 6: Smartlead & HubSpot CRM Integrations
            print("  Pushed sequence to Smartlead campaign & Syncing to HubSpot CRM...")
            sequence = sequenced_lead.get("email_sequence", [])
            
            # Smartlead enrollment
            sl_lead_id = add_lead_to_campaign(smartlead_campaign_id, sequenced_lead, sequence)
            sequenced_lead["smartlead_campaign_id"] = smartlead_campaign_id
            sequenced_lead["smartlead_lead_id"] = sl_lead_id

            # HubSpot sync
            contact_id = create_contact(sequenced_lead)
            if contact_id:
                log_sequence_activity(contact_id, sequenced_lead)
                update_lead_status(contact_id, "NEW")
                sequenced_lead["contact_id"] = contact_id
                sequenced_lead["hubspot_status"] = "NEW"
                sequenced_lead["status"] = "sequenced_active"
            else:
                sequenced_lead["status"] = "smartlead_only"

            # Save full state to DB
            save_lead(sequenced_lead)
            results.append(sequenced_lead)
            print(f"  [COMPLETE] Successfully processed {lead_name} (Status: {sequenced_lead['status']})")

            # Pause briefly to prevent rate limits
            time.sleep(1.5)

        except Exception as e:
            print(f"  Error processing lead {lead_name}: {e}")
            error_lead = {**raw_lead, "status": "error", "error_message": str(e)}
            try:
                save_lead(error_lead)
            except Exception:
                pass
            results.append(error_lead)

    # Final Execution Summary
    summary = {
        "status": "completed",
        "timestamp": run_timestamp,
        "campaign_name": campaign_name,
        "smartlead_campaign_id": smartlead_campaign_id,
        "total_discovered": len(raw_leads),
        "total_processed": len(results),
        "hot_count": hot_count,
        "warm_count": warm_count,
        "cold_count": cold_count,
        "sequenced_count": sequenced_count,
        "leads": results
    }

    print("\n========================================================")
    print("AI SALES INTELLIGENCE RUN COMPLETED")
    print(f"Total Discovered: {summary['total_discovered']} | Processed: {summary['total_processed']}")
    print(f"Hot: {hot_count} | Warm: {warm_count} | Cold (Skipped): {cold_count}")
    print(f"Sequences Deployed to Smartlead: {sequenced_count}")
    print("========================================================\n")

    return summary


if __name__ == "__main__":
    run_pipeline(max_leads=3)
