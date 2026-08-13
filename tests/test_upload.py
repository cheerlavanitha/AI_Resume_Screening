import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as app_module

try:
    import pytest

    @pytest.fixture
    def client():
        app_module.app.config["TESTING"] = True
        with app_module.app.test_client() as c:
            yield c
except ImportError:
    # pytest is optional; tests/run_all.py provides an equivalent
    # client fixture manually when pytest is not installed.
    pass

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")

JD_TEXT = """
Required Skills:
Python
SQL
Machine Learning
Flask

Preferred Skills:
AWS
Docker

Experience: 1-3 years
Education: MCA / B.Tech
"""


def _file(name):
    path = os.path.join(FIXTURES, name)
    with open(path, "rb") as fh:
        data = fh.read()
    return (io.BytesIO(data), name)


def test_index_loads(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"AI Resume Screening" in resp.data


def test_missing_jd_rejected(client):
    resp = client.post("/analyze", data={
        "resumes": [_file("resume_priya_sharma.pdf")]
    }, content_type="multipart/form-data")
    assert resp.status_code == 400
    payload = resp.get_json()
    assert payload["success"] is False


def test_no_resumes_rejected(client):
    resp = client.post("/analyze", data={"job_description": JD_TEXT}, content_type="multipart/form-data")
    assert resp.status_code == 400


def test_single_resume_analysis(client):
    resp = client.post("/analyze", data={
        "job_description": JD_TEXT,
        "resumes": [_file("resume_priya_sharma.pdf")],
    }, content_type="multipart/form-data")
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["success"] is True
    assert len(payload["data"]["candidates"]) == 1
    assert payload["data"]["candidates"][0]["scores"]["overall"] > 0


def test_five_resumes_mixed_types(client):
    files = [
        _file("resume_priya_sharma.pdf"),
        _file("resume_ravi_kumar.docx"),
        _file("resume_ananya_rao.pdf"),
        _file("resume_no_skills.docx"),
    ]
    resp = client.post("/analyze", data={
        "job_description": JD_TEXT,
        "resumes": files,
    }, content_type="multipart/form-data")
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["data"]["total_processed"] == 4
    ranks = [c["rank"] for c in payload["data"]["candidates"]]
    assert ranks == sorted(ranks)


def test_ten_resume_limit_enforced_serverside():
    """The backend must reject an 11th resume even if the frontend were bypassed."""
    pass  # covered by test_eleven_resumes_rejected below (kept separate for clarity)


def test_eleven_resumes_rejected(client):
    # Reuse the 4 real fixtures, padded with copies (with distinct names)
    # to simulate 11 distinct uploads purely for server-side limit testing.
    base_path = os.path.join(FIXTURES, "resume_priya_sharma.pdf")
    with open(base_path, "rb") as fh:
        raw = fh.read()

    files = []
    for i in range(11):
        files.append((io.BytesIO(raw), f"resume_copy_{i}.pdf"))

    resp = client.post("/analyze", data={
        "job_description": JD_TEXT,
        "resumes": files,
    }, content_type="multipart/form-data")
    assert resp.status_code == 400
    payload = resp.get_json()
    assert "Maximum" in payload["error"]


def test_ten_resumes_accepted(client):
    base_path = os.path.join(FIXTURES, "resume_priya_sharma.pdf")
    with open(base_path, "rb") as fh:
        raw = fh.read()

    files = [(io.BytesIO(raw), f"resume_copy_{i}.pdf") for i in range(10)]

    resp = client.post("/analyze", data={
        "job_description": JD_TEXT,
        "resumes": files,
    }, content_type="multipart/form-data")
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["data"]["total_processed"] == 10


def test_duplicate_resume_detected(client):
    files = [
        _file("resume_priya_sharma.pdf"),
        _file("resume_priya_sharma_dup.pdf") if os.path.exists(os.path.join(FIXTURES, "resume_priya_sharma_dup.pdf")) else _file("resume_priya_sharma.pdf"),
    ]
    # Force identical filename+size duplicate scenario explicitly:
    base_path = os.path.join(FIXTURES, "resume_priya_sharma.pdf")
    with open(base_path, "rb") as fh:
        raw = fh.read()
    files = [(io.BytesIO(raw), "same_name.pdf"), (io.BytesIO(raw), "same_name.pdf")]

    resp = client.post("/analyze", data={
        "job_description": JD_TEXT,
        "resumes": files,
    }, content_type="multipart/form-data")
    assert resp.status_code == 400
    payload = resp.get_json()
    assert "Duplicate" in payload["error"]


def test_unsupported_file_type_rejected(client):
    resp = client.post("/analyze", data={
        "job_description": JD_TEXT,
        "resumes": [_file("not_a_resume.txt")],
    }, content_type="multipart/form-data")
    assert resp.status_code == 400
    payload = resp.get_json()
    assert "Unsupported file type" in payload["error"]


def test_corrupt_pdf_does_not_crash_app(client):
    resp = client.post("/analyze", data={
        "job_description": JD_TEXT,
        "resumes": [_file("corrupt.pdf")],
    }, content_type="multipart/form-data")
    # A single unparseable file with no other valid resumes -> friendly 400, not a 500 crash.
    assert resp.status_code == 400
    payload = resp.get_json()
    assert payload["success"] is False


def test_json_and_csv_export_after_analysis(client):
    resp = client.post("/analyze", data={
        "job_description": JD_TEXT,
        "resumes": [_file("resume_priya_sharma.pdf"), _file("resume_ananya_rao.pdf")],
    }, content_type="multipart/form-data")
    assert resp.status_code == 200

    json_resp = client.get("/download/json")
    assert json_resp.status_code == 200
    exported = json.loads(json_resp.data)
    assert len(exported["candidates"]) == 2

    csv_resp = client.get("/download/csv")
    assert csv_resp.status_code == 200
    assert b"Rank,Candidate,Email" in csv_resp.data
