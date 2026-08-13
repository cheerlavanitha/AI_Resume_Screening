"""
Skill matching: compares a candidate's extracted skills against the
job description's required and preferred skills. Required skills are
always treated with higher priority than preferred/optional ones.
"""


def _candidate_skill_set(resume: dict) -> set:
    all_skills = set()
    for key in ("technical_skills", "soft_skills", "programming_languages",
                "frameworks", "databases", "tools"):
        all_skills.update(s.lower() for s in resume.get(key, []))
    return all_skills


def match_skills(resume: dict, jd: dict) -> dict:
    """
    Returns matched/missing required and preferred skills, plus the
    match ratios used by the scoring engine.
    """
    candidate_skills = _candidate_skill_set(resume)
    required = [s.lower() for s in jd.get("required_skills", [])]
    preferred = [s.lower() for s in jd.get("preferred_skills", [])]

    matched_required = [s for s in required if s in candidate_skills]
    missing_required = [s for s in required if s not in candidate_skills]

    matched_preferred = [s for s in preferred if s in candidate_skills]
    missing_preferred = [s for s in preferred if s not in candidate_skills]

    required_ratio = (len(matched_required) / len(required)) if required else 1.0
    preferred_ratio = (len(matched_preferred) / len(preferred)) if preferred else 1.0

    return {
        "matched_required_skills": sorted(matched_required),
        "missing_required_skills": sorted(missing_required),
        "matched_preferred_skills": sorted(matched_preferred),
        "missing_preferred_skills": sorted(missing_preferred),
        "required_match_ratio": required_ratio,
        "preferred_match_ratio": preferred_ratio,
    }


def match_keywords(resume_keywords: list, jd_keywords: list) -> dict:
    """Simple keyword-overlap ratio between resume and JD top keywords."""
    resume_set = set(k.lower() for k in resume_keywords)
    jd_set = set(k.lower() for k in jd_keywords)
    if not jd_set:
        return {"ratio": 1.0, "matched": [], "total_jd_keywords": 0}
    matched = jd_set & resume_set
    return {
        "ratio": len(matched) / len(jd_set),
        "matched": sorted(matched),
        "total_jd_keywords": len(jd_set),
    }
