import json
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

try:
    from backend.core.config import GROQ_API_KEY, DEFAULT_GROQ_MODEL, FAST_GROQ_MODEL, GROQ_REQUEST_TIMEOUT, MAX_REWRITE_ATTEMPTS, EVAL_PASS_SCORE
    from backend.agents.eval_agent import evaluate_email, count_words
except ModuleNotFoundError:
    from core.config import GROQ_API_KEY, DEFAULT_GROQ_MODEL, FAST_GROQ_MODEL, GROQ_REQUEST_TIMEOUT, MAX_REWRITE_ATTEMPTS, EVAL_PASS_SCORE
    from agents.eval_agent import evaluate_email, count_words


def get_llm():
    if not GROQ_API_KEY:
        return None
    try:
        return ChatGroq(api_key=GROQ_API_KEY, model=DEFAULT_GROQ_MODEL, temperature=0.3, request_timeout=GROQ_REQUEST_TIMEOUT)
    except Exception as e:
        print(f"Error initializing ChatGroq in sequence writer: {e}")
        return None


def generate_single_email_draft(step: int, lead: dict) -> dict:
    name = (lead.get("name") or "there").split()[0]
    company = lead.get("company", "your team")
    title = lead.get("title", "")
    hook = lead.get("personalization_hook", f"your focus as {title}")
    proof = lead.get("synthesized_report", {}).get("resonance_proof_point", "helping B2B SaaS teams lift pipeline velocity by 3x")

    llm = None if lead.get("disable_llm") else get_llm()
    if not llm:
        if step == 1:
            return {
                "step": 1,
                "type": "pattern_interrupt",
                "day": 1,
                "subject": f"quick thought on {company}'s revenue workflow",
                "body": f"Hi {name},\n\nNoticed {company}'s recent growth signals and your focus as {title}.\n\nGiven the focus on SDR efficiency, are you currently evaluating automated lead scoring to prioritize outbound?\n\nBest,\nAlex",
                "preview": f"Noticed {company}'s recent growth signals..."
            }
        elif step == 2:
            return {
                "step": 2,
                "type": "value_proof",
                "day": 3,
                "subject": f"how a peer SaaS team lifted pipeline 3.4x",
                "body": f"Hi {name},\n\nFollowing up on my note. We recently helped a high-growth SaaS team automate multi-agent lead research, saving 15 hours weekly per SDR while boosting qualified meetings by 40%.\n\nOpen to seeing the 2-minute breakdown?\n\nBest,\nAlex",
                "preview": "We recently helped a high-growth SaaS team..."
            }
        else:
            return {
                "step": 3,
                "type": "breakup",
                "day": 7,
                "subject": f"closing the loop for {company}",
                "body": f"Hi {name},\n\nLast note from me. If optimizing outbound intelligence isn't a priority for {company} this quarter, no worries at all.\n\nWish you and the team continued momentum.\n\nBest,\nAlex",
                "preview": "Last note from me. If optimizing outbound..."
            }

    step_instructions = {
        1: """Step 1 — Pattern Interrupt (Day 1 Send):
- Hyper-specific observation referencing their recent news, tech stack, or role mandate.
- ZERO sales pitch, ZERO brochure language.
- Under 60 words total.
- Exactly one low-friction question at the end.""",
        2: """Step 2 — Value Proof (Day 3 Send):
- Reference a tangible outcome, case study, or metric relevant to their pain points.
- Soft, respectful CTA (e.g. 'Worth a 2-minute look?' or 'Would this be relevant to explore?').
- Under 80 words total.""",
        3: """Step 3 — Breakup (Day 7 Send):
- Short, human, graceful exit.
- 'Last one from me — if timing is off, no worries.'
- Under 40 words total."""
    }

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an elite B2B Cold Email Copywriter. Write a hyper-personalized email step according to strict instructions:
{step_guidelines}

Respond ONLY with raw JSON:
{{
    "subject": "low-case engaging subject line",
    "body": "Hi {name},\\n\\n[Email body here]\\n\\nBest,\\nAlex",
    "preview": "First 8-12 words teaser"
}}"""),
        ("human", """Prospect: {name} ({title}) @ {company}
