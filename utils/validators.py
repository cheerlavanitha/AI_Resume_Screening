"""
Validation helpers for the screening workflow. These enforce rules
server-side — the frontend also enforces them, but the backend is the
source of truth and must never trust the client alone.
"""

from config import MAX_RESUMES
from utils.file_utils import allowed_file


class ValidationError(Exception):
    """Raised for user-facing validation failures with a friendly message."""


def validate_job_description(jd_text: str):
    if not jd_text or not jd_text.strip():
        raise ValidationError("Job description is required.")
    if len(jd_text.strip()) < 30:
        raise ValidationError("Job description is too short to analyze meaningfully.")


def validate_file_count(files):
    if not files or len(files) == 0:
        raise ValidationError("Please select at least one resume.")
    if len(files) > MAX_RESUMES:
        raise ValidationError(f"Maximum {MAX_RESUMES} resumes allowed per screening batch.")


def validate_extensions(files):
    for f in files:
        if not allowed_file(f.filename):
            raise ValidationError(f'Unsupported file type: "{f.filename}".')


def detect_duplicates(files):
    """
    Detects duplicate resumes by (filename, size) signature, which is a
    reasonable, cheap approximation without reading full file contents
    twice. Returns a list of duplicate filenames (excluding the first
    occurrence of each).
    """
    seen = set()
    duplicates = []
    for f in files:
        # Peek size without consuming the stream permanently.
        pos = f.stream.tell()
        f.stream.seek(0, 2)
        size = f.stream.tell()
        f.stream.seek(pos)

        signature = (f.filename.lower().strip(), size)
        if signature in seen:
            duplicates.append(f.filename)
        else:
            seen.add(signature)
    return duplicates
