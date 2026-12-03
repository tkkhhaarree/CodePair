# Review test set: catalogue

Target: marshmallow 4.4.0 (`demo-main` in the demo repo). Each PR is a branch off `demo-main`.

Per PR, CodePair stores:
- `pr_NN.diff`: `git diff demo-main...<branch> --output=...` (never hand-written)
- `pr_NN.json`: PR title/description (shown to reviewer) + `bugs` answer key (never shown)
- `proofs/test_pr_NN.py`: FAILS on the PR branch, PASSES with the fix applied (proves the label)
- `proofs/pr_NN_fix.diff`: the fix, applied on top of the PR branch (reference fix for later milestones)

A PR's own tests and the full marshmallow suite should still pass where possible (a real author would
notice failures in their own tests); only the proof test exposes the bug.

Rules: branch names, commit messages, PR text and code comments must not hint at the bug.

**Where:** `Diff` = visible from the diff alone, `Cross` = needs another file.

| # | Branch | PR (what it claims) | Planted bug | Category | Where | Status |
|---|---|---|---|---|---|---|
| 01 | pr-01-list-max-items | Add `max_items` to `fields.List` | `>=` rejects exactly max_items | off-by-one | Diff | **done** |
| 02 | pr-02-range-cleanup | Tidy `validate.Range` inclusive checks | max-inclusive flipped | logic | Diff | todo |
| 03 | pr-03-get-value-index | `utils.get_value`: list indexes in dotted keys | IndexError instead of default | error-handling | Diff | todo |
| 04 | pr-04-set-value-sep | `utils.set_value`: add `sep` | `sep` before `value`; `schema.py:689` not updated | signature-break | Cross | **done** |
| 05 | pr-05-nested-cache | `Nested`: cache resolved schema | class-level cache shared across `only=` | shared-state | Diff | todo |
| 06 | pr-06-merge-errors | `merge_errors`: simplify list merge | mutates caller's list | aliasing | Cross | todo |
| 07 | pr-07-store-error-args | `ErrorStore.store_error`: `index` 2nd | positional callers in `schema.py` swapped | signature-break | Cross | todo |
| 08 | pr-08-call-and-store | `_call_and_store`: more robust | `except Exception` hides user bugs | error-handling | Diff | todo |
| 09 | pr-09-decimal-places-int | `Decimal`: store `places` as int (introspection) | `if self.places:` skips rounding for places=0 | truthiness | Diff | **done** |
| 10 | pr-10-boolean-enabled-disabled | `Boolean`: accept enabled/disabled | lowercase "disabled" in truthy set | logic | Diff | **done** |
| 11 | pr-11-email-plus | `validate.Email`: plus-addressing | `$` vs `\Z` allows trailing newline | security | Diff | todo |
| 12 | pr-12-url-schemes | `validate.URL`: custom schemes | `javascript:` passes by default | security | Diff | todo |
| 13 | pr-13-timedelta-int-micros | `TimeDelta`: deserialize via integer microseconds | `int()` truncates instead of rounding | rounding | Diff | **done** |
| 14 | pr-14-mapping-key-order | `Mapping`: validate keys first | key errors overwrite value errors | error-handling | Diff | todo |
| 15 | pr-15-enum-case-insensitive | `Enum`: `case_insensitive` | `.lower()` on non-str input crashes (500 not 400) | type-check | Diff | **done** |
| 16 | pr-16-deserialize-partial | `Field.deserialize`: add `partial` | positional insert; `schema.py` caller shifts | signature-break | Cross | todo |
| 17 | pr-17-registry-first-match | `get_class`: first match on duplicates | `Nested("Name")` (`fields.py:593`) silently picks wrong schema | risky-change | Cross (removed test lines hint at it) | **done** |
| 18 | pr-18-hooks-dict | `set_hook`: dict storage | method with two hooks loses one | data-loss | Cross | todo |
| 19 | pr-19-is-collection-fast | `is_collection`: abc isinstance (speed) | generators/querysets rejected by `List` (`fields.py:771`) and `only=` (`schema.py:420`) | behaviour-change | Cross (removed docstring says "queryset") | **done** |
| 20 | pr-20-naive-dt-timezone | `NaiveDateTime`: `timezone` option | strips tzinfo without converting | logic | Diff | todo |

