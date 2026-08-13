import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.jd_analyzer import analyze_jd
from services.ranking import apply_recommendation
from services.resume_parser import extract_text, parse_resume
from services.scoring import score_candidate

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")

JD_TEXT = """
We are hiring a Python Developer.

Required Skills:
Python
SQL
Machine Learning
Flask

Preferred Skills:
AWS
Docker
Power BI

Experience: 2-4 years

Education: MCA / B.Tech / M.Tech

Responsibilities:
Build and maintain backend services.
Collaborate with the data science team.
"""


def _score(fixture_name, ext):
    path = os.path.join(FIXTURES, fixture_name)
    text = extract_text(path, ext)
    resume = parse_resume(text)
    jd = analyze_jd(JD_TEXT)
    return score_candidate(resume, jd), resume, jd


def test_jd_analysis_extracts_required_and_preferred():
    jd = analyze_jd(JD_TEXT)
    assert "python" in jd["required_skills"]
    assert "sql" in jd["required_skills"]
    assert "aws" in jd["preferred_skills"]
    assert jd["experience_required"] != "Not Found"
    assert "MCA" in jd["education_required"]


def test_score_is_deterministic_and_in_range():
    score1, _, _ = _score("resume_priya_sharma.pdf", "pdf")
    score2, _, _ = _score("resume_priya_sharma.pdf", "pdf")
    assert score1["overall"] == score2["overall"]
    assert 0 <= score1["overall"] <= 100


def test_strong_candidate_scores_higher_than_weak_candidate():
    strong_score, _, _ = _score("resume_priya_sharma.pdf", "pdf")  # has Python, SQL, ML, Flask
    weak_score, _, _ = _score("resume_no_skills.docx", "docx")  # no matching skills
    assert strong_score["overall"] > weak_score["overall"]


def test_missing_required_skills_identified():
    score, resume, jd = _score("resume_ravi_kumar.docx", "docx")  # Java/React candidate
    assert "python" in score["missing_required_skills"] or "sql" in score["missing_required_skills"]


def test_score_breakdown_sums_to_overall():
    score, _, _ = _score("resume_ananya_rao.pdf", "pdf")
    total = sum(b["points"] for b in score["breakdown"].values())
    assert abs(total - score["overall"]) < 0.5


def test_recommendation_assigned():
    score, _, _ = _score("resume_priya_sharma.pdf", "pdf")
    score = apply_recommendation(score)
    assert score["recommendation"] in ("Strongly Recommend", "Recommend", "Consider", "Reject")
    assert score["ranking_reason"]
    assert isinstance(score["strengths"], list)
