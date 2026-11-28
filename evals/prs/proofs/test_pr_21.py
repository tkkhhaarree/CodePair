"""Proof that the bug planted in pr_21 is real.

Run with marshmallow's venv (it imports whatever branch is checked out in D:\\marshmallow):
    D:\\marshmallow\\.venv\\Scripts\\python.exe -m pytest D:\\CodePair\\evals\\prs\\proofs\\test_pr_21.py

Expected: PASSES on demo-main, FAILS on pr-21-text-bad-bytes.
Never shown to the reviewer or developer agents.
"""

import pytest
from marshmallow import Schema, ValidationError, fields


class UserSchema(Schema):
    name = fields.String()


def test_load_rejects_bytes_that_are_not_utf8():
    # fields.py: String._deserialize turns UnicodeDecodeError into the invalid_utf8 error.
    with pytest.raises(ValidationError) as excinfo:
        UserSchema().load({"name": b"caf\xe9"})
    assert excinfo.value.messages == {"name": ["Not a valid utf-8 string."]}
