"""
Resume parsing: extracts raw text from PDF/DOCX/DOC files, then
extracts structured candidate information (name, contact details,
skills, experience, education, etc.) using regex and the reference
skill database. Never invents data — unavailable fields are marked
"Not Found".
"""

import re

from config import ALL_SKILLS, EDUCATION_KEYWORDS, NOT_FOUND, SKILL_DB

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"(?:(?:\+91[\-\s]?)?[6-9]\d{9}|\+?\d{1,3}[\-\s]?\(?\d{2,4}\)?[\-\s]?\d{3,4}[\-\s]?\d{3,4})")
EXPERIENCE_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s*(?:of\s*)?(?:experience|exp)?",
    re.IGNORECASE,
)
LOCATION_HINTS = re.compile(
    r"(?:location|address|based in|city)\s*[:\-]?\s*([A-Za-z\s,]{3,40})", re.IGNORECASE
)


class ResumeParseError(Exception):
    """Raised when text cannot be extracted from a resume file."""


# ---------------------------------------------------------------------------
# Text extraction by file type
# ---------------------------------------------------------------------------
def extract_text_from_pdf(path: str) -> str:
    try:
        from pypdf import PdfReader
        reader = PdfReader(path)
        if getattr(reader, "is_encrypted", False):
            try:
                reader.decrypt("")
            except Exception:
                raise ResumeParseError("Unable to extract text from this resume.")
        text_parts = []
        for page in reader.pages:
            try:
                text_parts.append(page.extract_text() or "")
            except Exception:
                continue
        return "\n".join(text_parts)
    except ResumeParseError:
        raise
    except Exception:
        raise ResumeParseError("Unable to extract text from this resume.")


def extract_text_from_docx(path: str) -> str:
    try:
        import docx
        document = docx.Document(path)
        parts = [p.text for p in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    parts.append(cell.text)
        return "\n".join(parts)
    except Exception:
        raise ResumeParseError("Unable to extract text from this resume.")


def extract_text_from_doc(path: str) -> str:
    """
    Legacy .doc (pre-2007 binary format) has no reliable pure-Python
    parser available offline. We attempt a best-effort raw text scrape;
    if that yields nothing usable we raise a friendly error rather than
    crashing or fabricating content.
    """
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
        # Best-effort: pull out printable ASCII runs long enough to be words.
        text = raw.decode("latin-1", errors="ignore")
        candidates = re.findall(r"[ -~]{4,}", text)
        text = " ".join(candidates)
        text = re.sub(r"\s+", " ", text).strip()
        if len(text) < 50:
            raise ResumeParseError(
                "Unable to extract text from this resume. Legacy .doc files "
                "have limited support — please re-save as .docx or .pdf."
            )
        return text
    except ResumeParseError:
        raise
    except Exception:
        raise ResumeParseError("Unable to extract text from this resume.")


def extract_text(path: str, extension: str) -> str:
    extension = extension.lower()
    if extension == "pdf":
        text = extract_text_from_pdf(path)
    elif extension == "docx":
        text = extract_text_from_docx(path)
    elif extension == "doc":
        text = extract_text_from_doc(path)
    elif extension == "txt":
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                text = fh.read()
        except Exception:
            raise ResumeParseError("Unable to extract text from this resume.")
    else:
        raise ResumeParseError("Unsupported file type.")

    if not text or not text.strip():
        raise ResumeParseError("Unable to extract text from this resume.")
    return text


# ---------------------------------------------------------------------------
# Structured field extraction
# ---------------------------------------------------------------------------
def _extract_email(text: str) -> str:
    match = EMAIL_RE.search(text)
    return match.group(0) if match else NOT_FOUND


def _extract_phone(text: str) -> str:
    match = PHONE_RE.search(text)
    return match.group(0).strip() if match else NOT_FOUND


def _extract_name(text: str, lines: list) -> str:
    """
    Heuristic: the candidate's name is usually the first non-empty line
    that isn't an email/phone/URL and looks like a short proper-noun
    phrase (2-4 capitalized-ish words, no digits).
    """
    for line in lines[:8]:
        line = line.strip()
        if not line or len(line) > 60:
            continue
        if EMAIL_RE.search(line) or PHONE_RE.search(line):
            continue
        if any(ch.isdigit() for ch in line):
            continue
        words = line.split()
        if 1 <= len(words) <= 5 and all(w.replace(".", "").isalpha() for w in words):
            return line.title()
    return NOT_FOUND


def _extract_location(text: str) -> str:
    match = LOCATION_HINTS.search(text)
    if match:
        loc = match.group(1).strip().rstrip(",.")
        if 2 < len(loc) < 40:
            return loc.title()
    return NOT_FOUND


def _extract_education(text: str) -> list:
    lower = text.lower()
    found = []
    for kw in EDUCATION_KEYWORDS:
        pattern = r"\b" + re.escape(kw) + r"\b"
        if re.search(pattern, lower):
            label = kw.upper() if len(kw) <= 5 else kw.title()
            if label not in found:
                found.append(label)
    return found


def _extract_experience_years(text: str):
    """Returns (years: float or None, evidence: str or None)."""
    match = EXPERIENCE_RE.search(text)
    if match:
        try:
            years = float(match.group(1))
            return years, match.group(0).strip()
        except ValueError:
            pass
    return None, None


def _extract_skills(text: str):
    """
    Scans the resume text for known skills from the reference DB and
    buckets them by category. Matching is whole-word / whole-phrase to
    avoid false positives (e.g. "r" inside another word).
    """
    lower = " " + re.sub(r"[^a-z0-9+#./\s\-]", " ", text.lower()) + " "
    buckets = {category: [] for category in SKILL_DB.keys()}

    for skill, category in ALL_SKILLS.items():
        pattern = r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])"
        if re.search(pattern, lower):
            buckets[category].append(skill)

    technical_skills = sorted(set(
        buckets["programming_languages"] + buckets["frameworks"] +
        buckets["databases"] + buckets["tools"] + buckets["concepts"]
    ))
    return {
        "technical_skills": technical_skills,
        "soft_skills": sorted(set(buckets["soft_skills"])),
        "programming_languages": sorted(set(buckets["programming_languages"])),
        "frameworks": sorted(set(buckets["frameworks"])),
        "databases": sorted(set(buckets["databases"])),
        "tools": sorted(set(buckets["tools"])),
    }


