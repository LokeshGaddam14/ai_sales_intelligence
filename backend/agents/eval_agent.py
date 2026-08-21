import json
import re
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

try:
    from backend.core.config import GROQ_API_KEY, DEFAULT_GROQ_MODEL, FAST_GROQ_MODEL, GROQ_REQUEST_TIMEOUT, EVAL_PASS_SCORE
except ModuleNotFoundError:
    from core.config import GROQ_API_KEY, DEFAULT_GROQ_MODEL, FAST_GROQ_MODEL, GROQ_REQUEST_TIMEOUT, EVAL_PASS_SCORE


def get_llm():
    if not GROQ_API_KEY:
        return None
    try:
        return ChatGroq(api_key=GROQ_API_KEY, model=DEFAULT_GROQ_MODEL, temperature=0.1, request_timeout=GROQ_REQUEST_TIMEOUT)
    except Exception as e:
        print(f"Error initializing ChatGroq in eval agent: {e}")
        return None


STEP_CONSTRAINTS = {
    1: {"max_words": 65, "name": "Pattern Interrupt", "focus": "hyper-specific observation, zero pitch, soft question"},
    2: {"max_words": 85, "name": "Value Proof", "focus": "relevant metric/case study, soft CTA"},
    3: {"max_words": 45, "name": "Breakup", "focus": "short, direct, respectful closing"}
}


def count_words(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text or ""))


def rule_based_eval(email: dict, step_num: int, lead: dict) -> dict:
    """
    Fast deterministic heuristic evaluation fallback.
    """
    body = email.get("body", "")
    subject = email.get("subject", "")
    word_count = count_words(body)
    constraints = STEP_CONSTRAINTS.get(step_num, {"max_words": 75})

    # 1. Length Check (0-10)
    max_w = constraints["max_words"]
    if word_count <= max_w:
        length_score = 10
        length_feedback = f"Within word count limit ({word_count}/{max_w} words)."
    elif word_count <= max_w + 15:
        length_score = 6
        length_feedback = f"Slightly long ({word_count}/{max_w} words). Trim words."
    else:
        length_score = 3
        length_feedback = f"Too long ({word_count}/{max_w} words). Must be shortened."

    # 2. Personalization Check (0-10)
    lead_name = (lead.get("name") or "").split()[0].lower()
    company = (lead.get("company") or "").lower()
    body_lower = body.lower()
    
    personalized_matches = 0
    if lead_name and lead_name in body_lower:
        personalized_matches += 1
    if company and company in body_lower:
        personalized_matches += 1
    if any(p.lower() in body_lower for p in lead.get("pain_points", [])):
        personalized_matches += 1
    if lead.get("personalization_hook", "").lower() in body_lower:
        personalized_matches += 1

    if personalized_matches >= 2:
        pers_score = 9
        pers_feedback = "Strong contextual personalization referencing company/role details."
    elif personalized_matches == 1:
        pers_score = 7
        pers_feedback = "Moderate personalization. Add more specific company context."
    else:
        pers_score = 4
        pers_feedback = "Lacks distinctive personalization. Sounds like a generic template."

    # 3. CTA Check (0-10)
    question_count = body.count("?")
    if question_count == 1:
        cta_score = 10
        cta_feedback = "Exactly one clean, friction-free call to action."
    elif question_count == 2:
        cta_score = 7
        cta_feedback = "Two questions found. Keep it to a single low-friction ask."
    elif question_count == 0:
        cta_score = 3
        cta_feedback = "Missing a clear next step or question."
    else:
        cta_score = 4
        cta_feedback = "Too many questions. Confusing for the reader."

    total_score = int(round((length_score + pers_score + cta_score) * (100 / 30)))
    passed = total_score >= EVAL_PASS_SCORE

    return {
        "score": total_score,
        "passed": passed,
        "word_count": word_count,
        "breakdown": {
            "length": {"score": length_score, "feedback": length_feedback},
            "personalization": {"score": pers_score, "feedback": pers_feedback},
            "cta": {"score": cta_score, "feedback": cta_feedback}
        },
        "critique": f"Length: {length_feedback} | Personalization: {pers_feedback} | CTA: {cta_feedback}"
    }


def evaluate_email(email: dict, step_num: int, lead: dict) -> dict:
    """
    Evaluates cold email quality on Length, Personalization, and CTA clarity.
    Returns score (0-100), pass/fail boolean, and critique.
    """
    body = email.get("body", "")
    subject = email.get("subject", "")
    constraints = STEP_CONSTRAINTS.get(step_num, {"max_words": 75, "name": f"Step {step_num}", "focus": "Cold outreach"})

    llm = None if lead.get("disable_llm") else get_llm()
    if not llm:
        return rule_based_eval(email, step_num, lead)

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a rigorous Cold Email Quality & Eval Judge.
Score this outbound email across exactly 3 categories (0-10 points each):
1. length_check (0-10): Max allowed words is {max_words}. Penalize heavily if bloated.
2. personalization_check (0-10): Does it cite specific observations about {company} or {name}'s role? Reject generic corporate fluff.
3. cta_check (0-10): Is there exactly one low-friction, natural question/next step?

Total score = (length + personalization + cta) * (100 / 30) -> 0 to 100.
Pass criteria: Total Score >= 70.

Respond ONLY with valid JSON:
{{
    "score": 85,
    "passed": true,
    "breakdown": {{
        "length": {{"score": 9, "feedback": "..."}},
        "personalization": {{"score": 9, "feedback": "..."}},
        "cta": {{"score": 8, "feedback": "..."}}
    }},
    "critique": "Specific instructions on what to improve if rewriting."
}}"""),
        ("human", """Prospect: {name} @ {company} ({title})
Research Context: {hook}
Target Email (Step {step}: {step_name}):
Subject: {subject}
Body:
{body}""")
    ])

    chain = prompt | llm | StrOutputParser()
    try:
        raw = chain.invoke({
            "max_words": constraints["max_words"],
            "company": lead.get("company", ""),
            "name": lead.get("name", ""),
            "title": lead.get("title", ""),
            "hook": lead.get("personalization_hook", ""),
            "step": step_num,
            "step_name": constraints["name"],
            "subject": subject,
            "body": body
        })
        text = raw.strip()
        if "```" in text:
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
            text = text.strip()
        eval_result = json.loads(text)
        
        # Ensure consistency
        eval_result["word_count"] = count_words(body)
        eval_result["passed"] = eval_result.get("score", 0) >= EVAL_PASS_SCORE
        return eval_result

    except Exception as e:
        print(f"LLM Eval failed ({e}), using heuristic eval...")
        return rule_based_eval(email, step_num, lead)


if __name__ == "__main__":
    sample_lead = {"name": "David Thorne", "company": "PulseMetrics", "title": "Head of Growth", "personalization_hook": "Series A funding"}
    sample_email = {
        "subject": "quick thought on PulseMetrics growth",
        "body": "Hi David,\n\nSaw PulseMetrics' recent $12M Series A announcement—congrats. Given your focus on scaling outbound SDR productivity, are you exploring AI for lead scoring this quarter?\n\nBest,\nAlex"
    }
    res = evaluate_email(sample_email, 1, sample_lead)
    print(json.dumps(res, indent=2))
