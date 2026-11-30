"""Embedding model checks. They load the real local model (a few seconds the first time)."""

import math

from app.index.embed import EMBEDDING_DIM, embed_query, embed_texts


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def test_one_normalized_vector_per_text_in_order():
    vectors = embed_texts(["def f(): pass", "hello world"])
    assert len(vectors) == 2
    assert all(len(v) == EMBEDDING_DIM for v in vectors)
    assert all(math.isclose(math.sqrt(dot(v, v)), 1.0, abs_tol=1e-3) for v in vectors)


def test_empty_list_gives_empty_list():
    assert embed_texts([]) == []


def test_query_vector_equals_text_vector():
    assert embed_query("strip whitespace") == embed_texts(["strip whitespace"])[0]


def test_related_code_is_closer_than_unrelated_code():
    query = embed_query("strip whitespace from a string")
    strip, connect = embed_texts(
        [
            "def clean(text):\n    return text.strip()",
            "def open_db(url):\n    return psycopg.connect(url)",
        ]
    )
    assert dot(query, strip) > dot(query, connect)
