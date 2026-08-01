"""Part 3 - AI assistant: deterministic offline mock summarizer + semantic search.

Default mode is AI_MODE=mock (no API key, no network call). The mock mode alone
satisfies every acceptance criterion. An optional real mode could be plugged in
behind the AI_MODE environment variable; it is intentionally NOT required.
"""

import math
import os
import re
from typing import List, Optional

import requests

AI_MODE = os.getenv("AI_MODE", "mock")

# ---------------------------------------------------------------------------
# Optional real semantic search: Google Gemini embeddings.
#
# If GEMINI_API_KEY is unset, every function below that touches Gemini
# simply isn't called - main.py checks GEMINI_API_KEY itself and falls back
# to search_notes_dynamic() (TF-IDF, fully offline, free) automatically.
# Nothing here breaks the app for anyone who hasn't set up a key.
# ---------------------------------------------------------------------------
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_EMBED_MODEL = "models/gemini-embedding-001"
GEMINI_EMBED_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/{GEMINI_EMBED_MODEL}:embedContent"
)
# 768 is Google's recommended truncation of the model's native 3072-dim
# output - smaller/faster to store and compare with negligible quality loss.
GEMINI_OUTPUT_DIMENSIONS = 768

# ---------------------------------------------------------------------------
# Sample notes dataset (copied verbatim from the assignment)
# ---------------------------------------------------------------------------
notes = [
    {"id": 1, "text": "Binary search requires a sorted array and repeatedly halves the search range using a midpoint comparison."},
    {"id": 2, "text": "Insertion sort builds a sorted list one element at a time by shifting larger elements to the right."},
    {"id": 3, "text": "FastAPI uses Pydantic models to validate request bodies and automatically generates Swagger documentation."},
    {"id": 4, "text": "SQL joins combine rows from two tables using a matching column, such as inner join, left join, and full join."},
    {"id": 5, "text": "Prompt engineering structures a task, context, constraints, and desired output format to guide an LLM's response."},
]

# Fixed 12-word vocabulary, in this exact order.
VOCABULARY = [
    "sort", "search", "binary", "insertion", "sql", "join",
    "fastapi", "pydantic", "prompt", "llm", "database", "validate",
]

# Trivial words ignored when deriving a topic in summarize_notes.
_STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "is", "are", "for",
    "on", "with", "by", "it", "this", "that", "as", "at", "be", "from",
    "was", "were", "has", "have", "its", "into", "when", "which", "then",
}


def _tokenize(text: str) -> List[str]:
    """Lower-case, then split on any run of non-alphanumeric characters.

    Spaces, punctuation and apostrophes all act as separators, so
    "LLM's" -> ["llm", "s"]. Only exact whole tokens are produced
    ("sorted" stays "sorted"; it never counts toward "sort").
    """
    return [token for token in re.split(r"[^a-z0-9]+", text.lower()) if token]


# ---------------------------------------------------------------------------
# Task 1 - deterministic mock summarizer
# ---------------------------------------------------------------------------
def summarize_notes(raw_text: str) -> dict:
    """Return exactly {"topic": str, "key_points": list[str], "difficulty": str}.

    Documented mock rules (fully deterministic, zero network access):
      * topic      -> the most frequent non-trivial word: length >= 4 and not a
                      stopword; ties broken by earliest first appearance.
                      Falls back to the literal "untitled" when no such word
                      exists (including empty / whitespace-only input).
      * key_points -> split input into sentences on . ! ? and keep up to 3
                      non-empty sentences, whitespace-stripped.
      * difficulty -> total word count: < 40 -> "easy", 40-100 -> "medium",
                      > 100 -> "hard". (Word count 0 falls under < 40 -> "easy".)
    """
    # Empty-input edge case: never raise; return the fixed shape.
    if raw_text is None or raw_text.strip() == "":
        return {"topic": "untitled", "key_points": [], "difficulty": "easy"}

    # difficulty - fixed word-count thresholds.
    word_count = len(raw_text.split())
    if word_count < 40:
        difficulty = "easy"
    elif word_count <= 100:
        difficulty = "medium"
    else:
        difficulty = "hard"

    # topic - most frequent non-trivial word (ties -> earliest appearance).
    frequency = {}
    first_seen = {}
    for index, token in enumerate(_tokenize(raw_text)):
        if len(token) >= 4 and token not in _STOPWORDS:
            frequency[token] = frequency.get(token, 0) + 1
            if token not in first_seen:
                first_seen[token] = index
    if frequency:
        topic = max(frequency, key=lambda t: (frequency[t], -first_seen[t]))
    else:
        topic = "untitled"

    # key_points - up to 3 non-empty, stripped sentences.
    key_points = []
    for sentence in re.split(r"[.!?]", raw_text):
        stripped = sentence.strip()
        if stripped:
            key_points.append(stripped)
        if len(key_points) == 3:
            break

    return {"topic": topic, "key_points": key_points, "difficulty": difficulty}


