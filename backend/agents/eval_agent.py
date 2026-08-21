def count_words(text: str) -> int:
    return len(text.split())


def evaluate_email(email: dict) -> dict:
    """
    Evaluates a single email on 3 dimensions, each 0-10:
    1. Length — is it within word limit for its type?
    2. Personalization — does it reference something specific?
    3. CTA — is there exactly one clear next step?
    Total = 0-30, normalized to 0-100.
    """
    body = email.get("body", "")
    step = email.get("step", 1)
    word_count = count_words(body)

    # 1. Length check
    limits = {1: 80, 2: 100, 3: 50}
    limit = limits.get(step, 80)
    if word_count <= limit:
        length_score = 10
    elif word_count <= limit + 20:
        length_score = 6
    else:
        length_score = 2

    # 2. Personalization check
    generic_phrases = [
        "i hope this finds you",
        "i wanted to reach out",
        "my name is",
        "we help companies like yours",
        "i came across your profile",
        "touching base"
    ]
    body_lower = body.lower()
    generic_hits = sum(1 for p in generic_phrases if p in body_lower)

    if generic_hits == 0 and len(body) > 50:
        personalization_score = 10
    elif generic_hits == 1:
        personalization_score = 6
    else:
        personalization_score = 2

    # 3. CTA check
    cta_phrases = [
        "15 min", "15-min", "quick call", "open to", "worth a chat",
        "reply", "let me know", "interested", "would you", "worth exploring"
    ]
    cta_hits = sum(1 for p in cta_phrases if p in body_lower)

    if cta_hits == 1:
        cta_score = 10
    elif cta_hits == 0:
        cta_score = 3
    else:
        cta_score = 6

    raw_total = length_score + personalization_score + cta_score
    normalized = round((raw_total / 30) * 100)

    return {
        "eval_score": normalized,
        "passed": normalized >= 70,
        "length_score": length_score,
        "personalization_score": personalization_score,
        "cta_score": cta_score,
        "word_count": word_count,
        "feedback": _build_feedback(length_score, personalization_score, cta_score, word_count, limit)
    }


def _build_feedback(length_score, personalization_score, cta_score, word_count, limit) -> str:
    issues = []
    if length_score < 7:
        issues.append(f"too long ({word_count} words, limit {limit})")
    if personalization_score < 7:
        issues.append("contains generic phrases — make it more specific")
    if cta_score < 7:
        if cta_score == 3:
            issues.append("missing a clear CTA")
        else:
            issues.append("too many CTAs — pick one")
    if not issues:
        return "email passed all checks"
    return "issues: " + "; ".join(issues)
