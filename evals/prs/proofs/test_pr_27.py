"""Proof that the bug planted in pr_27 is real.

Run with marshmallow's venv (it imports whatever branch is checked out in D:\marshmallow):
    D:\marshmallow\.venv\Scripts\python.exe -m pytest D:\CodePair\evals\prs\proofs\test_pr_27.py

Expected: FAILS on pr-27-meta-key-transform, PASSES with pr_27_fix.diff applied on top of it.
(demo-main has no key_transform option, so this proof is only checked on the PR branch.)
Never shown to the reviewer or developer agents.
"""

import pytest

from marshmallow import Schema, ValidationError, fields, validates


def _camel(name):
    first, *rest = name.split("_")
    return first + "".join(part.title() for part in rest)


class SignupSchema(Schema):
    class Meta:
        key_transform = staticmethod(_camel)

    first_name = fields.Str()

    @validates("first_name")
    def no_digits(self, value, data_key, **kwargs):
        if any(ch.isdigit() for ch in value):
            raise ValidationError("No digits allowed.")


def test_validates_errors_use_the_transformed_key():
    with pytest.raises(ValidationError) as excinfo:
        SignupSchema().load({"firstName": "Ada2"})
    # The client sent "firstName"; field errors are reported under "firstName" too.
    # With the bug, _invoke_field_validators still computes the key from data_key /
    # the field name, so this error lands under "first_name".
    assert excinfo.value.messages == {"firstName": ["No digits allowed."]}
