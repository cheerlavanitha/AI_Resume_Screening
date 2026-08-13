# AI-Powered Resume Screening and Candidate Ranking System

**Using Python and Artificial Intelligence — MCA Final Year Project**

A fully working Flask + AI/NLP application that lets an HR recruiter paste a
job description, upload up to 10 resumes (PDF/DOCX/DOC, in one or multiple
selections), and instantly get an explainable, ranked shortlist of
candidates with match scores, strengths, missing skills, and hiring
recommendations.

---

## 1. Project Objective

Manual resume screening is slow, inconsistent, and hard to scale. This
project automates first-pass screening using classic, transparent NLP/ML
techniques (TF-IDF, cosine similarity, rule-based skill/entity extraction)
so every score a recruiter sees is **explainable and reproducible** —
never a random or fabricated number.

## 2. Features

- Paste a job description → automatic extraction of required skills,
  preferred skills, experience requirement, education requirement,
  responsibilities, and top keywords.
- Upload up to **10 resumes** (PDF, DOCX, DOC) in one or several batches;
  the selection counter persists across batches and the UI/backend both
  enforce the 10-file cap.
- Per-candidate extraction of name, email, phone, location, education,
  technical/soft skills, programming languages, frameworks, databases,
  tools, experience, companies, job roles, projects, and certifications —
  every unavailable field is explicitly marked **"Not Found"**, never
  guessed.
- AI matching: TF-IDF + cosine similarity (always available) with an
  **optional** Sentence-Transformers (`all-MiniLM-L6-v2`) semantic layer
  that is used automatically when installed and falls back silently to
  TF-IDF if it isn't — the app never crashes because an optional model is
  missing.
- Explainable weighted scoring (Required Skills 40%, Semantic Similarity
  20%, Experience 15%, Preferred Skills 10%, Education 10%, Keyword Match
  5%) with a full points breakdown per candidate.
- Candidate ranking, strengths, missing required/preferred skills, ranking
  explanation, and a hiring recommendation band (Strongly Recommend /
  Recommend / Consider / Reject), automatically downgraded when 2+
  required skills are missing.
- Professional dashboard: KPI cards, sortable/filterable/searchable
  ranking table, 5 Chart.js analytics charts, and a candidate detail
  modal.
- Export to **JSON** and **CSV**, plus a print-friendly report view.
- Defensive error handling everywhere (corrupt/empty/unreadable files,
  duplicates, unsupported types, oversized batches) — friendly messages
  only, no raw tracebacks ever reach the user.
- Uploaded files are validated, given randomized safe filenames, processed
  from a temp folder, and deleted immediately after processing.

## 3. Technology Stack

| Layer            | Technology |
|-------------------|-----------|
| Backend           | Python 3.12, Flask, Jinja2 |
| AI / NLP          | scikit-learn (TF-IDF, cosine similarity), regex-based keyword/skill/entity extraction, optional Sentence-Transformers |
| Resume parsing    | pypdf (PDF), python-docx (DOCX), best-effort raw-text scrape for legacy .doc |
| Data              | JSON, CSV, SQLite (screening history) |
| Frontend          | HTML5, CSS3 (custom, no framework dependency), vanilla JavaScript, Chart.js |

No React, no Node.js, no npm — everything runs from `python app.py`.

## 4. System Architecture

```
Browser (index.html + app.js)
      │  multipart/form-data (JD text + up to 10 resume files)
      ▼
Flask app.py  ──▶  utils/validators.py   (server-side limits, dedupe, ext checks)
      │        ──▶  utils/file_utils.py   (secure temp storage)
      │
      ├──▶ services/jd_analyzer.py   (extract required/preferred skills, exp, edu)
      ├──▶ services/resume_parser.py (extract text + structured candidate fields)
      ├──▶ services/nlp_engine.py    (clean/tokenize/TF-IDF/cosine/semantic sim)
      ├──▶ services/skill_matcher.py (required vs preferred skill matching)
      ├──▶ services/scoring.py       (weighted, explainable 0-100 score)
      ├──▶ services/ranking.py       (sort + recommendation band + reasons)
      └──▶ services/database.py      (SQLite history, resumes deleted after use)
      │
      ▼
JSON response → rendered client-side as KPI cards, ranking table, charts,
                 candidate modal, and JSON/CSV export.
```

