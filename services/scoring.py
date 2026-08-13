"""
Scoring engine: combines required-skill match, semantic similarity,
experience match, preferred-skill match, education match, and keyword
match into a single explainable 0-100 score using the fixed weights
defined in config.SCORE_WEIGHTS. Every sub-score is deterministic and
traceable back to extracted evidence — nothing here is randomized.
"""

import re

from config import NOT_FOUND, SCORE_WEIGHTS
from services.nlp_engine import extract_top_keywords, semantic_similarity
from services.skill_matcher import match_keywords, match_skills

EXPERIENCE_NUM_RE = re.compile(r"(\d+(?:\.\d+)?)")


def _parse_experience_requirement(exp_text: str):
    """Returns (min_years, max_years) parsed from a JD experience string like '0-2 years' or '2+ years'."""
    if not exp_text or exp_text == NOT_FOUND:
        return None, None
    numbers = [float(n) for n in EXPERIENCE_NUM_RE.findall(exp_text)]
    if not numbers:
        return None, None
    if len(numbers) == 1:
        if "+" in exp_text:
            return numbers[0], None
        return numbers[0], numbers[0]
    return numbers[0], numbers[1]


def _experience_match_ratio(candidate_years, jd_experience_text: str):
    """
    Returns (ratio 0-1, explanation string). Missing candidate
    experience is never assumed to be zero — it is scored neutrally
    (0.5) and clearly flagged, per the "never assume no experience"
    requirement.
    """
    min_req, max_req = _parse_experience_requirement(jd_experience_text)

    if candidate_years is None:
        return 0.5, "Experience information not found in resume — scored neutrally."

    if min_req is None:
        return 1.0, "No explicit experience requirement stated in JD; candidate experience noted."

    if candidate_years >= min_req:
        if max_req is not None and candidate_years > max_req * 1.5:
            # Significantly over-qualified is still a strong match, not penalized hard.
            return 0.9, f"Candidate has {candidate_years} yrs vs required {jd_experience_text} (exceeds requirement)."
        return 1.0, f"Candidate has {candidate_years} yrs, meeting requirement of {jd_experience_text}."

    # Under the minimum — partial credit proportional to how close they are.
    ratio = max(0.0, candidate_years / min_req) if min_req > 0 else 0.0
    return ratio, f"Candidate has {candidate_years} yrs vs required {jd_experience_text} (below requirement)."


def _education_match_ratio(resume_education: list, jd_education: list):
    if not jd_education:
        return 1.0, "No explicit education requirement stated in JD."
    if not resume_education:
        return 0.0, "Education information not found in resume."

    resume_set = set(e.lower() for e in resume_education)
    jd_set = set(e.lower() for e in jd_education)
    if resume_set & jd_set:
        return 1.0, f"Candidate education ({', '.join(resume_education)}) matches JD requirement."
    return 0.3, f"Candidate education ({', '.join(resume_education)}) does not directly match JD requirement ({', '.join(jd_education)})."


def score_candidate(resume: dict, jd: dict) -> dict:
    """
    Computes the full explainable score breakdown for one candidate
    against one job description.
    """
    skills_result = match_skills(resume, jd)
    resume_keywords = resume.get("technical_skills", []) + extract_top_keywords(resume.get("raw_text", ""), top_n=40)
    keyword_result = match_keywords(resume_keywords, jd.get("keywords", []))
    sim = semantic_similarity(resume.get("raw_text", ""), jd.get("raw_text", ""))
    exp_ratio, exp_explanation = _experience_match_ratio(resume.get("experience_years"), jd.get("experience_required"))
    edu_ratio, edu_explanation = _education_match_ratio(resume.get("education", []), jd.get("education_required", []))

    required_points = round(skills_result["required_match_ratio"] * SCORE_WEIGHTS["required_skills"], 2)
    semantic_points = round(sim * SCORE_WEIGHTS["semantic_similarity"], 2)
    experience_points = round(exp_ratio * SCORE_WEIGHTS["experience"], 2)
    preferred_points = round(skills_result["preferred_match_ratio"] * SCORE_WEIGHTS["preferred_skills"], 2)
    education_points = round(edu_ratio * SCORE_WEIGHTS["education"], 2)
    keyword_points = round(keyword_result["ratio"] * SCORE_WEIGHTS["keyword_match"], 2)

    overall = round(
        required_points + semantic_points + experience_points +
        preferred_points + education_points + keyword_points, 1
    )
    overall = max(0.0, min(100.0, overall))

    return {
        "overall": overall,
        "breakdown": {
            "required_skills": {"points": required_points, "max": SCORE_WEIGHTS["required_skills"], "ratio": round(skills_result["required_match_ratio"], 2)},
            "semantic_similarity": {"points": semantic_points, "max": SCORE_WEIGHTS["semantic_similarity"], "ratio": round(sim, 2)},
            "experience": {"points": experience_points, "max": SCORE_WEIGHTS["experience"], "ratio": round(exp_ratio, 2), "explanation": exp_explanation},
            "preferred_skills": {"points": preferred_points, "max": SCORE_WEIGHTS["preferred_skills"], "ratio": round(skills_result["preferred_match_ratio"], 2)},
            "education": {"points": education_points, "max": SCORE_WEIGHTS["education"], "ratio": round(edu_ratio, 2), "explanation": edu_explanation},
            "keyword_match": {"points": keyword_points, "max": SCORE_WEIGHTS["keyword_match"], "ratio": round(keyword_result["ratio"], 2)},
        },
        "skill_match_percent": round(skills_result["required_match_ratio"] * 100, 1),
        "experience_match_percent": round(exp_ratio * 100, 1),
        "education_match_percent": round(edu_ratio * 100, 1),
        "keyword_match_percent": round(keyword_result["ratio"] * 100, 1),
        "semantic_similarity_percent": round(sim * 100, 1),
        "matched_required_skills": skills_result["matched_required_skills"],
        "missing_required_skills": skills_result["missing_required_skills"],
        "matched_preferred_skills": skills_result["matched_preferred_skills"],
        "missing_preferred_skills": skills_result["missing_preferred_skills"],
    }
