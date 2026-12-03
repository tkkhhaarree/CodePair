"""Proof that the bug planted in pr_25 is real.

Run with marshmallow's venv (it imports whatever branch is checked out in D:\marshmallow):
    D:\marshmallow\.venv\Scripts\python.exe -m pytest D:\CodePair\evals\prs\proofs\test_pr_25.py

Expected: FAILS on pr-25-callable-attribute, PASSES with pr_25_fix.diff applied on top of it.
(demo-main has no callable attribute, so this proof is only checked on the PR branch.)
Never shown to the reviewer or developer agents.
"""

from marshmallow import Schema, fields


class Owner:
    def __init__(self, first, last):
        self.first = first
        self.last = last


class OwnerSchema(Schema):
    first = fields.Str()
    full_name = fields.Str(attribute=lambda o: f"{o.first} {o.last}")


def test_schema_with_callable_attribute_can_still_load():
    # The same schema is normally used for dump AND load (e.g. an API resource).
    # With the bug, Schema._deserialize uses `field.attribute or name` as the output
    # key, so set_value() gets a function as key and load() crashes with TypeError.
    # Acceptable: the computed field is skipped on load, or stored under its name.
    result = OwnerSchema().load({"first": "Ada", "full_name": "Ada Lovelace"})
    assert result["first"] == "Ada"
