"""The reranker with the real model (loads it once; the first run downloads it)."""

from app.retrieve.rerank import rerank
from app.schemas import CodeChunk, SearchHit


def hit(name: str, text: str, score: float) -> SearchHit:
    chunk = CodeChunk(
        id=f"pkg/mod.py::{name}",
        path="pkg/mod.py",
        language="python",
        kind="function",
        qualname=name,
        start_line=1,
        end_line=text.count("\n") + 1,
        text=text,
    )
    return SearchHit(chunk=chunk, score=score)


CANDIDATES = [
    # the relevant chunk comes LAST with the lowest first-stage score, so the order must change
    hit("total", "def total(prices):\n    return sum(prices)", 0.9),
    hit("open_db", "def open_db(url):\n    return psycopg.connect(url)", 0.8),
    hit("clean", "def clean(text):\n    return text.strip()", 0.1),
]


def test_relevant_chunk_moves_to_the_top():
    ranked = rerank("remove whitespace from both ends of a string", CANDIDATES, k=3)
    assert ranked[0].chunk.qualname == "clean"


def test_keeps_top_k_with_new_scores_highest_first():
    ranked = rerank("remove whitespace from both ends of a string", CANDIDATES, k=2)
    assert len(ranked) == 2
    assert ranked[0].score >= ranked[1].score
    assert ranked[0].score != 0.1  # reranker score, not the first-stage one


def test_no_candidates():
    assert rerank("anything", [], k=5) == []