# ---------------------------------------------------------------------------
# Task 3 - deterministic mock embedding
# ---------------------------------------------------------------------------
def mock_embed(text: str) -> List[float]:
    """Fixed-vocabulary word-count vector - always exactly 12 numbers,
    in VOCABULARY order. An empty string embeds to twelve zeros."""
    tokens = _tokenize(text)
    counts = {}
    for token in tokens:
        counts[token] = counts.get(token, 0) + 1
    return [float(counts.get(word, 0)) for word in VOCABULARY]


# ---------------------------------------------------------------------------
# Task 4 - cosine similarity from first principles
# ---------------------------------------------------------------------------
def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    """dot(a, b) / (|a| * |b|), computed by hand (math.sqrt only).

    Zero-vector edge case: if either vector's L2 norm is exactly 0, return 0.0
    directly - never divide by zero, never raise.
    """
    dot_product = 0.0
    for a, b in zip(vec_a, vec_b):
        dot_product += a * b

    magnitude_a = math.sqrt(sum(a * a for a in vec_a))
    magnitude_b = math.sqrt(sum(b * b for b in vec_b))

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0
    return dot_product / (magnitude_a * magnitude_b)


# ---------------------------------------------------------------------------
# Task 5 - semantic search over the notes list
# ---------------------------------------------------------------------------
def search_notes(query: str) -> List[dict]:
    """Rank every note by cosine similarity to the query, descending.

    If the query embeds to an all-zero vector (empty query, or only
    out-of-vocabulary words), every score is 0.0 and the notes are returned
    in their original id order - the request never fails.
    """
    query_vector = mock_embed(query)

    results = []
    for note in notes:
        note_vector = mock_embed(note["text"])
        score = cosine_similarity(query_vector, note_vector)
        results.append({"id": note["id"], "text": note["text"], "score": round(score, 4)})

    if all(value == 0 for value in query_vector):
        return results  # original id order, all scores 0.0

    # Python's sort is stable: equal scores keep their original id order.
    results.sort(key=lambda item: item["score"], reverse=True)
    return results


# ---------------------------------------------------------------------------
# Upgrade: TF-IDF search over a dynamic, persistent note set.
#
# search_notes() above is deliberately left untouched - it is the original
# assignment-graded mock mode (fixed 12-word vocabulary, fixed 5-note demo
# list). It stays correct and callable, but the live AI Helper now calls
# search_notes_dynamic() instead, which:
#   * builds its vocabulary from whatever notes actually exist (no more
#     hardcoded 12-word cap - it can search "anything" a student saves), and
#   * weights words by TF-IDF, so common words across every note (e.g. "the",
#     "sort") matter less than words distinctive to a specific note.
# Still fully hand-rolled, still zero network calls, still free.
# ---------------------------------------------------------------------------
def _build_vocabulary(tokenized_docs: List[List[str]]) -> List[str]:
    """Union of every token across all documents, sorted for determinism."""
    vocabulary = set()
    for tokens in tokenized_docs:
        vocabulary.update(tokens)
    return sorted(vocabulary)


def _term_frequencies(tokens: List[str]) -> dict:
    """Raw term frequency: count of each token divided by document length."""
    counts = {}
    for token in tokens:
        counts[token] = counts.get(token, 0) + 1
    total = len(tokens) or 1  # guard: avoid dividing by zero for an empty doc
    return {word: count / total for word, count in counts.items()}


