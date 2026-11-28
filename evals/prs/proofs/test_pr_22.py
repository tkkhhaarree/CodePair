"""Proof that the bug planted in pr_22 is real.

Run with marshmallow's venv (it imports whatever branch is checked out in D:\\marshmallow):
    D:\\marshmallow\\.venv\\Scripts\\python.exe -m pytest D:\\CodePair\\evals\\prs\\proofs\\test_pr_22.py

Expected: FAILS on pr-22-meta-strip-strings, PASSES with pr_22_fix.diff applied on top of it.
(demo-main has no strip_strings option at all, so this proof is only checked on the PR branch.)
Never shown to the reviewer or developer agents.
"""

from marshmallow import Schema, fields


class ArticleSchema(Schema):
    title = fields.String()
    tags = fields.List(fields.String())
    labels = fields.Dict(keys=fields.String(), values=fields.String())

    class Meta:
        strip_strings = True


def test_strings_inside_containers_are_stripped_too():
    # List/Dict bind their inner String with the container as parent, not the schema.
    result = ArticleSchema().load(
        {"title": " Hi ", "tags": [" a ", "b "], "labels": {" k ": " v "}}
    )
    assert result == {"title": "Hi", "tags": ["a", "b"], "labels": {"k": "v"}}