## 5. AI / NLP Pipeline

```
Resume / JD text
      │
      ▼
Text Cleaning (lowercasing, URL/whitespace/punctuation normalization)
      │
      ▼
Tokenization (regex-based, keeps tech tokens like "c++", "node.js")
      │
      ▼
Stopword Removal (built-in stopword list)
      │
      ▼
Keyword Extraction (TF-IDF top terms) + Skill/Entity Extraction (reference skill DB + regex)
      │
      ▼
TF-IDF Vectorization + Cosine Similarity  (── optional: Sentence-Transformer embeddings, same [0,1] output)
      │
      ▼
Candidate Matching → Scoring → Ranking → Recommendation
```

## 6. Scoring Algorithm

```
Overall Score (0-100) =
    Required Skills match        × 40
  + Semantic Similarity          × 20
  + Experience match             × 15
  + Preferred Skills match       × 10
  + Education match              × 10
  + Keyword match                × 5
```

Every sub-score is a ratio derived from extracted evidence (matched
skills, parsed experience years vs. JD requirement, education overlap,
etc.) — nothing is randomized, and the full points breakdown is shown to
the recruiter for every candidate.

Recommendation bands: **85–100 Strongly Recommend · 70–84 Recommend ·
50–69 Consider · below 50 Reject** (automatically downgraded one band if
2 or more required skills are missing).

## 7. Installation

```bash
git clone <this-repo>
cd AI-Resume-Screening
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Optional (improves semantic matching further; the app works fully without
these — see Section 2):

```bash
pip install sentence-transformers
```

## 8. Running the Application

```bash
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

## 9. Testing

Test suite covers PDF/DOCX extraction, JD analysis, TF-IDF/cosine
similarity, scoring, ranking, the 10-resume limit (1, 5, 10, and 11
resumes), duplicate detection, unsupported file detection, mixed
PDF+DOCX batches, and JSON/CSV generation.

```bash
# If pytest is available:
pip install pytest
pytest tests/

# Offline-friendly runner (no external dependencies):
python tests/run_all.py
```

Sample fixtures used by the tests are generated with:

```bash
python tests/generate_fixtures.py
```

## 10. Project Structure

```
AI-Resume-Screening/
├── app.py                  # Flask routes (/, /analyze, /download/json, /download/csv)
├── config.py                # Constants, scoring weights, skill database, stopwords
├── requirements.txt
├── README.md
├── services/
│   ├── resume_parser.py     # PDF/DOCX/DOC text + structured field extraction
│   ├── jd_analyzer.py       # Job description requirement extraction
│   ├── skill_matcher.py     # Required/preferred skill matching
│   ├── scoring.py           # Weighted explainable scoring
│   ├── ranking.py           # Sorting + recommendation bands + reasons
│   ├── nlp_engine.py        # Cleaning/tokenizing/TF-IDF/cosine/semantic similarity
│   └── database.py          # SQLite screening history
├── utils/
│   ├── file_utils.py        # Secure filenames, temp storage, cleanup
│   └── validators.py        # Server-side validation (limits, dedupe, extensions)
├── templates/
│   ├── index.html           # Main single-page dashboard
│   ├── results.html         # Reference server-renderable results view
│   └── candidate.html       # Reference server-renderable candidate view
├── static/
│   ├── css/style.css
│   └── js/app.js
├── uploads/                 # Temp storage — files deleted immediately after parsing
├── exports/
└── tests/
    ├── generate_fixtures.py
    ├── fixtures/
    ├── run_all.py            # Offline test runner
    ├── test_parser.py
    ├── test_scoring.py
    ├── test_ranking.py
    └── test_upload.py
```

## 11. Sample Job Description

