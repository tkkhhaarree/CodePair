# Review eval: m2-diff-only-22 (2026-12-03)

Reviewer: claude-sonnet-5-5 (effort medium)  |  Judge: claude-opus-5-5 (effort medium)  |  Line tolerance: +-3  |  Related code: none (diff only)

## Summary

| Metric | Value |
|---|---|
| PRs run (failed) | 22 (0) |
| Bug recall | 82% (14/17) |
| ...bugs needing other files | 9/12 |
| ...bugs visible in the diff | 5/5 |
| Precision | 73% (19/26 comments real) |
| False alarms on clean PRs | 1 across 5 clean PRs |
| Comments dropped by post-filter | 0 |
| Reviewer cost per PR (mean / p95) | $0.0101 / $0.0131 |
| Review latency per PR, whole pipeline (mean / p95) | 5.7s / 8.1s |
| ...of which the LLM call (mean / p95) | 5.0s / 7.5s |
| Related code per PR (mean lines / mean s) | 0 / 0.0s |
| Needed chunk reached the prompt | 0/0 labelled PRs |
| Judge cost (total) | $0.3342 |
| Total cost of this run | $0.5560 |

## Per PR

| PR | Clean | Bugs caught | Comments (real) | Related lines (needed?) | Reviewer $ | Latency (LLM) | Error |
|---|---|---|---|---|---|---|---|
| pr_01 | no | 1/1 | 2 (1) | 0 (-) | 0.0098 | 5.8s (5.0s) |  |
| pr_04 | no | 1/1 | 2 (1) | 0 (-) | 0.0110 | 5.7s (5.1s) |  |
| pr_09 | no | 1/1 | 1 (1) | 0 (-) | 0.0078 | 4.5s (3.2s) |  |
| pr_10 | no | 1/1 | 1 (1) | 0 (-) | 0.0083 | 4.9s (4.1s) |  |
| pr_13 | no | 1/1 | 2 (2) | 0 (-) | 0.0110 | 7.5s (6.2s) |  |
| pr_15 | no | 1/1 | 2 (2) | 0 (-) | 0.0125 | 8.1s (7.5s) |  |
| pr_17 | no | 1/1 | 2 (2) | 0 (-) | 0.0109 | 6.0s (5.4s) |  |
| pr_19 | no | 1/1 | 1 (1) | 0 (-) | 0.0084 | 5.2s (4.6s) |  |
| pr_21 | no | 1/1 | 1 (1) | 0 (-) | 0.0082 | 5.3s (4.8s) |  |
| pr_22 | no | 1/1 | 2 (1) | 0 (-) | 0.0124 | 7.4s (6.8s) |  |
| pr_23 | no | 0/1 | 0 (0) | 0 (-) | 0.0060 | 2.8s (1.8s) |  |
| pr_24 | no | 1/1 | 2 (1) | 0 (-) | 0.0129 | 7.0s (6.4s) |  |
| pr_25 | no | 0/1 | 2 (2) | 0 (-) | 0.0131 | 7.0s (6.5s) |  |
| pr_26 | no | 0/1 | 1 (0) | 0 (-) | 0.0098 | 4.8s (4.2s) |  |
| pr_27 | no | 1/1 | 1 (1) | 0 (-) | 0.0181 | 11.0s (10.4s) |  |
| pr_28 | no | 1/1 | 1 (1) | 0 (-) | 0.0104 | 4.9s (4.4s) |  |
| pr_29 | no | 1/1 | 2 (1) | 0 (-) | 0.0118 | 6.2s (5.6s) |  |
| pr_c1 | yes | 0/0 | 1 (0) | 0 (-) | 0.0073 | 4.7s (4.2s) |  |
| pr_c2 | yes | 0/0 | 0 (0) | 0 (-) | 0.0055 | 2.7s (2.1s) |  |
| pr_c3 | yes | 0/0 | 0 (0) | 0 (-) | 0.0110 | 5.9s (5.4s) |  |
| pr_c4 | yes | 0/0 | 0 (0) | 0 (-) | 0.0092 | 5.1s (4.6s) |  |
| pr_c6 | yes | 0/0 | 0 (0) | 0 (-) | 0.0065 | 2.6s (2.1s) |  |