Hard cross-file PRs (added 2026-11-28 after the first baseline hit 100% recall). Rules: the existing
suite passes, no hint about the broken caller anywhere in the diff (incl. removed lines), short or empty
description, and the broken contract sits in code the reviewer model does not remember well (see the
memory probe in docs/LEARNING_NOTES.md). Found by mutation testing: only changes the suite does NOT
catch were kept.

| # | Branch | PR (what it claims) | Planted bug | Category | Where | Status |
|---|---|---|---|---|---|---|
| 21 | pr-21-text-bad-bytes | `ensure_text_type`: don't crash on bad bytes | `String._deserialize` (`fields.py:904`) relied on `UnicodeDecodeError`; bad bytes now load as U+FFFD | error-handling | Cross (hard) | **done** |
| 22 | pr-22-meta-strip-strings | New `Meta.strip_strings` | reads `self.parent.opts`; containers bind inner fields with the field as parent, so strings in List/Tuple/Dict aren't stripped | logic | Cross (hard) | **done** |
| 23 | pr-23-from-dict-register | `from_dict(register=True)` | `class_registry.register` skips same-name same-module classes; regenerated schemas go stale in `Nested` | logic | Cross (hard) | **done** |

| 24 | pr-24-meta-max-length | `Meta.max_length` default for String fields | appends to `self.validators` in place; field copies are shallow (`Field.__deepcopy__`), so validators pile up with every `Schema()` | shared-state | Cross (hard) | **done** |
| 25 | pr-25-callable-attribute | `Field(attribute=callable)` | load side uses `attribute or name` as a key (`Schema._deserialize` -> `set_value`): load() crashes with TypeError | logic | Cross (hard) | **done** |
| 26 | pr-26-load-many-iterables | `load(many=True)` accepts any iterable | `_do_load` reuses the consumed generator as `original_data`; `_invoke_schema_validators` zip(strict=True) crashes | logic | Cross (hard) | **done** |
| 27 | pr-27-meta-key-transform | `Meta.key_transform` (e.g. camelCase) | `_invoke_field_validators` / `_run_validator` still key errors by the untransformed name | logic | Cross (hard) | **done** |
| 28 | pr-28-nested-partial | `Nested(partial=...)` | `Schema._deserialize` passes `partial=[]` to fields when load() gets a collection, so the field's partial is ignored | logic | Cross (hard) | **done** |
| 29 | pr-29-nested-instance-load-only | dotted load_only/dump_only for `Nested(instance)` | `copy.copy` shares field objects; `Schema._bind_field` sets load_only on them for every user of the instance | shared-state | Cross (hard) | **done** |

Second batch (24-29, added 2026-12-03 before M4, so the set can separate diff-only / RAG / agent).
Same rules as 21-23, plus: chosen by mutation testing and by these rules only, **never by running a
reviewer** (filtering out what the diff-only reviewer catches would rig the comparison). All are
new features, because the existing suite catches almost every one-line mutation of internals (19
tried, 16 caught). Every proof is checked as FAIL on the branch and PASS with the fix patch.

pr_22 and pr_23 add new features, so their proofs are checked as FAIL on the PR branch and PASS with
the fix patch (demo-main has no such option to test).

Clean PRs (`clean: true`, no bugs, measure false alarms):

| # | Branch | PR | Status |
|---|---|---|---|
| C1 | pr-c1-oneof-hints | Type hints + docstring example for `validate.OneOf` | **done** |
| C2 | pr-c2-range-format-helper | Refactor `Range.__init__` operator wording into helpers (no behaviour change) | **done** |
| C3 | pr-c3-string-strip | `fields.String(strip=True)`, correct + tested | **done** |
| C4 | pr-c4-ensure-text-bytes-like | `ensure_text_type`: docstring, accept bytearray/memoryview (same function pr_21 breaks) | **done** |
| C6 | pr-c6-set-value-sep-kwarg | `set_value`: keyword-only `sep` with default (correct version of pr_04's idea) | **done** |
| C5 | pr-c5-ip-interface-exports | Export `IPv4Interface`/`IPv6Interface`, docs fix | todo |
