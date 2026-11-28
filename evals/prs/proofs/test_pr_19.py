"""Proof that the bug planted in pr_19 is real.

Run with marshmallow's venv (it imports whatever branch is checked out in D:\\marshmallow):
    D:\\marshmallow\\.venv\\Scripts\\python.exe -m pytest D:\\CodePair\\evals\\prs\\proofs\\test_pr_19.py

Expected: PASSES on demo-main, FAILS on pr-19-is-collection-fast.
Never shown to the reviewer or developer agents.
"""

from marshmallow import Schema, fields


class QueryResult:
    """Like a Django QuerySet / SQLAlchemy result: you can loop over it, but it is not a list."""

    def __init__(self, rows):
        self.rows = rows

    def __iter__(self):
        return iter(self.rows)


class ArticleSchema(Schema):
    title = fields.String()
    tags = fields.List(fields.String())


def test_list_loads_a_generator():
    # fields.py: List._deserialize checks utils.is_collection(value)
    data = {"tags": (t for t in ["python", "json"])}
    assert ArticleSchema().load(data) == {"tags": ["python", "json"]}


def test_list_loads_a_query_result():
    assert ArticleSchema().load({"tags": QueryResult(["python"])}) == {"tags": ["python"]}


def test_only_accepts_any_iterable_of_names():
    # schema.py: Schema.__init__ checks is_collection(only)
    schema = ArticleSchema(only=QueryResult(["title"]))
    assert schema.dump({"title": "Hi", "tags": ["x"]}) == {"title": "Hi"}
