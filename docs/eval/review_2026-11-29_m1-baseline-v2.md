# Review eval: m1-baseline-v2 (2026-11-29)

> **Note (added by hand after the run):** in this run, pr_23's diff had a test-data mistake: the new
> test had been pasted into the middle of an existing test. The reviewer correctly flagged it, which
> is the "real" comment on pr_23 below. The diff was then fixed (commit 704e283) and pr_23 was re-run
> alone: `review_2026-11-29_m1-baseline-v2-pr23-rerun.md`. Result: still **0/1** bugs caught,
> **0 comments**. The reviewer considered the PR clean. With the re-run, the official baseline is:
> recall **10/11**, precision **15/16**, 0 false alarms on 2 clean PRs.

Reviewer: claude-sonnet-5-5 (effort medium)  |  Judge: claude-opus-5-5 (effort medium)  |  Line tolerance: +-3

## Summary

| Metric | Value |
|---|---|
| PRs run (failed) | 13 (0) |
| Bug recall | 91% (10/11) |
| Precision | 94% (16/17 comments real) |
| False alarms on clean PRs | 0 across 2 clean PRs |
| Comments dropped by post-filter | 0 |
| Reviewer cost per PR (mean / p95) | $0.0092 / $0.0121 |
| Review latency per PR, whole pipeline (mean / p95) | 5.0s / 7.0s |
| ...of which the LLM call (mean / p95) | 4.4s / 6.4s |
| Judge cost (total) | $0.1615 |
| Total cost of this run | $0.2817 |

## Per PR

| PR | Clean | Bugs caught | Comments (real) | Reviewer $ | Latency (LLM) | Error |
|---|---|---|---|---|---|---|
| pr_01 | no | 1/1 | 2 (2) | 0.0096 | 5.4s (4.8s) |  |
| pr_04 | no | 1/1 | 2 (2) | 0.0107 | 5.0s (4.5s) |  |
| pr_09 | no | 1/1 | 1 (1) | 0.0075 | 3.9s (3.4s) |  |
| pr_10 | no | 1/1 | 2 (2) | 0.0095 | 4.9s (4.5s) |  |
| pr_13 | no | 1/1 | 2 (1) | 0.0110 | 7.0s (6.4s) |  |
| pr_15 | no | 1/1 | 2 (2) | 0.0121 | 5.6s (5.1s) |  |
| pr_17 | no | 1/1 | 2 (2) | 0.0103 | 6.1s (5.6s) |  |
| pr_19 | no | 1/1 | 1 (1) | 0.0080 | 4.8s (4.3s) |  |
| pr_21 | no | 1/1 | 1 (1) | 0.0079 | 4.9s (4.4s) |  |
| pr_22 | no | 1/1 | 1 (1) | 0.0094 | 4.7s (4.2s) |  |
| pr_23 | no | 0/1 | 1 (1) | 0.0085 | 4.2s (3.5s) |  |
| pr_c2 | yes | 0/0 | 0 (0) | 0.0049 | 2.1s (1.6s) |  |
| pr_c3 | yes | 0/0 | 0 (0) | 0.0107 | 6.0s (5.5s) |  |

## Comments

