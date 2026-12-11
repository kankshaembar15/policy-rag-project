"""Small dependency-light decision helpers for evidence gating."""
import re

STOP_WORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "for", "is", "are", "was", "were",
    "what", "how", "many", "does", "do", "did", "can", "could", "who", "when", "where",
    "which", "would", "should", "be", "it", "this", "that", "from", "with", "on", "at",
    "days", "day", "policy", "document", "company", "employee", "employees", "provided",
    "provide", "entitled", "listed", "give", "get", "have", "has", "had", "year", "annual",
}


def lexical_support(question: str, passage: str) -> float:
    """Return the fraction of meaningful question terms present in a passage."""
    q_terms = {
        word.lower() for word in re.findall(r"[a-zA-Z0-9]+", question)
        if len(word) > 2 and word.lower() not in STOP_WORDS
    }
    p_terms = {word.lower() for word in re.findall(r"[a-zA-Z0-9]+", passage)}
    return len(q_terms & p_terms) / max(1, len(q_terms))


def should_abstain(hits, question: str, threshold: float) -> bool:
    """Fail closed if retrieval is empty, low-confidence, or lexically unsupported."""
    if not hits or hits[0][1] < threshold:
        return True
    return lexical_support(question, hits[0][0].text) < 0.20
