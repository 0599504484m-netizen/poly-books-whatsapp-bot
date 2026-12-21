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
def normalize_text(value: str) -> str:
    """Normalize common Arabic orthographic variants before indexing and querying."""
    value = _DIACRITICS.sub("", value).replace(_TATWEEL, "")
    value = value.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي"}))
    value = re.sub(r"[\u200e\u200f\u202a-\u202e]", " ", value)
    value = re.sub(r"[^\w\s]", " ", value, flags=re.UNICODE)
    return re.sub(r"\s+", " ", value).strip().lower()


# Common Arabic function words and question particles. Removing these from both
# indexed FAQ text and incoming queries prevents generic words such as "ما" and
# "في" from creating false matches for unrelated questions.
_ARABIC_STOP_WORDS = {
    "ما", "ماذا", "هل", "في", "من", "الى", "إلى", "عن", "على", "مع",
    "هذا", "هذه", "ذلك", "تلك", "هو", "هي", "كم", "متى", "اين", "أين",
    "اي", "أي", "يا", "او", "أو", "و", "ثم", "ب", "ل", "ك",
}


def _search_text(value: str) -> str:
    """Normalize Arabic text and discard high-frequency function words."""
    return " ".join(
        token for token in normalize_text(value).split()
        if token not in _ARABIC_STOP_WORDS
    )


@dataclass
class SimpleIndex:
    rows: list[tuple[str, str]]


def build_faq_index(rows: Iterable[tuple[Any, ...]]) -> tuple[Any, Any]:
    """Build an in-memory Whoosh index from SQLite rows as in the textbook."""
    prepared: list[tuple[str, str]] = []
    for row in rows:
        # Accept both (id, question, answer) and (question, answer).
        question, answer = (row[1], row[2]) if len(row) >= 3 else (row[0], row[1])
        prepared.append((_search_text(str(question)), str(answer)))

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
    query_terms = set(_search_text(question).split())
    if not query_terms:
        return None
    best_answer: str | None = None
    best_score = 0.0
    for stored_question, answer in index.rows:
        terms = set(stored_question.split())
        if not terms:
            continue
        score = len(query_terms & terms) / max(1, len(query_terms))
        if score > best_score:
            best_score, best_answer = score, answer
    # In fallback mode use a fractional threshold; Whoosh mode uses its own score scale.
    return best_answer if best_score >= min(max(threshold, 0.0), 1.0) else None


def find_answer(
    question: str,
    index: Any,
    parser: Any,
    threshold: float = 1.0,
) -> str | None:
    """Return the top answer only when the best Whoosh score clears the threshold."""
    if not question or not _search_text(question):
        return None
    if not WHOOSH_AVAILABLE or isinstance(index, SimpleIndex):
        return _fallback_find(question, index, threshold)

    query = parser.parse(_search_text(question))
    with index.searcher() as searcher:
        results = searcher.search(query, limit=1)
        if not results or results.score(0) < threshold:
            return None
        return results[0]["answer"]