def _inverse_document_frequencies(
    tokenized_docs: List[List[str]], vocabulary: List[str]
) -> dict:
    """Smoothed IDF: log((N + 1) / (doc_count_containing_word + 1)) + 1.

    The +1 smoothing means a word appearing in every document still gets a
    small positive weight instead of exactly 0, and division by zero is
    never possible even for a brand-new, never-seen word.
    """
    num_docs = len(tokenized_docs)
    idf = {}
    for word in vocabulary:
        doc_count = sum(1 for tokens in tokenized_docs if word in tokens)
        idf[word] = math.log((num_docs + 1) / (doc_count + 1)) + 1
    return idf


def _tfidf_vector(tokens: List[str], vocabulary: List[str], idf: dict) -> List[float]:
    """Project one document's tokens into a TF-IDF vector, in vocabulary order."""
    tf = _term_frequencies(tokens)
    return [tf.get(word, 0.0) * idf.get(word, 0.0) for word in vocabulary]


def search_notes_dynamic(query: str, notes_list: List[dict]) -> List[dict]:
    """Rank an arbitrary list of {"id", "text"} note dicts against `query`
    using hand-rolled TF-IDF + the same cosine_similarity() from Task 4.

    Vocabulary and IDF weights are rebuilt from the current notes_list on
    every call, so newly added notes are searchable immediately - there is
    no fixed word list and no retraining step.

    Same zero-vector contract as search_notes(): an empty query, or a query
    made entirely of words no note contains, yields score 0.0 for every note
    in original list order - never a division-by-zero, never an error.
    """
    if not notes_list:
        return []

    tokenized_notes = [_tokenize(note["text"]) for note in notes_list]
    vocabulary = _build_vocabulary(tokenized_notes)
    idf = _inverse_document_frequencies(tokenized_notes, vocabulary)

    query_tokens = _tokenize(query)
    query_vector = _tfidf_vector(query_tokens, vocabulary, idf)

    results = []
    for note, tokens in zip(notes_list, tokenized_notes):
        note_vector = _tfidf_vector(tokens, vocabulary, idf)
        score = cosine_similarity(query_vector, note_vector)
        results.append({"id": note["id"], "text": note["text"], "score": round(score, 4)})

    if all(value == 0 for value in query_vector):
        return results  # original id order, all scores 0.0

    results.sort(key=lambda item: item["score"], reverse=True)
    return results


# ---------------------------------------------------------------------------
# Real semantic search: Google Gemini embeddings (gemini-embedding-001).
#
# This is what actually closes the gap TF-IDF can't: embeddings place text
# in a meaning-based vector space, so "car" and "automobile" land close
# together even though they share no letters. TF-IDF can never do that -
# it only counts literal words. Gemini's free tier covers a course
# project's usage comfortably (see README for how to get a key).
# ---------------------------------------------------------------------------
def gemini_embed(text: str, task_type: str) -> Optional[List[float]]:
    """Call Gemini's embedContent endpoint for one piece of text.

    task_type is "RETRIEVAL_QUERY" for a search query, or
    "RETRIEVAL_DOCUMENT" for a note being indexed - Gemini optimizes the
    embedding differently for each role, which measurably improves search
    relevance versus embedding both the same way.

    Returns the embedding vector, or None on ANY failure (no key configured,
    network error, bad response, rate limit, etc.) - callers must treat None
    as "fall back to TF-IDF", never as an exception to propagate. A live
    student-facing search box should never 500 just because a third-party
    API had a bad moment.
    """
    if not GEMINI_API_KEY or not text.strip():
        return None

    try:
        response = requests.post(
            GEMINI_EMBED_URL,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": GEMINI_API_KEY,
            },
            json={
                "content": {"parts": [{"text": text}]},
                "taskType": task_type,
                "outputDimensionality": GEMINI_OUTPUT_DIMENSIONS,
            },
            timeout=10,
        )
        response.raise_for_status()
        payload = response.json()
        # Singular `content` input -> {"embedding": {"values": [...]}}.
        values = payload.get("embedding", {}).get("values")
        if not values:
            return None
        return [float(v) for v in values]
    except (requests.RequestException, ValueError, KeyError, TypeError) as error:
        # Never crash the request over a third-party API hiccup - log and
        # let the caller fall back to TF-IDF instead.
        print(f"[ai_service] Gemini embed call failed, falling back to TF-IDF: {error}")
        return None