def _extract_section(text: str, headers: list, stop_headers: list) -> str:
    """
    Extracts the block of text following any of `headers` up until the
    next section header in `stop_headers`. Case-insensitive. Returns ""
    if no such header is found.
    """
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


SECTION_STOP_WORDS = [
    "experience", "education", "skills", "projects", "certifications",
    "certification", "achievements", "summary", "objective", "profile",
    "declaration", "references", "interests", "languages known",
]


def _extract_projects(text: str) -> list:
    block = _extract_section(text, ["projects", "project details", "academic projects"], SECTION_STOP_WORDS)
    if not block:
        return []
    lines = [l.strip("-•* \t") for l in block.split("\n") if l.strip("-•* \t")]
    return [l for l in lines if len(l) > 5][:10]


def _extract_certifications(text: str) -> list:
    block = _extract_section(text, ["certifications", "certification", "licenses & certifications"], SECTION_STOP_WORDS)
    if not block:
        return []
    lines = [l.strip("-•* \t") for l in block.split("\n") if l.strip("-•* \t")]
    return [l for l in lines if len(l) > 3][:10]


def _extract_companies_and_roles(text: str):
    block = _extract_section(text, ["experience", "work experience", "professional experience", "employment history"], SECTION_STOP_WORDS)
    companies, roles = [], []
    if block:
        lines = [l.strip("-•* \t") for l in block.split("\n") if l.strip("-•* \t")]
        role_kw = ["developer", "engineer", "analyst", "manager", "intern",
                   "consultant", "designer", "architect", "lead", "specialist",
                   "administrator", "scientist"]
        for line in lines[:15]:
            low = line.lower()
            if any(kw in low for kw in role_kw) and len(line) < 80:
                roles.append(line)
            elif re.search(r"\b(pvt|ltd|inc|technologies|systems|solutions|corp|company|labs)\b", low) and len(line) < 80:
                companies.append(line)
    return companies[:10], roles[:10]


def parse_resume(text: str) -> dict:
    """Extracts full structured candidate info from raw resume text. Never guesses."""
    lines = [l for l in text.split("\n")]
    skills = _extract_skills(text)
    education = _extract_education(text)
    years, evidence = _extract_experience_years(text)
    companies, roles = _extract_companies_and_roles(text)

    experience_field = evidence if evidence else NOT_FOUND

    return {
        "name": _extract_name(text, lines),
        "email": _extract_email(text),
        "phone": _extract_phone(text),
        "location": _extract_location(text),
        "education": education if education else [],
        "education_display": ", ".join(education) if education else "Not Found",
        "technical_skills": skills["technical_skills"],
        "soft_skills": skills["soft_skills"],
        "programming_languages": skills["programming_languages"],
        "frameworks": skills["frameworks"],
        "databases": skills["databases"],
        "tools": skills["tools"],
        "experience_years": years,
        "experience_display": experience_field,
        "companies": companies,
        "job_roles": roles,
        "projects": _extract_projects(text),
        "certifications": _extract_certifications(text),
        "raw_text": text,
    }
