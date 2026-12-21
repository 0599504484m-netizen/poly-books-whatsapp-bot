"""Whoosh-based FAQ retrieval with a small fallback for dependency-free syntax tests."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable

try:
    from whoosh.fields import ID, TEXT, Schema
    from whoosh.filedb.filestore import RamStorage
    from whoosh.qparser import OrGroup, QueryParser
    WHOOSH_AVAILABLE = True
except ImportError:  # The real deployment installs Whoosh from requirements.txt.
    ID = TEXT = Schema = RamStorage = OrGroup = QueryParser = None  # type: ignore[assignment]
    WHOOSH_AVAILABLE = False

_DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
_TATWEEL = "ـ"

# Common Arabic question/linking words are not useful for FAQ matching.
# Removing them prevents unrelated queries such as "ما حالة الطقس في المريخ؟"
# from matching an FAQ merely because both contain "ما" or "في".
_ARABIC_STOP_WORDS = {
    "ما", "ماذا", "متى", "اين", "وين", "كيف", "هل", "كم", "اي", "أي",
    "في", "من", "عن", "على", "الى", "او", "و", "ثم", "ب", "ل",
    "هذا", "هذه", "ذلك", "تلك", "هو", "هي", "هناك", "الذي", "التي",
}
_ENGLISH_STOP_WORDS = {
    "what", "when", "where", "why", "how", "is", "are", "the", "a", "an",
    "in", "on", "at", "to", "of", "do", "does", "can", "i", "you",
}
_STOP_WORDS = _ARABIC_STOP_WORDS | _ENGLISH_STOP_WORDS


def normalize_text(value: str) -> str:
    """Normalize common Arabic orthographic variants before indexing and querying."""
    value = _DIACRITICS.sub("", value).replace(_TATWEEL, "")
    value = value.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي"}))
    value = re.sub(r"[\u200e\u200f\u202a-\u202e]", " ", value)
    value = re.sub(r"[^\w\s]", " ", value, flags=re.UNICODE)
    return re.sub(r"\s+", " ", value).strip().lower()


def _meaningful_terms(value: str) -> list[str]:
    """Return normalized query terms after removing low-information stop words."""
    return [term for term in normalize_text(value).split() if term not in _STOP_WORDS]


@dataclass
class SimpleIndex:
    rows: list[tuple[str, str]]


def build_faq_index(rows: Iterable[tuple[Any, ...]]) -> tuple[Any, Any]:
    """Build an in-memory Whoosh index from SQLite rows as in the textbook."""
    prepared: list[tuple[str, str]] = []
    for row in rows:
        # Accept both (id, question, answer) and (question, answer).
        question, answer = (row[1], row[2]) if len(row) >= 3 else (row[0], row[1])
        prepared.append((normalize_text(str(question)), str(answer)))

    if not WHOOSH_AVAILABLE:
        return SimpleIndex(prepared), None

    schema = Schema(
        doc_id=ID(stored=True),
        question=TEXT(stored=True),
        answer=TEXT(stored=True),
    )
    index = RamStorage().create_index(schema)
    writer = index.writer()
    for i, (question, answer) in enumerate(prepared):
        writer.add_document(doc_id=str(i), question=question, answer=answer)
    writer.commit()
    parser = QueryParser("question", index.schema, group=OrGroup)
    return index, parser


def _fallback_find(question: str, index: SimpleIndex, threshold: float) -> str | None:
    query_terms = set(_meaningful_terms(question))
    if not query_terms:
        return None

    best_answer: str | None = None
    best_score = 0.0
    for stored_question, answer in index.rows:
        terms = set(_meaningful_terms(stored_question))
        if not terms:
            continue
        # Coverage is measured against meaningful query terms, not generic
        # Arabic words such as "ما" and "في".
        score = len(query_terms & terms) / len(query_terms)
        if score > best_score:
            best_score, best_answer = score, answer

    # In fallback mode use a fractional threshold; Whoosh mode uses its own
    # ranking scale, with an additional lexical-coverage check below.
    return best_answer if best_score >= min(max(threshold, 0.0), 1.0) else None


def find_answer(
    question: str,
    index: Any,
    parser: Any,
    threshold: float = 1.0,
) -> str | None:
    """Return a relevant FAQ only when its Whoosh score and term coverage qualify."""
    query_terms = _meaningful_terms(question or "")
    if not query_terms:
        return None

    if not WHOOSH_AVAILABLE or isinstance(index, SimpleIndex):
        return _fallback_find(question, index, threshold)

    # Use only informative terms in Whoosh. Searching the original question
    # with OrGroup lets common words dominate and can return unrelated answers.
    query = parser.parse(" ".join(query_terms))
    with index.searcher() as searcher:
        results = searcher.search(query, limit=20)
        for result in results:
            if result.score < threshold:
                continue

            stored_terms = set(_meaningful_terms(result.get("question", "")))
            overlap = len(set(query_terms) & stored_terms)
            coverage = overlap / len(set(query_terms))

            # Require at least half of the meaningful query terms to match.
            # This rejects accidental one-word matches while allowing normal
            # wording differences when the important nouns/verbs are shared.
            if overlap == 0 or coverage < 0.5:
                continue

            return result["answer"]

    return None
