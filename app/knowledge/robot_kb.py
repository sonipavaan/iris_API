import json
import os
from app.core.config import settings

GENERAL = "_general"

SEED_FACTS: dict[str, str] = {
    "what is cfe8 error": (
        "CFE8 is a CC-Link IE Field Basic communication error, typically indicating the connection "
        "between the CR800-D controller and the network switch is not establishing properly."
    ),
    "what is the melfa rv-4frl": (
        "The MELFA RV-4FRL is a vertically articulated 6-axis robot arm from Mitsubishi Electric "
        "(6 degrees of freedom, joints J1 through J6), controlled via a CR800-D controller."
    ),
}


def _load_cache() -> dict:
    if os.path.exists(settings.kb_cache_path):
        with open(settings.kb_cache_path, "r") as f:
            return json.load(f)
    return {}


def _save_cache(cache: dict):
    with open(settings.kb_cache_path, "w") as f:
        json.dump(cache, f, indent=2)


def _normalize(q: str) -> str:
    return q.strip().lower().rstrip("?")


STOPWORDS = {
    "what", "is", "the", "a", "an", "of", "in", "on", "to", "do", "does",
    "are", "you", "mean", "it", "that", "this", "for", "how", "many",
    "much", "there", "was", "were", "be", "and", "or",
}


def _content_words(text: str) -> set:
    return {w for w in text.split() if w not in STOPWORDS}


def _word_overlap(a: str, b: str) -> float:
    """
    How similar two questions are, based on their MEANINGFUL words only —
    filler words like "what", "is", "the" are stripped out first so that
    two unrelated questions don't score as similar just because they share
    ordinary sentence structure (e.g. both being phrased as "what is...").
    """
    words_a = _content_words(a)
    words_b = _content_words(b)
    if not words_a or not words_b:
        return 0.0
    shorter_len = min(len(words_a), len(words_b))
    overlap = len(words_a & words_b)
    return overlap / shorter_len


MATCH_THRESHOLD = 0.75  # how similar two questions must be to count as "the same question"
MIN_CONTENT_WORDS_SHARED = 2  # require at least this many real (non-filler) words in common


def find_local_answer(question: str, robot_id: str | None = None) -> str | None:
    norm = _normalize(question)
    scope = robot_id or GENERAL

    if norm in SEED_FACTS:
        return SEED_FACTS[norm]

    cache = _load_cache()
    robot_facts = cache.get(scope, {})
    general_facts = cache.get(GENERAL, {})

    if norm in robot_facts:
        return robot_facts[norm]
    if norm in general_facts:
        return general_facts[norm]

    # Fuzzy fallback: only match if the questions are genuinely similar —
    # both a high overlap ratio AND enough real shared words, so a single
    # incidental word (e.g. both just mentioning "melfa") can't trigger a
    # false match on its own. Picks the BEST match above threshold.
    best_score, best_answer = 0.0, None
    for known_q, answer in {**SEED_FACTS, **robot_facts, **general_facts}.items():
        shared = len(_content_words(norm) & _content_words(known_q))
        if shared < MIN_CONTENT_WORDS_SHARED:
            continue
        score = _word_overlap(norm, known_q)
        if score > best_score:
            best_score, best_answer = score, answer

    if best_score >= MATCH_THRESHOLD:
        return best_answer
    return None


def learn_answer(question: str, answer: str, robot_id: str | None = None):
    cache = _load_cache()
    scope = robot_id or GENERAL
    cache.setdefault(scope, {})
    cache[scope][_normalize(question)] = answer
    _save_cache(cache)


def learn_facts_bulk(facts: dict[str, str], robot_id: str) -> int:
    cache = _load_cache()
    cache.setdefault(robot_id, {})
    for q, a in facts.items():
        cache[robot_id][_normalize(q)] = a
    _save_cache(cache)
    return len(facts)


def facts_for_robot(robot_id: str) -> dict:
    cache = _load_cache()
    return cache.get(robot_id, {})
