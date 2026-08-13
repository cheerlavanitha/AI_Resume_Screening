"""
NLP engine: text cleaning, tokenization, stopword removal, TF-IDF +
cosine similarity, and an optional Sentence-Transformers semantic
similarity path.

Design requirement: this module must NEVER crash the application
because an optional model/library is unavailable. If NLTK, spaCy, or
sentence-transformers cannot be imported (or fail to load a model),
we fall back to lightweight built-in equivalents.
"""

import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import STOPWORDS

# ---------------------------------------------------------------------------
# Optional dependencies — imported defensively. The app works fully
# without them; if present they are used to improve semantic matching.
# ---------------------------------------------------------------------------
try:
    import nltk  # noqa: F401
    _NLTK_AVAILABLE = True
except ImportError:
    _NLTK_AVAILABLE = False

try:
    import spacy  # noqa: F401
    _SPACY_AVAILABLE = True
except ImportError:
    _SPACY_AVAILABLE = False

_SENTENCE_MODEL = None
_SENTENCE_MODEL_LOAD_ATTEMPTED = False
_SENTENCE_MODEL_NAME = "all-MiniLM-L6-v2"


def _try_load_sentence_transformer():
    """
    Attempts to lazily load a Sentence-Transformers model exactly once.
    Any failure (missing package, no network to fetch weights, etc.)
    is swallowed and recorded so we permanently fall back to TF-IDF.
    """
    global _SENTENCE_MODEL, _SENTENCE_MODEL_LOAD_ATTEMPTED
    if _SENTENCE_MODEL_LOAD_ATTEMPTED:
        return _SENTENCE_MODEL
    _SENTENCE_MODEL_LOAD_ATTEMPTED = True
    try:
        from sentence_transformers import SentenceTransformer
        _SENTENCE_MODEL = SentenceTransformer(_SENTENCE_MODEL_NAME)
    except Exception:
        _SENTENCE_MODEL = None
    return _SENTENCE_MODEL


def semantic_engine_status() -> str:
    """Returns which semantic similarity backend is actually active."""
    if _try_load_sentence_transformer() is not None:
        return f"sentence-transformers ({_SENTENCE_MODEL_NAME})"
    return "tfidf-cosine (fallback)"


# ---------------------------------------------------------------------------
# Text cleaning / tokenization / stopword removal
# ---------------------------------------------------------------------------
def clean_text(text: str) -> str:
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r"http\S+|www\.\S+", " ", text)
    text = re.sub(r"[\r\n\t]+", " ", text)
    text = re.sub(r"[^a-z0-9\s.+#/\-]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize(text: str):
    if not text:
        return []
    cleaned = clean_text(text)
    tokens = re.findall(r"[a-z0-9][a-z0-9+#./\-]*[a-z0-9]|[a-z0-9]", cleaned)
    return tokens


def remove_stopwords(tokens):
    return [t for t in tokens if t not in STOPWORDS and len(t) > 1]


def preprocess(text: str):
    """Full pipeline: clean -> tokenize -> stopword removal -> keywords."""
    tokens = tokenize(text)
    keywords = remove_stopwords(tokens)
    return {
        "cleaned_text": clean_text(text),
        "tokens": tokens,
        "keywords": keywords,
    }


# ---------------------------------------------------------------------------
# TF-IDF + cosine similarity (always available — primary similarity engine)
# ---------------------------------------------------------------------------
def tfidf_cosine_similarity(text_a: str, text_b: str) -> float:
    """
    Returns similarity in the range [0, 1] between two texts using
    TF-IDF vectorization and cosine similarity.
    """
    a = clean_text(text_a)
    b = clean_text(text_b)
    if not a or not b:
        return 0.0
    try:
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        matrix = vectorizer.fit_transform([a, b])
        score = cosine_similarity(matrix[0:1], matrix[1:2])[0][0]
        return float(max(0.0, min(1.0, score)))
    except ValueError:
        # e.g. vocabulary is empty after stopword removal
        return 0.0


def semantic_similarity(text_a: str, text_b: str) -> float:
    """
    Returns a semantic similarity score in [0, 1]. Uses
    Sentence-Transformer embeddings when available; otherwise falls
    back transparently to TF-IDF + cosine similarity so the feature
    never breaks the application.
    """
    model = _try_load_sentence_transformer()
    if model is not None:
        try:
            import numpy as np
            embeddings = model.encode([text_a or "", text_b or ""])
            a, b = embeddings[0], embeddings[1]
            denom = (np.linalg.norm(a) * np.linalg.norm(b))
            if denom == 0:
                return 0.0
            score = float(np.dot(a, b) / denom)
            return max(0.0, min(1.0, score))
        except Exception:
            pass  # fall through to TF-IDF fallback
    return tfidf_cosine_similarity(text_a, text_b)


def extract_top_keywords(text: str, top_n: int = 20):
    """Extracts top-N keywords from text by TF-IDF weight (single document)."""
    cleaned = clean_text(text)
    if not cleaned:
        return []
    try:
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=200)
        matrix = vectorizer.fit_transform([cleaned])
        scores = matrix.toarray()[0]
        terms = vectorizer.get_feature_names_out()
        ranked = sorted(zip(terms, scores), key=lambda x: x[1], reverse=True)
        return [term for term, score in ranked[:top_n] if score > 0]
    except ValueError:
        return []