```
Required Skills: Python, SQL, Machine Learning, Flask
Preferred Skills: AWS, Docker, Power BI
Experience: 0-2 years
Education: MCA / B.Tech / M.Tech

Responsibilities:
Build and maintain backend services.
Collaborate with the data science team.
```

## 12. Expected Output (example, from the live test run)

| Rank | Candidate     | Overall Score | Recommendation |
|------|---------------|---------------|-----------------|
| 1    | Priya Sharma  | 78.5          | Recommend       |
| 2    | Ananya Rao    | 65.4          | Consider        |
| 3    | Ravi Kumar    | 19.0          | Reject          |

(Actual numbers depend on the resumes and JD supplied — every run is
computed live, nothing is pre-canned.)

## 13. Limitations

- Legacy `.doc` (pre-2007 binary format) parsing is best-effort text
  scraping — no pure-Python offline parser exists for the binary format,
  so heavily formatted `.doc` files may extract imperfectly. `.docx` and
  `.pdf` are fully supported.
- Skill/entity extraction uses a curated reference skill database plus
  regex heuristics rather than a trained NER model, so highly unusual
  resume formats may reduce field-extraction accuracy.
- Sentence-Transformer semantic matching is optional and requires
  installing `sentence-transformers` plus downloading model weights; the
  app is fully functional on TF-IDF + cosine similarity alone.
- Screening history is stored locally in SQLite; there is no
  multi-recruiter authentication in this version.

## 14. Future Scope

- OCR support for scanned/image-based resumes
- Multilingual resume processing
- Full transformer-based semantic matching by default
- Interview scheduling and email integration
- Recruiter authentication and role-based access
- Cloud deployment (Docker/Kubernetes)
- Explainable-AI visualizations and bias-detection auditing
- Persistent candidate database and job-portal integration


## Analytics Dashboard

After screening, the Results dashboard displays five live analytics visualizations from the actual screening data:

1. Candidate Score Comparison
2. Skill Match Comparison
3. Recommendation Distribution
4. Top Required Skills Coverage
5. Most Common Missing Skills

The charts use local HTML/CSS rendering, so they do not depend on an external Chart.js CDN and work reliably in Replit and local Flask environments.

## 12. Rooman AI Challenge Submission Pack

This repository is prepared for the **Rooman Technologies 24-Hour AI Agent Challenge — Resume Screening Agent**.

### Required deliverables included

- **Job Description:** `sample_data/job_description.txt`
- **Sample resumes:** `sample_resumes/` (PDF, DOCX, and TXT examples)
- **Ranked output:** `sample_output/ranked_candidates.csv`
- **JSON output:** `sample_output/ranked_candidates.json`
- **Scoring explanation:** Section 6 above
- **Tradeoffs and limitations:** described below
- **Runnable agent:** Flask application in `app.py`

### Agent workflow

`Job Description + Resume Files → Parse → Extract → NLP Similarity → Score → Rank → Explain → Export`

The system performs the complete input-to-output screening workflow and produces an ordered shortlist with explainable scores, strengths, missing skills, and recommendations.

### Challenge scoring approach

The screening score is deterministic and explainable. Required skills receive the highest weight, followed by semantic similarity, experience, preferred skills, education, and keyword overlap. This avoids fabricated scores and makes each candidate's result traceable.

### Tradeoffs and limitations

The current implementation intentionally avoids a mandatory paid LLM API. It uses TF-IDF/cosine similarity, rule-based extraction, and an optional Sentence-Transformers semantic layer. This makes the agent reproducible, offline-friendly, inexpensive, and easy to explain, but it can miss deeper contextual meaning and uncommon skill synonyms.

With more time, an LLM could be added for richer resume/JD reasoning while retaining the deterministic score as a transparent baseline.

### Sample run

1. Start the application with `python app.py`.
2. Paste `sample_data/job_description.txt` into the Job Description field.
3. Upload the files from `sample_resumes/`.
4. Click **Analyze Resumes**.
5. Review the ranking and use **Export CSV** / **Export JSON**.

The application supports **10 resumes per screening batch** and includes automated tests for the 10-resume limit and error handling.
