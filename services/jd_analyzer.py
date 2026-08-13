"""
Job Description analyzer: extracts required skills, preferred skills,
experience requirement, education requirement, responsibilities, and
important keywords from a free-text JD using section-header heuristics,
the reference skill database, and regex.
"""

import re

from config import ALL_SKILLS, EDUCATION_KEYWORDS, NOT_FOUND
from services.nlp_engine import extract_top_keywords

EXPERIENCE_RANGE_RE = re.compile(
    r"(\d+)\s*(?:-|to|\+)\s*(\d+)?\s*\+?\s*years?", re.IGNORECASE
)

SECTION_STOP_WORDS = [
    "required skills", "preferred skills", "responsibilities", "requirements",
    "qualifications", "experience", "education", "about", "benefits",
    "good to have", "nice to have", "must have", "skills required",
]


def _find_section(text: str, headers: list, stop_headers: list) -> str:
    lower = text.lower()
    for header in headers:
        idx = lower.find(header)
        if idx == -1:
            continue
        start = idx + len(header)
        end = len(text)
        for stop in stop_headers:
            stop_idx = lower.find(stop, start)
            if stop_idx != -1:
                end = min(end, stop_idx)
        return text[start:end].strip(" :\n\t-")
    return ""


def _skills_in_text(text: str) -> list:
    lower = " " + re.sub(r"[^a-z0-9+#./\s\-]", " ", text.lower()) + " "
    found = []
    for skill in ALL_SKILLS.keys():
        pattern = r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])"
        if re.search(pattern, lower):
            found.append(skill)
    return sorted(set(found))


def _extract_required_preferred(text: str):
    """
    Splits skills into required vs preferred using explicit section
    headers when present ("Required Skills" / "Preferred Skills" /
    "Must Have" / "Good to Have"). If no such sections exist, every
    detected skill in the JD is treated as required (safest default —
    we don't invent a "preferred" distinction that wasn't stated).
    """
    required_block = _find_section(
        text, ["required skills", "must have skills", "must-have skills", "must have", "mandatory skills"],
        SECTION_STOP_WORDS,
    )
    preferred_block = _find_section(
        text, ["preferred skills", "good to have", "nice to have", "good-to-have skills", "desirable skills"],
        SECTION_STOP_WORDS,
    )

    if required_block or preferred_block:
        required = _skills_in_text(required_block) if required_block else []
        preferred = _skills_in_text(preferred_block) if preferred_block else []
        # Anything mentioned elsewhere in the JD but not yet classified
        # still counts as required, since the role calls for it.
        all_found = set(_skills_in_text(text))
        classified = set(required) | set(preferred)
        required = sorted(set(required) | (all_found - classified))
        return required, preferred

    all_found = _skills_in_text(text)
    return all_found, []


def _extract_experience_requirement(text: str) -> str:
    match = EXPERIENCE_RANGE_RE.search(text)
    if match:
        return match.group(0).strip()
    return NOT_FOUND


def _extract_education_requirement(text: str) -> list:
    lower = text.lower()
    found = []
    for kw in EDUCATION_KEYWORDS:
        pattern = r"\b" + re.escape(kw) + r"\b"
        if re.search(pattern, lower):
            label = kw.upper() if len(kw) <= 5 else kw.title()
            if label not in found:
                found.append(label)
    return found


def _extract_responsibilities(text: str) -> list:
    block = _find_section(
        text, ["responsibilities", "roles and responsibilities", "key responsibilities", "duties"],
        SECTION_STOP_WORDS,
    )
    if not block:
        return []
    lines = [l.strip("-•* \t") for l in block.split("\n") if l.strip("-•* \t")]
    return [l for l in lines if len(l) > 5][:15]


def analyze_jd(text: str) -> dict:
    """Extracts structured requirements from a free-text job description."""
    required_skills, preferred_skills = _extract_required_preferred(text)
    experience = _extract_experience_requirement(text)
    education = _extract_education_requirement(text)
    responsibilities = _extract_responsibilities(text)
    keywords = extract_top_keywords(text, top_n=25)

    return {
        "required_skills": required_skills,
        "preferred_skills": preferred_skills,
        "experience_required": experience,
        "education_required": education,
        "education_display": ", ".join(education) if education else NOT_FOUND,
        "responsibilities": responsibilities,
        "keywords": keywords,
        "raw_text": text,
    }
