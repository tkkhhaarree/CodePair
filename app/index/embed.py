"""Turn text into embeddings (vectors that stand for meaning), with a local model (M3 step 3).

The model is set in .env (EMBEDDING_MODEL, pinned with EMBEDDING_REVISION) and runs on this
machine's CPU through sentence-transformers: no API cost, and the code never leaves the machine.
The same model must embed both the chunks and the queries, or their vectors can't be compared.
"""

import os
from functools import cache

from dotenv import load_dotenv

EMBEDDING_DIM = 768  # numbers per vector; must match the model and the `embedding` column
MAX_TOKENS = 2048  # longer texts are cut off; keeps CPU time bounded (only very long chunks)
BATCH_SIZE = 16  # texts per model run


@cache  # load the model once per process (takes seconds), then reuse it
def _model():
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")  # harmless Windows warning
    import torch
    from sentence_transformers import SentenceTransformer

    load_dotenv()
    model = SentenceTransformer(
        os.environ["EMBEDDING_MODEL"],
        revision=os.environ.get("EMBEDDING_REVISION"),
        model_kwargs={"dtype": torch.float32},  # float16 is slow on CPUs
    )
    model.max_seq_length = MAX_TOKENS
    dim = model.get_embedding_dimension()
    if dim != EMBEDDING_DIM:
        raise ValueError(f"model makes {dim}-number vectors, the database expects {EMBEDDING_DIM}")
    return model


def embed_texts(texts: list[str], show_progress: bool = False) -> list[list[float]]:
    """One vector per text, same order. Vectors are normalized (length 1), so cosine similarity
    is just their dot product."""
    if not texts:
        return []
    vectors = _model().encode(
        texts,
        batch_size=BATCH_SIZE,
        normalize_embeddings=True,
        show_progress_bar=show_progress,
    )
    return vectors.tolist()  # numpy array -> plain Python lists


def embed_query(text: str) -> list[float]:
    """The vector of one search query."""
    return embed_texts([text])[0]