Company Mandate: {summary}
Pain Points: {pain_points}
Personalization Hook: {hook}
Resonance Proof Point: {proof}
What NOT to say: {what_not_to_say}""")
    ])

    synth = lead.get("synthesized_report", {})
    chain = prompt | llm | StrOutputParser()
    try:
        raw = chain.invoke({
            "step_guidelines": step_instructions.get(step, step_instructions[1]),
            "name": name,
            "title": title,
            "company": company,
            "summary": lead.get("company_summary", ""),
            "pain_points": json.dumps(lead.get("pain_points", [])),
            "hook": hook,
            "proof": proof,
            "what_not_to_say": synth.get("what_not_to_say", "Avoid generic templates")
        })

        clean_text = raw.strip()
        if "```" in clean_text:
            clean_text = clean_text.split("```")[1]
            if clean_text.startswith("json"):
                clean_text = clean_text[4:]
            clean_text = clean_text.strip()

        data = json.loads(clean_text)
        return {
            "step": step,
            "type": ["pattern_interrupt", "value_proof", "breakup"][step - 1],
            "day": [1, 3, 7][step - 1],
            "subject": data.get("subject", f"thought for {company}"),
            "body": data.get("body", ""),
            "preview": data.get("preview", data.get("body", "")[:60])
        }
    except Exception as e:
        print(f"Error drafting email step {step}: {e}")
        # fallback
        return generate_single_email_draft(step, {**lead, "disable_llm": True})


def rewrite_email_with_guardrail(email: dict, eval_result: dict, step: int, lead: dict) -> dict:
    """
    Auto-rewrites an email incorporating diagnostic feedback from the evaluation judge.
    """
    print(f"    [Guardrail Triggered] Rewriting Step {step} (Score: {eval_result.get('score')}/100)...")
    llm = get_llm()
    if not llm:
        return email

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a Master Copywriting Editor. The previous email draft failed quality evaluation.
Rewrite the email to fix all issues highlighted in the critique while keeping the core message strong.

Critique & Rules to follow:
{critique}

Respond ONLY with valid JSON:
{{
    "subject": "...",
    "body": "Hi {name},\\n\\n...",
    "preview": "..."
}}"""),
        ("human", """Prospect: {name} @ {company} ({title})
Previous Email Draft:
Subject: {subject}
Body:
{body}""")
    ])

    chain = prompt | llm | StrOutputParser()
    try:
        raw = chain.invoke({
            "critique": eval_result.get("critique", "Make it shorter and more personalized."),
            "name": (lead.get("name") or "there").split()[0],
            "company": lead.get("company", ""),
            "title": lead.get("title", ""),
            "subject": email.get("subject", ""),
            "body": email.get("body", "")
        })
        clean = raw.strip()
        if "```" in clean:
            clean = clean.split("```")[1]
            if clean.startswith("json"):
                clean = clean[4:]
            clean = clean.strip()
        updated = json.loads(clean)
        email["subject"] = updated.get("subject", email["subject"])
        email["body"] = updated.get("body", email["body"])
        email["preview"] = updated.get("preview", email["preview"])
    except Exception as e:
        print(f"Rewrite error: {e}")

    return email


def generate_sequence(lead: dict) -> dict:
    """
    Generates a full 3-email sequence with eval verification and auto-rewrite guardrails.
    """
    print(f"\n=== [AGENT 4 & 5] SEQUENCE WRITER & EVAL AGENT ===")
    print(f"Drafting 3-email sequence for: {lead.get('name')} @ {lead.get('company')}")

    sequence = []
    total_eval_score = 0
    total_rewrites = 0

    for step_num in [1, 2, 3]:
        # 1. Generate initial draft
        email = generate_single_email_draft(step_num, lead)
        
        # 2. Run initial eval
        eval_result = evaluate_email(email, step_num, lead)
        rewrites_done = 0

        # 3. Guardrail Loop: Auto-rewrite if score < EVAL_PASS_SCORE (max 2 attempts)
        while not eval_result.get("passed", False) and rewrites_done < MAX_REWRITE_ATTEMPTS:
            rewrites_done += 1
            total_rewrites += 1
            email = rewrite_email_with_guardrail(email, eval_result, step_num, lead)
            eval_result = evaluate_email(email, step_num, lead)

        email["eval"] = eval_result
        email["rewrites_count"] = rewrites_done
        sequence.append(email)
        total_eval_score += eval_result.get("score", 0)
        
        print(f"  Step {step_num} ({email['type']}): Eval Score = {eval_result.get('score')}/100 | Rewrites = {rewrites_done}")

    avg_score = round(total_eval_score / 3, 1)
    print(f"Sequence generated successfully! Average Eval Score: {avg_score}/100\n")

    return {
        **lead,
        "email_sequence": sequence,
        "avg_eval_score": avg_score,
        "eval_breakdown": {
            "avg_score": avg_score,
            "total_rewrites": total_rewrites,
            "step_scores": [s["eval"].get("score", 0) for s in sequence]
        }
    }


if __name__ == "__main__":
    sample = {
        "name": "Sarah Jenkins",
        "title": "VP of Revenue Operations",
        "company": "Veloce Cloud",
        "personalization_hook": "Veloce Cloud's recent sales team expansion",
        "company_summary": "Veloce Cloud provides enterprise cloud orchestration solutions.",
        "pain_points": ["Manual SDR research bottlenecks", "Fragmented CRM data"]
    }
    res = generate_sequence(sample)
    print(json.dumps(res.get("email_sequence"), indent=2))
