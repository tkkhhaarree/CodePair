"""Rerank search candidates with a cross-encoder (M3 step 4).

The reranker reads the query and ONE chunk together and outputs a relevance score (learned, not
a vector distance). Slower than the searches (one model run per pair, nothing precomputed), so
it only rescores the shortlist they found. Model set in .env (RERANKER_MODEL, pinned with
RERANKER_REVISION); runs locally on the CPU like the embedding model.
"""

import os
from functools import cache

from dotenv import load_dotenv

from app.index.store import embed_text
from app.schemas import SearchHit

MAX_TOKENS = 512  # query + chunk; longer pairs are cut off (MiniLM reads at most 512)
BATCH_SIZE = 16


@cache  # load once per process
def _model():
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    import torch
    from sentence_transformers import CrossEncoder

    load_dotenv()
    return CrossEncoder(
        os.environ["RERANKER_MODEL"],
        revision=os.environ.get("RERANKER_REVISION"),
        model_kwargs={"dtype": torch.float32},  # float16 is slow on CPUs
        max_length=MAX_TOKENS,
    )


def rerank(query: str, hits: list[SearchHit], k: int = 5) -> list[SearchHit]:
    """Rescore every candidate against the query; return the top k, score = reranker score.

    The reranker sees the same text as the embedding model (path + name + code).
    """
    if not hits:
        return []
    pairs = [(query, embed_text(hit.chunk)) for hit in hits]
    scores = _model().predict(pairs, batch_size=BATCH_SIZE, show_progress_bar=False)
    ranked = sorted(zip(hits, scores), key=lambda pair: pair[1], reverse=True)
    return [SearchHit(chunk=hit.chunk, score=float(score)) for hit, score in ranked[:k]]