## Comments

- **pr_01** `src/marshmallow/fields.py:786` [major] caught bug 0: The comment points to the same off-by-one at line 786: `>=` rejects a list whose length equals max_items. It also proposes the same fix, `>`.
- **pr_01** `src/marshmallow/fields.py:785` [minor] NOT real: The comment's central premise is wrong: marshmallow's `is_collection` accepts generators and iterators (it checks for `__iter__` or a generator), as the PR's own generator test shows. Using `len(value)` directly would break those inputs, and the extra copy of an already-parsed payload is negligible.
- **pr_04** `src/marshmallow/utils.py:129` [critical] caught bug 0: The comment says sep was inserted before value, so existing positional callers in schema.py pass the value as sep, leaving value=None. It notes this causes a TypeError for non-string values or silently stores None, which matches the known bug's root cause and behaviour.
- **pr_04** `src/marshmallow/utils.py:145` [minor] NOT real: Passing an empty separator is a caller error. Python's `str.split` already raises a clear `ValueError` ("empty separator"), so this is reasonable behavior rather than a real bug. The comment misses the actual risk: inserting `sep` before `value` breaks existing positional callers.
- **pr_09** `src/marshmallow/fields.py:1127` [major] caught bug 0: The comment names the same root cause as the known bug: places=0 is falsy, so quantization is skipped and values are no longer rounded to whole numbers. It also suggests the same fix.
- **pr_10** `src/marshmallow/fields.py:1174` [critical] caught bug 0: The comment points to the same root cause: "disabled" was put in the truthy set where "enabled" belongs. It also describes the same wrong behaviour, with "disabled" deserializing to True and "enabled" being rejected, and it suggests the same fix.
- **pr_13** `src/marshmallow/fields.py:1576` [major] caught bug 0: The comment flags the same root cause: int() truncating toward zero instead of rounding to the nearest microsecond. It describes the same wrong behaviour, off-by-one microseconds for fractional and negative values, and gives the same fix, round().
- **pr_13** `src/marshmallow/fields.py:1576` [minor] real: The comment flags that tests cover only large integers, not fractional or negative inputs. That gap is real and matters: `int(value * microseconds_per_unit)` truncates toward zero instead of rounding, so values like 2.3 seconds can come out a microsecond short. The comment doesn't name this bug, but the tests it asks for would catch it.
- **pr_15** `src/marshmallow/fields.py:2000` [major] caught bug 0: The comment flags the same root cause: an unconditional val.lower() on non-string Raw input raises AttributeError for int values, and unhashable input raises an uncaught TypeError. It also proposes the same fix.
- **pr_15** `src/marshmallow/fields.py:1955` [minor] real: The comment raises a genuine problem: lowercased keys collide silently, so enum values 'A' and 'a' (or names differing only by case) map to the same key and the last member wins. Its suggested fix (only lowercase strings) also touches the real bug at line 2000, where `val.lower()` is called on non-string by-value inputs such as ints.
- **pr_17** `src/marshmallow/class_registry.py:99` [major] caught bug 0: The comment names the same root cause, which is silently returning classes[0] instead of raising RegistryError for duplicate names. It also describes the same wrong behaviour: Nested resolution depends on import order and data is serialized with the wrong schema. Its suggested fix matches the known bug's fix.
- **pr_17** `tests/test_registry.py:195` [minor] real: The PR swaps the end-to-end Nested test for a direct get_class check. That removes coverage of how Nested resolves duplicate names, which is the real-world path the PR description mentions. The new assertion also locks in first-registered order. This is a genuine test gap, and the core design concern (silently picking the first class) is worth raising.
- **pr_19** `src/marshmallow/utils.py:33` [major] caught bug 0: The comment identifies the same root cause: the narrowed Sequence/Set check rejects generators and querysets that were previously accepted. It describes downstream breakage in List/Nested and suggests the duck-typed fix.
- **pr_21** `src/marshmallow/utils.py:79` [major] caught bug 0: The comment explains that errors='replace' stops the UnicodeDecodeError from being raised, so String._deserialize's invalid_utf8 error can no longer trigger and corrupted data gets accepted. It also suggests fixing this only in the serialize path. This matches the known bug.
- **pr_22** `src/marshmallow/fields.py:902` [major] caught bug 0: The comment says that self.parent for fields inside containers is the container rather than the schema. As a result opts is None and strip is silently False for List(String()), Dict, and Tuple, which matches the known bug's root cause and behaviour.
- **pr_22** `src/marshmallow/fields.py:916` [minor] NOT real: Whitespace-only input already passed `required` before this change, so stripping it to `""` creates no new hole. Validators run after `_deserialize`, which makes the Email/URL behaviour correct, and the claim that subclass behaviour is inconsistent is vague and speculative.
- **pr_24** `src/marshmallow/fields.py:901` [major] caught bug 0: The comment flags the in-place append to a validators list that may be shared with a declared field, causing duplicated Length validators and repeated errors that leak across schemas. It recommends building a new list, which is the known bug's fix. Its primary rebind explanation is somewhat off, but it does name the shared-list mutation root cause.
- **pr_24** `src/marshmallow/fields.py:899` [minor] NOT real: The main claim is wrong. In marshmallow, `Field.root` walks `parent` links only through fields and stops at the schema the field is bound to. A String inside a Nested schema therefore resolves to the nested schema's own opts, not the outer one's. The secondary remark about subclasses like UUID is only framed as missing documentation, and the suggested fix targets the false claim.
- **pr_25** `src/marshmallow/fields.py:190` [major] real: In `Schema._deserialize`, marshmallow uses `field.attribute` as the key passed to `set_value`, which does a `'.' in key` check. With a callable this raises a TypeError, so loading breaks for non-dump_only fields that have a callable attribute. This is a real gap the PR does not handle.
- **pr_25** `src/marshmallow/fields.py:266` [minor] real: The callable branch bypasses both the accessor and the `default`, so a missing nested attribute raises instead of yielding `missing`. A custom schema `get_attribute` is also silently ignored. Both are genuine behavioral inconsistencies with the string-attribute path.
- **pr_26** `src/marshmallow/schema.py:627` [major] NOT real: `is_iterable_but_not_string` already exists in marshmallow.utils, and `Mapping` is already imported in schema.py, so the import-failure concern is speculative and wrong. The bytes/bytearray claim is also false, since those have `strip` and are still rejected. The remaining set point is hedged and minor.
- **pr_27** `src/marshmallow/schema.py:513` [major] caught bug 0: The comment identifies the same root cause: _data_key isn't used in _invoke_field_validators and _run_validator. As a result, @validates and schema validator errors are keyed under the untransformed name while other errors use the transformed key. It omits the collision check, but the core bug matches.
- **pr_28** `src/marshmallow/fields.py:663` [major] caught bug 0: The comment pinpoints the same root cause: the field-level partial only applies when the parent's partial is None, so a parent collection partial overrides it. It describes the same wrong behaviour (nested required fields enforced despite Nested partial=True, contradicting the docstring) and gives the same merge fix.
- **pr_29** `src/marshmallow/fields.py:587` [minor] caught bug 0: The comment describes the same wrong behaviour: one parent's dotted load_only/dump_only leaks into other schemas that share the same nested instance, so fields are silently dropped. It misses the precise mechanism (a shallow copy sharing declared_fields), but it does attribute the leak to state shared with the user's instance and suggests deepcopy.
- **pr_29** `tests/test_schema.py:1483` [minor] NOT real: The comment mostly confirms the test is correct. The remaining point is a speculative coverage gap: the dump_only merge mirrors the tested load_only merge, and Nested copies schema instances, so sharing one instance across parents is not a demonstrated risk.
- **pr_c1** `src/marshmallow/validate.py:601` [nit] NOT real: Marshmallow's `OneOf.__call__` already wraps the membership check in `try/except TypeError` and raises a `ValidationError` with the same message. The new docstring is therefore accurate, and the comment's speculative concern is false.
