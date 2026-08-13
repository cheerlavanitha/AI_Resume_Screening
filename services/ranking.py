"""
Candidate ranking: sorts scored candidates highest-to-lowest and
assigns an explainable hiring recommendation band, adjusted down when
critical required skills are missing.
"""

from config import RECOMMENDATION_BANDS


def recommendation_for_score(score: float) -> str:
    for low, high, label in RECOMMENDATION_BANDS:
        if low <= score < high:
            return label
    return "Reject"


def build_ranking_reason(score_data: dict, recommendation: str) -> str:
    parts = []
    breakdown = score_data["breakdown"]
    req = breakdown["required_skills"]
    parts.append(f"matched {round(req['ratio']*100)}% of required skills")

    if score_data["missing_required_skills"]:
        missing_preview = ", ".join(score_data["missing_required_skills"][:3])
        parts.append(f"missing key required skills ({missing_preview})")

    parts.append(f"semantic fit of {score_data['semantic_similarity_percent']}% with the job description")
    parts.append(breakdown["experience"]["explanation"].lower())
    parts.append(breakdown["education"]["explanation"].lower())

    reason = f"Ranked as '{recommendation}' — " + "; ".join(parts) + "."
    return reason


def apply_recommendation(score_data: dict) -> dict:
    """
    Determines the recommendation band from the overall score, then
    downgrades by one band if 2+ required skills are missing — a
    candidate cannot be "Strongly Recommend" while missing multiple
    must-have skills, even if other sub-scores are strong.
    """
    overall = score_data["overall"]
    recommendation = recommendation_for_score(overall)

    band_order = ["Reject", "Consider", "Recommend", "Strongly Recommend"]
    missing_required_count = len(score_data["missing_required_skills"])

    if missing_required_count >= 2 and recommendation in ("Strongly Recommend", "Recommend"):
        idx = band_order.index(recommendation)
        recommendation = band_order[max(0, idx - 1)]

    reason = build_ranking_reason(score_data, recommendation)

    strengths = []
    if score_data["matched_required_skills"]:
        strengths.append(f"Strong match on required skills: {', '.join(score_data['matched_required_skills'][:6])}")
    if score_data["matched_preferred_skills"]:
        strengths.append(f"Also brings preferred skills: {', '.join(score_data['matched_preferred_skills'][:6])}")
    if score_data["semantic_similarity_percent"] >= 60:
        strengths.append("High overall semantic alignment with the job description")
    if score_data["breakdown"]["experience"]["ratio"] >= 1.0:
        strengths.append("Meets or exceeds the experience requirement")
    if score_data["breakdown"]["education"]["ratio"] >= 1.0:
        strengths.append("Education matches the stated requirement")
    if not strengths:
        strengths.append("No strong differentiating strengths identified from available resume content")

    score_data["recommendation"] = recommendation
    score_data["ranking_reason"] = reason
    score_data["strengths"] = strengths
    return score_data


def rank_candidates(candidates: list) -> list:
    """
    candidates: list of dicts each containing at least a 'scores' key
    (the output of score_candidate, already passed through
    apply_recommendation). Sorts highest score first and assigns rank.
    """
    ranked = sorted(candidates, key=lambda c: c["scores"]["overall"], reverse=True)
    for i, candidate in enumerate(ranked, start=1):
        candidate["rank"] = i
    return ranked
