# Review eval: m1-baseline (2026-11-28)

Reviewer: claude-sonnet-5-5 (effort medium)  |  Judge: claude-opus-5-5 (effort medium)  |  Line tolerance: +-3

## Summary

| Metric | Value |
|---|---|
| PRs run (failed) | 10 (0) |
| Bug recall | 100% (8/8) |
| Precision | 81% (13/16 comments real) |
| False alarms on clean PRs | 0 across 2 clean PRs |
| Comments dropped by post-filter | 0 |
| Reviewer cost per PR (mean / p95) | $0.0099 / $0.0115 |
| Review latency per PR, whole pipeline (mean / p95) | 5.5s / 8.0s |
| ...of which the LLM call (mean / p95) | 5.0s / 7.4s |
| Judge cost (total) | $0.1598 |
| Total cost of this run | $0.2592 |

## Per PR

| PR | Clean | Bugs caught | Comments (real) | Reviewer $ | Latency (LLM) | Error |
|---|---|---|---|---|---|---|
| pr_01 | no | 1/1 | 3 (2) | 0.0114 | 8.0s (7.4s) |  |
| pr_04 | no | 1/1 | 3 (2) | 0.0115 | 5.4s (4.9s) |  |
| pr_09 | no | 1/1 | 1 (1) | 0.0079 | 4.0s (3.5s) |  |
| pr_10 | no | 1/1 | 2 (2) | 0.0093 | 4.5s (4.0s) |  |
| pr_13 | no | 1/1 | 2 (1) | 0.0115 | 6.2s (5.7s) |  |
| pr_15 | no | 1/1 | 1 (1) | 0.0101 | 4.5s (4.1s) |  |
| pr_17 | no | 1/1 | 2 (2) | 0.0101 | 5.8s (5.3s) |  |
| pr_19 | no | 1/1 | 2 (2) | 0.0113 | 7.8s (7.3s) |  |
| pr_c2 | yes | 0/0 | 0 (0) | 0.0054 | 2.4s (1.9s) |  |
| pr_c3 | yes | 0/0 | 0 (0) | 0.0111 | 6.7s (6.2s) |  |

## Comments

- **pr_01** `src/marshmallow/fields.py:786` [major] caught bug 0: The comment flags the same off-by-one, where `>=` rejects a list of exactly max_items items. It suggests the same fix, `>`.
- **pr_01** `src/marshmallow/fields.py:781` [minor] NOT real: In marshmallow, `utils.is_collection` returns True for generators: `is_iterable_but_not_string` explicitly includes generators, and generators are not Mappings. So the generator path does reach the materialization code, and the comment's claim is false.
- **pr_01** `tests/test_deserialization.py:1368` [minor] real: The tests indeed skip the exactly-max_items boundary, and that gap hides a real off-by-one: `len(value) >= self.max_items` rejects a list of exactly 3 items. The side claim that the generator test fails is probably wrong, since `is_collection` accepts generators. The main point is still valid.
- **pr_04** `src/marshmallow/utils.py:129` [critical] caught bug 0: The comment identifies the same root cause: sep is placed before value, so existing positional callers in schema.py bind the value to sep while value defaults to None. It also names the resulting TypeError and the lost value, which matches the known bug.
- **pr_04** `src/marshmallow/utils.py:130` [major] real: The new signature gives `value` a default of None, so a call that omits the value silently stores None instead of raising a TypeError. That is a genuine regression in API safety, and it is tied to the risky reordering of the parameters.
- **pr_04** `src/marshmallow/utils.py:145` [minor] NOT real: The claim is technically accurate, but an empty separator is plain caller misuse, and Python's built-in `ValueError('empty separator')` already explains it reasonably well, so this is a low-value nitpick. It also misses the real problem: putting `sep` before `value` breaks existing positional callers.
- **pr_09** `src/marshmallow/fields.py:1127` [major] caught bug 0: The comment pinpoints the same root cause: `if self.places` is falsy when places=0, so quantization is skipped. It describes the same wrong behaviour (no rounding to a whole number) and proposes the same fix.
- **pr_10** `src/marshmallow/fields.py:1174` [critical] caught bug 0: The comment identifies the same typo: "disabled" was put where "enabled" belongs in the truthy set. It describes the same effects, with 'disabled' deserializing to True and 'enabled' being rejected, and gives the same fix.
- **pr_10** `tests/test_deserialization.py:356` [minor] real: The truthy set adds "disabled" instead of "enabled", a real bug. The tests skip the lowercase forms, so they miss it. Adding the suggested assertions would expose the bug, because "disabled" would appear in both sets.
- **pr_13** `src/marshmallow/fields.py:1576` [major] NOT real: The comment itself admits that int(nan) raises ValueError, that int(inf) raises OverflowError, and that both are caught by the existing except clause. Huge finite values also raise OverflowError in timedelta. So no actual bug is identified; the comment is just a vague 'verify tests pass'.
- **pr_13** `src/marshmallow/fields.py:1576` [major] caught bug 0: The comment points to the same root cause as the known bug: int() truncates where timedelta rounds to the nearest microsecond, so fractional inputs come out wrong. It also gives the same fix, round().
- **pr_15** `src/marshmallow/fields.py:2000` [major] caught bug 0: The comment points to the same root cause: val.lower() is called on non-string input with by_value. It describes the same failures, an AttributeError for int enums and an uncaught TypeError for unhashable input, and proposes the same fix.
- **pr_17** `src/marshmallow/class_registry.py:99` [major] caught bug 0: The comment names the same root cause: the duplicate-name RegistryError was removed, so a name collision now silently resolves to whichever class was imported first. It also gives the same wrong behaviour, with Nested using the wrong schema depending on import order, and the same fix.
- **pr_17** `tests/test_registry.py:195` [minor] real: The change silently picks the first-registered schema for ambiguous names. The removed test exercised the main user-facing path, `Nested("FooSerializer")`, and the replacement only calls `get_class` directly. That leaves a genuine coverage gap around a risky behavior change.
- **pr_19** `src/marshmallow/utils.py:33` [major] caught bug 0: The comment pinpoints the same root cause: narrowing the check to Sequence/Set rejects generators, querysets and other plain iterables. It names the same broken callers (fields.List, Schema) and suggests the same fix of restoring duck typing.
- **pr_19** `src/marshmallow/utils.py:33` [minor] real: The comment correctly notes a real behavioral regression: generators, iterators, dict views and querysets were treated as collections before, but they are neither Sequence nor Set, so they no longer pass the check. The docstring change that drops "queryset" confirms this, and it can break `many=True` serialization of such inputs. The bytearray remark is muddled, but the main point stands.
