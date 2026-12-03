"""Proof that the bug planted in pr_24 is real.

Run with marshmallow's venv (it imports whatever branch is checked out in D:\marshmallow):
    D:\marshmallow\.venv\Scripts\python.exe -m pytest D:\CodePair\evals\prs\proofs\test_pr_24.py

Expected: FAILS on pr-24-meta-max-length, PASSES with pr_24_fix.diff applied on top of it.
(demo-main has no max_length option, so this proof is only checked on the PR branch.)
Never shown to the reviewer or developer agents.
"""

import pytest

from marshmallow import Schema, ValidationError, fields


def test_validator_is_not_added_again_for_every_schema_instance():
    class ProofNoteSchema(Schema):
        class Meta:
            max_length = 5

        title = fields.Str()

    # A web app typically creates a schema per request.
    for _ in range(3):
        ProofNoteSchema()

    with pytest.raises(ValidationError) as excinfo:
        ProofNoteSchema().load({"title": "too long"})
    # With the bug, every instantiation appended another Length validator to a list
    # shared by all copies of the field, so the message repeats 4 times.
    assert excinfo.value.messages == {"title": ["Longer than maximum length 5."]}
