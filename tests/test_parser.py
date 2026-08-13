import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.resume_parser import (ResumeParseError, extract_text,
                                     extract_text_from_docx,
                                     extract_text_from_pdf, parse_resume)

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def test_pdf_extraction():
    path = os.path.join(FIXTURES, "resume_priya_sharma.pdf")
    text = extract_text_from_pdf(path)
    assert "Priya Sharma" in text
    assert "Python" in text


def test_docx_extraction():
    path = os.path.join(FIXTURES, "resume_ravi_kumar.docx")
    text = extract_text_from_docx(path)
    assert "Ravi Kumar" in text
    assert "Java" in text


def test_extract_text_dispatch():
    pdf_text = extract_text(os.path.join(FIXTURES, "resume_priya_sharma.pdf"), "pdf")
    docx_text = extract_text(os.path.join(FIXTURES, "resume_ravi_kumar.docx"), "docx")
    assert "Priya" in pdf_text
    assert "Ravi" in docx_text


def test_corrupt_pdf_raises_friendly_error():
    path = os.path.join(FIXTURES, "corrupt.pdf")
    try:
        extract_text_from_pdf(path)
        assert False, "expected ResumeParseError"
    except ResumeParseError as e:
        assert "Unable to extract text" in str(e)


def test_parse_resume_fields():
    path = os.path.join(FIXTURES, "resume_priya_sharma.pdf")
    text = extract_text(path, "pdf")
    data = parse_resume(text)
    assert data["email"] == "priya.sharma@email.com"
    assert data["phone"] != "Not Found"
    assert "python" in data["technical_skills"]
    assert data["experience_years"] == 2.0
    assert "MCA" in data["education"]


def test_parse_resume_missing_fields_marked_not_found():
    path = os.path.join(FIXTURES, "resume_no_skills.docx")
    text = extract_text(path, "docx")
    data = parse_resume(text)
    assert data["phone"] == "Not Found"
    # No known technical skills present in this fixture
    assert data["technical_skills"] == []
