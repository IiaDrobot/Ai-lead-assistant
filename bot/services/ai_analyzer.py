from bot.schemas.lead import Lead


def analyze_lead_with_ai(lead: Lead) -> tuple[str, str]:
    """
    Returns: (score, summary)
    """
    text = lead.text.lower()
    score = "cold"
    reasons = []

    if lead.budget and int(lead.budget) >= 1000:
        reasons.append("good budget")

    if lead.deadline:
        reasons.append("clear deadline")

    if lead.contact:
        reasons.append("direct contact")

    if len(reasons) >= 2:
        score = "hot"
    elif len(reasons) == 1:
        score = "warm"

    summary = ", ".join(reasons) if reasons else "low intent lead"
    return score, summary
