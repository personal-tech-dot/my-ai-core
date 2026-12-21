import json
import re
from pathlib import Path

from ai.infrastructure.engine_interface import BaseEngine


_STOP_WORDS = {
    "a", "an", "and", "are", "can", "do", "does", "for", "how", "i", "in",
    "is", "it", "me", "of", "please", "the", "this", "to", "what", "who",
    "you", "your",
}


def _normalise(value):
    value = str(value).casefold().replace("_", " ")
    return re.sub(r"\s+", " ", re.sub(r"[^\w]+", " ", value)).strip()


def _terms(value):
    terms = set(_normalise(value).split())
    normalized = set()
    for term in terms - _STOP_WORDS:
        if len(term) > 6 and term.endswith("able"):
            term = term[:-4]
        elif len(term) > 5 and term.endswith("ing"):
            term = term[:-3]
        elif len(term) > 5 and term.endswith("ies"):
            term = term[:-3] + "y"
        elif len(term) > 4 and term.endswith("s") and not term.endswith("sis"):
            term = term[:-1]
        normalized.add(term)
    return normalized


class KnowledgeEngine(BaseEngine):
    name = "knowledge"
    enabled_by_default = True

    def process(self, request, context=None):
        query = request.get("prompt", "") if isinstance(request, dict) else str(request)
        query = _normalise(query)
        query_terms = _terms(query)
        if not query:
            return {"found": False}

        root = Path(__file__).resolve().parents[3] / "knowledge"
        matches = []
        for path in sorted(root.glob("*.json")):
            dataset = json.loads(path.read_text(encoding="utf-8"))
            for entry in dataset.get("entries", []):
                answer = entry.get("answer") or entry.get("content")
                if not answer:
                    continue
                phrases = list(entry.get("keywords", []))
                phrases.extend((entry.get("topic", ""), entry.get("id", "")))
                normalised_phrases = [_normalise(phrase) for phrase in phrases if phrase]
                indexed = " ".join(
                    [*normalised_phrases, _normalise(answer)]
                )
                indexed_terms = _terms(indexed)
                phrase_match = any(
                    phrase == query or (len(phrase) > 2 and f" {phrase} " in f" {query} ")
                    for phrase in normalised_phrases
                )
                overlap = len(query_terms & indexed_terms)
                score = overlap + (10 if phrase_match else 0)
                if phrase_match or (
                    query_terms and overlap >= min(2, len(query_terms))
                ):
                    matches.append((score, path.name, entry, answer))

        if not matches:
            return {"found": False}

        score, source, entry, answer = max(matches, key=lambda match: match[0])
        return {
            "found": True,
            "answer": str(answer),
            "entry_id": str(entry.get("id", entry.get("topic", ""))),
            "source": source,
            "score": score,
        }
