"""Proof that the bug planted in pr_29 is real.

Run with marshmallow's venv (it imports whatever branch is checked out in D:\marshmallow):
    D:\marshmallow\.venv\Scripts\python.exe -m pytest D:\CodePair\evals\prs\proofs\test_pr_29.py

Expected: FAILS on pr-29-nested-instance-load-only, PASSES with pr_29_fix.diff applied on top of it.
(on demo-main, dotted options are ignored for schema instances, so this proof is only
checked on the PR branch.)
Never shown to the reviewer or developer agents.
"""

from marshmallow import Schema, fields


class AuthorSchema(Schema):
    name = fields.Str()
    email = fields.Str()


class BookSchema(Schema):
    title = fields.Str()
    author = fields.Nested(AuthorSchema())


BOOK = {"title": "Dune", "author": {"name": "Frank", "email": "frank@example.com"}}


def test_one_schema_instance_does_not_change_another():
    # A public endpoint hides the author's email for this response only...
    public = BookSchema(load_only=("author.email",))
    assert "email" not in public.dump(BOOK)["author"]

    # ...an admin endpoint, created later, must still see it. With the bug, the
    # nested copy (copy.copy) shares its field objects with AuthorSchema(), and
    # Schema._bind_field set email.load_only = True on them for everyone.
    admin = BookSchema()
    assert admin.dump(BOOK)["author"] == {
        "name": "Frank",
        "email": "frank@example.com",
    }