- **pr_01** `src/marshmallow/fields.py:786` [major] caught bug 0: The comment flags the same off-by-one: the >= comparison rejects a list of exactly max_items items, and it proposes the same fix, using >.
- **pr_01** `src/marshmallow/fields.py:785` [minor] real: The comment is valid. `list(value)` copies or consumes the whole input before checking its length, even for sized collections where `len()` would do. An oversized or unbounded iterable is fully read before being rejected, which works against the stated goal of rejecting huge payloads. The type-change remark is moot, but the main point is a reasonable minor concern.
- **pr_04** `src/marshmallow/utils.py:129` [critical] caught bug 0: The comment says sep is placed before value. Existing 3-arg callers in schema.py then bind the value to sep and leave value as None, which causes a TypeError or silently stores None. That is the same root cause and the same wrong behaviour as the known bug.
- **pr_04** `src/marshmallow/utils.py:145` [minor] real: The claim is accurate: with `sep=''`, `'' in key` is always True and `str.split('', 1)` raises `ValueError: empty separator`. So even a plain key fails with a confusing error. It is a minor input-validation gap, but a genuine one in the new parameter.
- **pr_09** `src/marshmallow/fields.py:1127` [major] caught bug 0: The comment pinpoints the falsy check on places=0. It describes the same effect: quantization is skipped and values are no longer rounded to whole numbers. It also suggests the same fix.
- **pr_10** `src/marshmallow/fields.py:1174` [critical] caught bug 0: The comment names the same root cause, "disabled" in the truthy set where "enabled" belongs. It describes the same wrong behaviour: "disabled" deserializes to True and "enabled" is rejected.
- **pr_10** `tests/test_deserialization.py:356` [minor] real: The diff adds "disabled" to the truthy set instead of "enabled", and the tests skip lowercase. This gap is why the bug goes unnoticed: deserializing "enabled" fails and "disabled" is ambiguous. The comment is a valid test-gap observation tied to a real bug.
- **pr_13** `src/marshmallow/fields.py:1576` [major] caught bug 0: The comment points out that int() truncates toward zero, while timedelta rounds to the nearest microsecond. It notes the resulting off-by-one microsecond errors, including for negative values, and proposes the same round() fix.
- **pr_13** `src/marshmallow/fields.py:1576` [minor] NOT real: Earlier in the method, `value` is converted with float(), and TypeError from that is already caught, so it is always a float when multiplied. The claimed uncaught TypeError from a Decimal or string cannot happen.
- **pr_15** `src/marshmallow/fields.py:2000` [major] caught bug 0: The comment flags the same issue: val.lower() is called on non-string values (ints from by_value), which raises AttributeError, and unhashable input raises TypeError. Its suggested fix matches the known one.
- **pr_15** `src/marshmallow/fields.py:1955` [minor] real: The comment is correct. The dict comprehension silently overwrites entries when names or values differ only by case. In that situation the earlier member can no longer be deserialized and nothing warns about it.
- **pr_17** `src/marshmallow/class_registry.py:99` [major] caught bug 0: The comment matches the known bug: duplicate class names now silently resolve to the first one imported, Nested uses the wrong schema with no error, and the fix is to keep raising RegistryError.
- **pr_17** `tests/test_registry.py:195` [minor] real: The PR makes ambiguous names silently resolve to whichever class registered first, which can bind a Nested field to the wrong schema. The rewritten test drops the Nested scenario and only checks the first-registered class, locking in that order-dependent behavior. The comment correctly flags a real test gap tied to a risky behavior change.
- **pr_19** `src/marshmallow/utils.py:33` [major] caught bug 0: The comment points to the same root cause: the check now accepts only Sequence/Set, so generators, iterators and querysets are rejected. It names the same regression for List fields and suggests the same duck-typed fix.
- **pr_21** `src/marshmallow/utils.py:79` [major] caught bug 0: The comment identifies the same root cause: errors='replace' in the shared helper makes String._deserialize accept invalid UTF-8 as U+FFFD instead of raising a validation error. It also recommends limiting the fix to the serialize path. Quoting the error message slightly wrong does not change that it is the same bug.
- **pr_22** `src/marshmallow/fields.py:902` [major] caught bug 0: The comment identifies the same root cause: reading opts from self.parent, which is the container field for inner fields. It also describes the same symptom, that strings inside List, Dict and Tuple are not stripped. Its suggested fix of using self.root matches the known fix.
- **pr_23** `tests/test_schema.py:2527` [major] real: The diff shows the new test method inserted before the existing `with pytest.raises(RegistryError)` lines, so those assertions now belong to the new test. This weakens the original test's coverage and is a genuine test bug.
