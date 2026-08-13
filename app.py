"""
AI-Powered Resume Screening and Candidate Ranking System
Main Flask application entry point.
"""

import csv
import io
import json
import logging
import traceback
import uuid
from datetime import datetime

from flask import (Flask, jsonify, render_template, request, send_file,
                    session)
from werkzeug.exceptions import RequestEntityTooLarge

from config import EXPORT_FOLDER, MAX_FILE_SIZE_BYTES, MAX_RESUMES, NOT_FOUND, UPLOAD_FOLDER
from services import database
from services.jd_analyzer import analyze_jd
from services.nlp_engine import semantic_engine_status
from services.ranking import apply_recommendation, rank_candidates
from services.resume_parser import ResumeParseError, extract_text, parse_resume
from services.scoring import score_candidate
from utils.file_utils import (cleanup_files, ensure_dirs, get_extension,
                               human_readable_size, save_temp_file)
from utils.validators import ValidationError, detect_duplicates, validate_extensions, validate_file_count, validate_job_description

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("resume_screening")

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-in-production"
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE_BYTES * MAX_RESUMES + (5 * 1024 * 1024)

# In-memory store of the most recent screening results per browser
# session, used to serve JSON/CSV downloads without re-uploading files.
# (Also persisted to SQLite via services.database for basic history.)
RESULTS_STORE = {}

ensure_dirs()
database.init_db()


def get_session_id():
    if "session_id" not in session:
        session["session_id"] = uuid.uuid4().hex
    return session["session_id"]


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template(
        "index.html",
        max_resumes=MAX_RESUMES,
        engine_status=semantic_engine_status(),
    )


# ---------------------------------------------------------------------------
# Core analysis endpoint
# ---------------------------------------------------------------------------
@app.route("/analyze", methods=["POST"])
def analyze():
    saved_files_meta = []
    try:
        jd_text = request.form.get("job_description", "")
        validate_job_description(jd_text)

        files = request.files.getlist("resumes")
        files = [f for f in files if f and f.filename]

        validate_file_count(files)
        validate_extensions(files)

        duplicate_names = detect_duplicates(files)
        if duplicate_names:
            return jsonify({
                "success": False,
                "error": f'Duplicate resume detected: "{duplicate_names[0]}".',
            }), 400

        jd_analysis = analyze_jd(jd_text)

        candidates = []
        warnings = []

        for f in files:
            try:
                meta = save_temp_file(f)
                saved_files_meta.append(meta)
            except ValueError as e:
                warnings.append(f'{f.filename}: {str(e)}')
                continue

        for meta in saved_files_meta:
            try:
                raw_text = extract_text(meta["stored_path"], meta["extension"])
                resume_data = parse_resume(raw_text)
                score_data = score_candidate(resume_data, jd_analysis)
                score_data = apply_recommendation(score_data)

                candidate = {
                    "id": uuid.uuid4().hex[:10],
                    "file_name": meta["original_name"],
                    "file_type": meta["extension"].upper(),
                    "file_size": human_readable_size(meta["size_bytes"]),
                    "name": resume_data["name"],
                    "email": resume_data["email"],
                    "phone": resume_data["phone"],
                    "location": resume_data["location"],
                    "education": resume_data["education"],
                    "education_display": resume_data["education_display"],
                    "technical_skills": resume_data["technical_skills"],
                    "soft_skills": resume_data["soft_skills"],
                    "experience_display": resume_data["experience_display"],
                    "companies": resume_data["companies"],
                    "job_roles": resume_data["job_roles"],
                    "projects": resume_data["projects"],
                    "certifications": resume_data["certifications"],
                    "scores": score_data,
                }
                candidates.append(candidate)
            except ResumeParseError as e:
                warnings.append(f'{meta["original_name"]}: {str(e)}')
            except Exception:
                logger.error("Unexpected error processing %s:\n%s", meta["original_name"], traceback.format_exc())
                warnings.append(f'{meta["original_name"]}: Unable to process this resume due to an unexpected error.')

        if not candidates:
            return jsonify({
                "success": False,
                "error": "No resumes could be processed successfully.",
                "warnings": warnings,
            }), 400

        ranked = rank_candidates(candidates)

        session_id = get_session_id()
        result_payload = {
            "session_id": session_id,
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "job_description": jd_text,
            "jd_analysis": jd_analysis,
            "engine_status": semantic_engine_status(),
            "candidates": ranked,
            "warnings": warnings,
            "total_submitted": len(files),
            "total_processed": len(candidates),
        }
        RESULTS_STORE[session_id] = result_payload

        try:
            database.save_screening_session(session_id, jd_text, jd_analysis, ranked)
        except Exception:
            logger.warning("Failed to persist screening session to SQLite:\n%s", traceback.format_exc())

        return jsonify({"success": True, "data": result_payload})

    except ValidationError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except RequestEntityTooLarge:
        return jsonify({"success": False, "error": "Uploaded files are too large."}), 413
    except Exception:
        logger.error("Unexpected error in /analyze:\n%s", traceback.format_exc())
        return jsonify({"success": False, "error": "An unexpected server error occurred. Please try again."}), 500
    finally:
        cleanup_files([m["stored_path"] for m in saved_files_meta])


