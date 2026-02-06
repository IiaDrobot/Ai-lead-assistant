def score_lead(lead) -> str:
    score = 0

    # budget
    if lead.budget is not None:
        if lead.budget >= 2000:
            score += 2
        else:
            score += 1

    # deadline
    if lead.deadline:
        score += 1

    # contact
    if lead.contact:
        score += 1

    if score >= 4:
        return "hot"
    elif score >= 2:
        return "warm"
    else:
        return "cold"


def lead_summary(lead) -> str:
    parts = []

    if lead.budget is not None:
        parts.append("good budget")

    if lead.deadline:
        parts.append("clear deadline")

    if lead.contact:
        parts.append("contact provided")

    if not parts:
        return "insufficient data"

    return ", ".join(parts)
