"""Proof that the bug planted in pr_23 is real.

Run with marshmallow's venv (it imports whatever branch is checked out in D:\\marshmallow):
    D:\\marshmallow\\.venv\\Scripts\\python.exe -m pytest D:\\CodePair\\evals\\prs\\proofs\\test_pr_23.py

Expected: FAILS on pr-23-from-dict-register, PASSES with pr_23_fix.diff applied on top of it.
(demo-main has no register option, so this proof is only checked on the PR branch.)
Never shown to the reviewer or developer agents.
"""

from marshmallow import Schema, fields


def test_regenerated_schema_is_not_silently_stale():
    Schema.from_dict({"name": fields.Str()}, name="ProofPetSchema", register=True)

    # The app regenerates the schema with a new field. Acceptable outcomes:
    # the new version is used, or the duplicate name is refused with an error.
    try:
        Schema.from_dict(
            {"name": fields.Str(), "age": fields.Int()},
            name="ProofPetSchema",
            register=True,
        )
    except ValueError:
        return  # refused loudly: fine

    class OwnerSchema(Schema):
        pet = fields.Nested("ProofPetSchema")

    # With the bug, Nested still resolves the first version and rejects "age".
    assert OwnerSchema().load({"pet": {"name": "Rex", "age": 3}}) == {
        "pet": {"name": "Rex", "age": 3}
    }
