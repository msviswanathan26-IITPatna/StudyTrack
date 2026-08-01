"""Part 3 - AI assistant: deterministic offline mock summarizer + semantic search.

Default mode is AI_MODE=mock (no API key, no network call). The mock mode alone
satisfies every acceptance criterion. An optional real mode could be plugged in
behind the AI_MODE environment variable; it is intentionally NOT required.
"""

import math
import os
import re
from typing import List

AI_MODE = os.getenv("AI_MODE", "mock")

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
