"""Merge several ranked result lists into one (M3 step 4): reciprocal rank fusion (RRF).

Keyword scores (ts_rank, ~0.06) and vector scores (cosine, ~0.7) are on different scales, so
RRF ignores scores and uses positions: a chunk gets 1 / (RRF_K + rank) from every list it is in
(rank 1 = top), and the totals decide the order. Found by both searches beats top of one.
"""

from app.schemas import SearchHit

RRF_K = 60  # damping constant from the RRF paper; keeps #1 from outweighing "found by both"


def rrf_merge(result_lists: list[list[SearchHit]]) -> list[SearchHit]:
    """One list with each chunk once, score = its RRF total, highest first."""
    merged = {}
    chunks = {}

    for r_list in result_lists:
        for i, hit in enumerate(r_list):
            rank = i + 1
            chunk = hit.chunk
            if chunk.id not in merged:
                merged[chunk.id] = 0
                chunks[chunk.id] = chunk

            merged[chunk.id] += 1 / (RRF_K + rank)

    sorted_merged_list = sorted(merged, key=lambda k: -merged[k])

    search_hits = []

    for chunk_id in sorted_merged_list:
        chunk = chunks[chunk_id]
        search_hits.append(SearchHit(chunk=chunk, score=merged[chunk_id]))

    return search_hits
