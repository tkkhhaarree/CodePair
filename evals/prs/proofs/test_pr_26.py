"""Proof that the bug planted in pr_26 is real.

Run with marshmallow's venv (it imports whatever branch is checked out in D:\marshmallow):
    D:\marshmallow\.venv\Scripts\python.exe -m pytest D:\CodePair\evals\prs\proofs\test_pr_26.py

Expected: FAILS on pr-26-load-many-iterables, PASSES with pr_26_fix.diff applied on top of it.
(demo-main rejects generators, so this proof is only checked on the PR branch.)
Never shown to the reviewer or developer agents.
"""

from marshmallow import Schema, ValidationError, fields, validates_schema


class EventSchema(Schema):
    start = fields.Int()
    end = fields.Int()

    @validates_schema
    def check_order(self, data, **kwargs):
        if data["start"] > data["end"]:
            raise ValidationError("start must not be after end")


def test_generator_input_with_schema_validator():
    rows = (row for row in [{"start": 1, "end": 2}, {"start": 3, "end": 4}])
    # With the bug, _do_load passes the (already consumed) generator on as
    # original_data, and _invoke_schema_validators zips it with strict=True:
    # ValueError (a crash, not a validation error).
    assert EventSchema(many=True).load(rows) == [
        {"start": 1, "end": 2},
        {"start": 3, "end": 4},
    ]
