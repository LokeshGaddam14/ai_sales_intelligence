import time
import sys
import json
from datetime import datetime, timezone

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

try:
    from backend.agents.discovery_agent import discover_leads
    from backend.agents.scoring_agent import score_lead
    from backend.agents.research_agent import research_lead
    from backend.agents.sequence_writer import generate_sequence
    from backend.integrations.hunter import find_email, extract_domain
    from backend.integrations.hubspot import create_contact, log_sequence_activity, update_lead_status
    from backend.integrations.instantly import create_campaign, add_lead_to_campaign
    from backend.core.database import save_lead, init_db
    from backend.core.config import DEFAULT_ICP, AUTO_PUSH_TO_CAMPAIGN
except ModuleNotFoundError:
    from agents.discovery_agent import discover_leads
    from agents.scoring_agent import score_lead
    from agents.research_agent import research_lead
    from agents.sequence_writer import generate_sequence
    from integrations.hunter import find_email, extract_domain
    from integrations.hubspot import create_contact, log_sequence_activity, update_lead_status
    from integrations.instantly import create_campaign, add_lead_to_campaign
    from core.database import save_lead, init_db
    from core.config import DEFAULT_ICP, AUTO_PUSH_TO_CAMPAIGN


def validate_lead(lead: dict) -> bool:
    return bool(lead.get("name") and lead.get("company"))


def run_pipeline(icp: dict = None, max_leads: int = 3) -> dict:
    init_db()
    icp = icp or DEFAULT_ICP
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    campaign_name = f"Outbound - {icp.get('industry', 'SaaS')} ({timestamp})"

    print("\n========================================")
    print("SALES INTELLIGENCE AGENT — PIPELINE RUN")
    print(f"ICP: {icp.get('industry')} | Max Leads: {max_leads}")
    print(f"Timestamp: {timestamp}")
    print("========================================\n")

    # STEP 1 — Discover
    print(">>> STEP 1: Discovering leads...")
    raw_leads = discover_leads(icp, max_leads=max_leads)
    if not raw_leads:
        print("No leads found. Exiting.")
        return {"status": "completed", "total_discovered": 0, "leads": []}

    # STEP 2 — Create Instantly campaign (only if auto-push is enabled)
    campaign_id = ""
    if AUTO_PUSH_TO_CAMPAIGN:
        print(f"\n>>> STEP 2: Creating Instantly campaign: {campaign_name}")
        campaign_id = create_campaign(campaign_name)
        if str(campaign_id).startswith("inst_camp_"):
            print("  WARNING: Instantly returned a placeholder campaign id. Nothing will be pushed.")
            campaign_id = ""
    else:
        print("\n>>> STEP 2: skipped (AUTO_PUSH_TO_CAMPAIGN is off, leads stop at ready_for_review)")

    results = []
    hot_count = warm_count = cold_count = sequenced_count = 0

    for i, raw_lead in enumerate(raw_leads):
        if not validate_lead(raw_lead):
            continue

        name = raw_lead.get("name")
        company = raw_lead.get("company")

        print(f"\n--- Lead {i+1}/{len(raw_leads)}: {name} @ {company} ---")

        try:
            # STEP 3 — Email finder
            if not raw_lead.get("email"):
                print("  Finding email via Hunter.io...")
                parts = name.split()
                first = parts[0] if parts else ""
                last = parts[-1] if len(parts) > 1 else ""
                domain = extract_domain(raw_lead.get("website", ""))
                email = find_email(first, last, domain)
                raw_lead["email"] = email

            # STEP 4 — Score
            print("  Scoring lead...")
            scored = score_lead(raw_lead, icp)
            score = scored.get("score", 0)
            tier = scored.get("score_tier", "Cold")

            if tier == "Hot":
                hot_count += 1
            elif tier == "Warm":
                warm_count += 1
            else:
                cold_count += 1

            if tier == "Cold":
                print(f"  Cold lead ({score}/100) — storing and skipping")
                scored["status"] = "skipped_cold"
                save_lead(scored)
                results.append(scored)
                continue

            # STEP 5 — Deep Research
            print(f"  [{tier} — {score}/100] Running 3-agent deep research...")
            researched = research_lead(scored)
            if not researched.get("research_ok"):
                print(f"  Research failed ({researched.get('research_error')}). Not writing emails from missing context.")
                researched["status"] = "research_failed"
                save_lead(researched)
                results.append(researched)
                continue

            # STEP 6 — Generate sequence
            print("  Generating 3-email sequence with evals...")
            sequenced = generate_sequence(researched)
            sequenced_count += 1

            # STEP 7 — Human review gate. Push only when explicitly enabled AND every email passed.
            sequence = sequenced.get("email_sequence", [])
            if sequenced.get("sequence_needs_review"):
                sequenced["status"] = "needs_review"
                save_lead(sequenced)
                results.append(sequenced)
                continue
            if not (AUTO_PUSH_TO_CAMPAIGN and campaign_id):
                sequenced["status"] = "ready_for_review"
                save_lead(sequenced)
                results.append(sequenced)
                continue
            print("  Pushing to Instantly campaign...")
            instantly_lead_id = add_lead_to_campaign(campaign_id, sequenced, sequence)
            sequenced["instantly_campaign_id"] = campaign_id
            sequenced["instantly_lead_id"] = instantly_lead_id

            # STEP 8 — HubSpot sync
            print("  Syncing to HubSpot...")
            contact_id = create_contact(sequenced)
            if contact_id:
                log_sequence_activity(contact_id, sequenced)
                update_lead_status(contact_id, "NEW")
                sequenced["contact_id"] = contact_id

            sequenced["status"] = "sequenced_active"
            save_lead(sequenced)
            results.append(sequenced)
            print(f"  Done: {name} — sequenced_active")

            time.sleep(1.5)

        except Exception as e:
            print(f"  Error on {name}: {e}")
            error_lead = {**raw_lead, "status": "error", "error_message": str(e)}
            save_lead(error_lead)
            results.append(error_lead)

    # Summary
    summary = {
        "status": "completed",
        "timestamp": timestamp,
        "campaign_name": campaign_name,
        "instantly_campaign_id": campaign_id,
        "total_discovered": len(raw_leads),
        "total_processed": len(results),
        "hot_count": hot_count,
        "warm_count": warm_count,
        "cold_count": cold_count,
        "sequenced_count": sequenced_count,
        "leads": results
    }

    print("\n========================================")
    print("PIPELINE COMPLETE")
    print(f"Discovered: {len(raw_leads)} | Processed: {len(results)}")
    print(f"Hot: {hot_count} | Warm: {warm_count} | Cold: {cold_count}")
    print(f"Sequences written: {sequenced_count} | pushed to Instantly: {'yes' if AUTO_PUSH_TO_CAMPAIGN and campaign_id else 'no (review gate on)'}")
    print("========================================\n")

    return summary


if __name__ == "__main__":
    run_pipeline(max_leads=3)
