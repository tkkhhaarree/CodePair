"""Proof that the bug planted in pr_17 is real.

Run with marshmallow's venv (it imports whatever branch is checked out in D:\\marshmallow):
    D:\\marshmallow\\.venv\\Scripts\\python.exe -m pytest D:\\CodePair\\evals\\prs\\proofs\\test_pr_17.py

Expected: PASSES on demo-main, FAILS on pr-17-registry-first-match.
Never shown to the reviewer or developer agents.
"""

import pytest
from marshmallow import Schema, fields
from marshmallow.exceptions import RegistryError

# TODO 1: two schema classes, both named ProofAuthorSchema, that look like they come from
# different modules. Put `__module__ = "blog.schemas"` as the first line of one class body and
# `__module__ = "crm.schemas"` in the other. Give each one different fields, e.g.
# name = fields.String() in the first and email = fields.String() in the second.


class ProofAuthorSchema(Schema):
    __module__ = "blog.schemas"
    name = fields.String()


class ProofAuthorSchema(Schema):  # noqa: F811 - same name on purpose, the bug needs a duplicate
    __module__ = "crm.schemas"
    email = fields.String()


# TODO 2: a schema that refers to the author BY NAME (a string, not the class):
#     class PostSchema(Schema):
#         author = fields.Nested(...)


class PostSchema(Schema):
    author = fields.Nested("ProofAuthorSchema")


def test_nested_by_ambiguous_name_raises():
    # TODO 3: dumping a post must raise RegistryError, because "ProofAuthorSchema" could mean
    # either class. Use:
    #     with pytest.raises(RegistryError):
    #         ...dump something with PostSchema...
    with pytest.raises(RegistryError):
        PostSchema().dump({"author": {"name": "Ann"}})
