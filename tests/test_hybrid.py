"""rrf_merge: pure function, no database or model needed."""

import pytest

from app.retrieve.hybrid import RRF_K, rrf_merge
from app.schemas import CodeChunk, SearchHit


def hit(name: str, score: float = 0.5) -> SearchHit:
    chunk = CodeChunk(
        id=f"pkg/mod.py::{name}",
        path="pkg/mod.py",
        language="python",
        kind="function",
        qualname=name,
        start_line=1,
        end_line=2,
        text=f"def {name}():\n    pass",
    )
    return SearchHit(chunk=chunk, score=score)


def names(hits: list[SearchHit]) -> list[str]:
    return [h.chunk.qualname for h in hits]


def test_found_by_both_beats_top_of_one():
    keyword = [hit("a"), hit("d"), hit("b")]
    vector = [hit("c"), hit("b"), hit("e")]
    merged = rrf_merge([keyword, vector])
    assert merged[0].chunk.qualname == "b"


def test_each_chunk_once_with_rrf_total():
    keyword = [hit("a"), hit("b")]
    vector = [hit("b"), hit("c")]
    merged = rrf_merge([keyword, vector])
    assert sorted(names(merged)) == ["a", "b", "c"]
    scores = {h.chunk.qualname: h.score for h in merged}
    assert scores["b"] == pytest.approx(1 / (RRF_K + 2) + 1 / (RRF_K + 1))
    assert scores["a"] == pytest.approx(1 / (RRF_K + 1))
    assert scores["c"] == pytest.approx(1 / (RRF_K + 2))


def test_original_scores_are_ignored():
    # a huge score at rank 2 must not beat rank 1: only positions count
    merged = rrf_merge([[hit("a", score=0.01), hit("b", score=999.0)]])
    assert names(merged) == ["a", "b"]


def test_sorted_highest_first():
    merged = rrf_merge([[hit("a"), hit("b"), hit("c")], [hit("c"), hit("b")]])
    assert [h.score for h in merged] == sorted((h.score for h in merged), reverse=True)


def test_empty_inputs():
    assert rrf_merge([]) == []
    assert rrf_merge([[], []]) == []
    assert names(rrf_merge([[hit("a")], []])) == ["a"]