# ---------------------------------------------------------------------------
# Exports
# ---------------------------------------------------------------------------
@app.route("/download/json")
def download_json():
    session_id = session.get("session_id")
    data = RESULTS_STORE.get(session_id)
    if not data:
        return jsonify({"success": False, "error": "No screening results available. Please run an analysis first."}), 404

    export = {
        "generated_at": data["generated_at"],
        "engine_status": data["engine_status"],
        "job_description_analysis": data["jd_analysis"],
        "candidates": [
            {
                "candidate_name": c["name"],
                "email": c["email"],
                "phone": c["phone"],
                "education": c["education"],
                "technical_skills": c["technical_skills"],
                "soft_skills": c["soft_skills"],
                "experience": c["experience_display"],
                "projects": c["projects"],
                "certifications": c["certifications"],
                "scores": {
                    "overall": c["scores"]["overall"],
                    "skill_match": c["scores"]["skill_match_percent"],
                    "experience_match": c["scores"]["experience_match_percent"],
                    "education_match": c["scores"]["education_match_percent"],
                    "keyword_match": c["scores"]["keyword_match_percent"],
                    "semantic_similarity": c["scores"]["semantic_similarity_percent"],
                },
                "strengths": c["scores"]["strengths"],
                "missing_required_skills": c["scores"]["missing_required_skills"],
                "missing_preferred_skills": c["scores"]["missing_preferred_skills"],
                "ranking_reason": c["scores"]["ranking_reason"],
                "recommendation": c["scores"]["recommendation"],
            }
            for c in data["candidates"]
        ],
    }

    buffer = io.BytesIO(json.dumps(export, indent=2).encode("utf-8"))
    return send_file(
        buffer,
        mimetype="application/json",
        as_attachment=True,
        download_name="candidate_screening_report.json",
    )


@app.route("/download/csv")
def download_csv():
    session_id = session.get("session_id")
    data = RESULTS_STORE.get(session_id)
    if not data:
        return jsonify({"success": False, "error": "No screening results available. Please run an analysis first."}), 404

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([
        "Rank", "Candidate", "Email", "Phone", "Overall Score", "Skill Match",
        "Experience Match", "Education Match", "Keyword Match",
        "Semantic Similarity", "Recommendation", "Missing Required Skills",
    ])
    for c in data["candidates"]:
        s = c["scores"]
        writer.writerow([
            c["rank"], c["name"], c["email"], c["phone"], s["overall"],
            s["skill_match_percent"], s["experience_match_percent"],
            s["education_match_percent"], s["keyword_match_percent"],
            s["semantic_similarity_percent"], s["recommendation"],
            "; ".join(s["missing_required_skills"]),
        ])

    mem = io.BytesIO(buffer.getvalue().encode("utf-8"))
    return send_file(
        mem,
        mimetype="text/csv",
        as_attachment=True,
        download_name="candidate_ranking.csv",
    )


# ---------------------------------------------------------------------------
# Error handlers — never leak tracebacks to the user
# ---------------------------------------------------------------------------
@app.errorhandler(404)
def not_found(e):
    if request.path.startswith("/analyze") or request.path.startswith("/download"):
        return jsonify({"success": False, "error": "Not found."}), 404
    return render_template("index.html", max_resumes=MAX_RESUMES, engine_status=semantic_engine_status()), 404


@app.errorhandler(500)
def server_error(e):
    logger.error("Unhandled server error:\n%s", traceback.format_exc())
    return jsonify({"success": False, "error": "An unexpected server error occurred."}), 500


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
