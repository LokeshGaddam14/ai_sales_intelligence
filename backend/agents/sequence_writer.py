import json
import sys
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate

try:
    from backend.core.config import GROQ_API_KEY, DEFAULT_GROQ_MODEL, SENDER_PROOF_POINT
    from backend.agents.eval_agent import evaluate_email
    from backend.agents.scoring_agent import parse_json
except ModuleNotFoundError:
    from core.config import GROQ_API_KEY, DEFAULT_GROQ_MODEL, SENDER_PROOF_POINT
    from agents.eval_agent import evaluate_email
    from agents.scoring_agent import parse_json

MAX_REWRITE_ATTEMPTS = 2
EVAL_PASS_SCORE = 70


def get_llm():
    return ChatGroq(
        api_key=GROQ_API_KEY,
        model=DEFAULT_GROQ_MODEL,
        temperature=0.3
    )


def write_single_email(step: int, lead: dict, feedback: str = "") -> dict:
    name = lead.get("name", "there").split()[0]
    company = lead.get("company", "your company")
    synthesized = lead.get("synthesized_report", {})
    hook = synthesized.get("personalization_hook", "")
    pain = synthesized.get("primary_pain_point", "")
    # Proof comes from YOUR config (SENDER_PROOF_POINT), never from a model. Empty = make no result claim.
    proof = SENDER_PROOF_POINT
    angle = synthesized.get("recommended_angle", "")

    templates = {
        1: {
            "type": "pattern_interrupt",
            "day": 1,
            "instructions": f"""Write Email 1 — Pattern Interrupt.
Rules:
- Reference the personalization hook naturally: {hook}
- One specific question at the end — no pitch
- Max 60 words in body
- No "I hope this finds you well" or similar openers
- Sound like a peer, not a vendor
{f'Previous version had these issues: {feedback}. Fix them.' if feedback else ''}"""
        },
        2: {
            "type": "value_proof",
            "day": 3,
            "instructions": f"""Write Email 2 — Value Proof.
Rules:
- Reference the primary pain point: {pain}
- {f'You may cite exactly this real result and nothing else: {proof}' if proof else 'Do NOT claim any result, statistic or customer. Instead say concretely what you would build for them.'}
- Soft CTA — "worth a quick chat?" or similar
- Max 80 words in body
- Follow up naturally from Email 1
{f'Previous version had these issues: {feedback}. Fix them.' if feedback else ''}"""
        },
        3: {
            "type": "breakup",
            "day": 7,
            "instructions": f"""Write Email 3 — Breakup email.
Rules:
- Short, human, no hard sell
- Acknowledge it might not be the right time
- Leave the door open
- Max 40 words in body
- One line CTA maximum
{f'Previous version had these issues: {feedback}. Fix them.' if feedback else ''}"""
        }
    }

    config = templates[step]

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an expert B2B cold email copywriter.
{instructions}

Respond ONLY in this exact JSON format:
{{
    "subject": "",
    "body": "",
    "preview": ""
}}"""),
        ("human", "Write this email for: {name} at {company}")
    ])

    chain = prompt | get_llm()
    response = chain.invoke({
        "instructions": config["instructions"],
        "name": name,
        "company": company
    })

    draft = parse_json(response.content)
    if not draft.get("body"):
        # No generic stand-in email: an empty draft is flagged and never pushed anywhere.
        return {"step": step, "type": config["type"], "day": config["day"],
                "subject": "", "body": "", "preview": "", "failed": True}

    return {
        "step": step,
        "type": config["type"],
        "day": config["day"],
        "subject": draft.get("subject", ""),
        "body": draft.get("body", ""),
        "preview": draft.get("preview", "")
    }


def generate_sequence(lead: dict) -> dict:
    """
    Generates a 3-email sequence with eval checking and auto-rewrite guardrail.
    """
    print(f"\n  Writing 3-email sequence for {lead.get('name')} @ {lead.get('company')}")
    sequence = []

    for step in [1, 2, 3]:
        print(f"  Writing Email {step}...")
        feedback = ""
        email = None

        for attempt in range(MAX_REWRITE_ATTEMPTS + 1):
            draft = write_single_email(step, lead, feedback)
            if draft.get("failed"):
                draft["eval_score"], draft["eval_feedback"] = 0, "model returned no usable email"
                if attempt == MAX_REWRITE_ATTEMPTS:
                    email = draft
                continue
            eval_result = evaluate_email(draft)
            draft["eval_score"] = eval_result["eval_score"]
            draft["eval_feedback"] = eval_result["feedback"]

            if eval_result["passed"]:
                print(f"  Email {step} passed eval — score: {eval_result['eval_score']}/100")
                email = draft
                break
            else:
                feedback = eval_result["feedback"]
                if attempt < MAX_REWRITE_ATTEMPTS:
                    print(f"  Email {step} failed eval ({eval_result['eval_score']}/100) — rewriting. Issue: {feedback}")
                else:
                    print(f"  Email {step} flagged for manual review after {MAX_REWRITE_ATTEMPTS} attempts")
                    draft["flagged"] = True
                    email = draft

        sequence.append(email)

    needs_review = any(e.get("flagged") or e.get("failed") for e in sequence)
    return {**lead, "email_sequence": sequence, "sequence_needs_review": needs_review}


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

    test_lead = {
        "name": "Crawford How",
        "title": "Sales Representative",
        "company": "Vendella",
        "synthesized_report": {
            "personalization_hook": "Vendella lists a portal for real-time stock visibility.",
            "primary_pain_point": "Lack of real-time inventory visibility that slows quoting.",
            "recommended_angle": "Position as a sales-enablement partner that plugs into their portal."
        }
    }

    result = generate_sequence(test_lead)

    print("\n--- 3-EMAIL SEQUENCE ---")
    for email in result["email_sequence"]:
        print(f"\nEmail {email['step']} ({email['type']}) — Day {email['day']}")
        print(f"Subject: {email['subject']}")
        print(f"Eval Score: {email['eval_score']}/100")
        print(f"Body:\n{email['body']}")
