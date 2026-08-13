"""
Configuration for the AI Resume Screening & Candidate Ranking System.
All tunable constants, thresholds, and reference data live here.
"""

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# Upload / file handling
# ---------------------------------------------------------------------------
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
EXPORT_FOLDER = os.path.join(BASE_DIR, "exports")
DATABASE_PATH = os.path.join(BASE_DIR, "screening.db")

ALLOWED_EXTENSIONS = {"pdf", "docx", "doc", "txt"}
MAX_RESUMES = 10
MAX_FILE_SIZE_MB = 10
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

# ---------------------------------------------------------------------------
# Scoring weights (must sum to 100)
# ---------------------------------------------------------------------------
SCORE_WEIGHTS = {
    "required_skills": 40,
    "semantic_similarity": 20,
    "experience": 15,
    "preferred_skills": 10,
    "education": 10,
    "keyword_match": 5,
}
assert sum(SCORE_WEIGHTS.values()) == 100

# ---------------------------------------------------------------------------
# Recommendation thresholds
# ---------------------------------------------------------------------------
RECOMMENDATION_BANDS = [
    (85, 100.001, "Strongly Recommend"),
    (70, 85, "Recommend"),
    (50, 70, "Consider"),
    (0, 50, "Reject"),
]

# ---------------------------------------------------------------------------
# Reference skill database used for extraction & matching.
# Grouped so we can classify a matched term (programming language,
# framework, database, tool, soft skill, etc.)
# ---------------------------------------------------------------------------
SKILL_DB = {
    "programming_languages": [
        "python", "java", "javascript", "typescript", "c++", "c#", "c",
        "go", "golang", "rust", "ruby", "php", "swift", "kotlin", "scala",
        "r", "matlab", "perl", "dart", "sql", "html", "css", "bash", "shell",
    ],
    "frameworks": [
        "flask", "django", "fastapi", "spring", "spring boot", "react",
        "angular", "vue", "vue.js", "node.js", "nodejs", "express",
        "next.js", "nestjs", ".net", "asp.net", "laravel", "rails",
        "tensorflow", "pytorch", "keras", "scikit-learn", "sklearn",
        "pandas", "numpy", "opencv", "bootstrap", "jquery",
    ],
    "databases": [
        "mysql", "postgresql", "postgres", "mongodb", "sqlite", "oracle",
        "sql server", "mssql", "redis", "cassandra", "dynamodb",
        "firebase", "elasticsearch", "mariadb", "neo4j",
    ],
    "tools": [
        "git", "github", "gitlab", "docker", "kubernetes", "jenkins",
        "aws", "azure", "gcp", "google cloud", "power bi", "powerbi",
        "tableau", "excel", "jira", "confluence", "postman", "linux",
        "terraform", "ansible", "ci/cd", "cicd", "nginx", "apache",
        "kafka", "rabbitmq", "airflow", "spark", "hadoop",
    ],
    "concepts": [
        "machine learning", "deep learning", "artificial intelligence",
        "data science", "natural language processing", "nlp",
        "computer vision", "data analysis", "data engineering",
        "rest api", "restful api", "microservices", "agile", "scrum",
        "devops", "cloud computing", "big data", "etl", "oop",
        "object oriented programming", "data structures", "algorithms",
        "unit testing", "test driven development", "tdd",
    ],
    "soft_skills": [
        "communication", "teamwork", "leadership", "problem solving",
        "critical thinking", "time management", "adaptability",
        "collaboration", "creativity", "attention to detail",
        "analytical skills", "interpersonal skills", "presentation skills",
        "decision making", "conflict resolution", "mentoring",
    ],
}

# Flattened lookup: skill text -> category
ALL_SKILLS = {}
for _category, _skills in SKILL_DB.items():
    for _skill in _skills:
        ALL_SKILLS[_skill.lower()] = _category

# Common stopwords (built-in — no external NLTK download required).
STOPWORDS = set("""
a about above after again against all am an and any are aren't as at be
because been before being below between both but by can't cannot could
couldn't did didn't do does doesn't doing don't down during each few for
from further had hadn't has hasn't have haven't having he he'd he'll
he's her here here's hers herself him himself his how how's i i'd i'll
i'm i've if in into is isn't it it's its itself let's me more most
mustn't my myself no nor not of off on once only or other ought our ours
ourselves out over own same shan't she she'd she'll she's should
shouldn't so some such than that that's the their theirs them
themselves then there there's these they they'd they'll they're they've
this those through to too under until up very was wasn't we we'd we'll
we're we've were weren't what what's when when's where where's which
while who who's whom why why's with won't would wouldn't you you'd
you'll you're you've your yours yourself yourselves
""".split())

EDUCATION_KEYWORDS = [
    "mca", "b.tech", "btech", "m.tech", "mtech", "b.e", "be", "m.e", "me",
    "bsc", "b.sc", "msc", "m.sc", "bca", "mba", "phd", "ph.d",
    "bachelor", "master", "diploma", "12th", "10th", "graduate",
    "post graduate", "postgraduate", "doctorate",
]

NOT_FOUND = "Not Found"
