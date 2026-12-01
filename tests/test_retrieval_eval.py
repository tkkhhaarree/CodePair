"""The retrieval eval's scoring helpers and its test set (no database or model needed)."""

from evals.run_retrieval_eval import TYPES, QueryResult, first_hit_rank, load_queries, summarise


def test_rank_of_first_needed():
    assert first_hit_rank(["a", "b", "c"], {"b"}) == 2
    assert first_hit_rank(["a", "b", "c"], {"a"}) == 1


def test_first_of_several_needed_counts():
    assert first_hit_rank(["a", "b", "c"], {"c", "b"}) == 2


def test_none_when_missed():
    assert first_hit_rank(["a", "b"], {"z"}) is None
    assert first_hit_rank([], {"a"}) is None


def result(qid, qtype, rank, mode="keyword"):
    return QueryResult(qid, qtype, "q", mode, rank, [], 0.5)


def test_summary_counts_hits_per_type():
    rows = [result("n1", "name", 1), result("n2", "name", None), result("e1", "english", 3)]
    s = summarise(rows, ["keyword"])["keyword"]
    assert s["by_type"]["name"] == {"hits": 1, "total": 2, "recall": 0.5}
    assert s["by_type"]["code"]["recall"] is None  # no code queries: n/a, not a crash
    assert s["by_type"]["all"]["hits"] == 2
    assert s["mean_rank_of_hits"] == 2.0


def test_query_file_is_well_formed():
    queries = load_queries()
    assert len({q["id"] for q in queries}) == len(queries)
    for q in queries:
        assert q["type"] in TYPES
        assert q["query"].strip() and q["needed"]
