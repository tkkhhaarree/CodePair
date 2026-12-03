"""Proof that the bug planted in pr_28 is real.

Run with marshmallow's venv (it imports whatever branch is checked out in D:\marshmallow):
    D:\marshmallow\.venv\Scripts\python.exe -m pytest D:\CodePair\evals\prs\proofs\test_pr_28.py

Expected: FAILS on pr-28-nested-partial, PASSES with pr_28_fix.diff applied on top of it.
(demo-main has no Nested partial option, so this proof is only checked on the PR branch.)
Never shown to the reviewer or developer agents.
"""

from marshmallow import Schema, fields


class AddressSchema(Schema):
    street = fields.Str(required=True)
    city = fields.Str(required=True)


class UserSchema(Schema):
    name = fields.Str(required=True)
    email = fields.Str(required=True)
    address = fields.Nested(AddressSchema, partial=True)


def test_field_partial_still_applies_when_load_gets_field_names():
    # A PATCH endpoint: only `email` may be omitted at the top level.
    # When load() gets a collection, Schema._deserialize always passes a sub-list
    # to every field (here an empty list), so Nested sees partial=[] (not None)
    # and the field's own partial=True is ignored: street is reported missing.
    result = UserSchema().load(
        {"name": "Ada", "address": {"city": "London"}}, partial=("email",)
    )
    assert result == {"name": "Ada", "address": {"city": "London"}}
