# Review eval: m3-rag (2026-12-03)

Reviewer: claude-sonnet-5-5 (effort medium)  |  Judge: claude-opus-5-5 (effort medium)  |  Line tolerance: +-3  |  Related code: from index 'marshmallow'

## Summary

| Metric | Value |
|---|---|
| PRs run (failed) | 13 (0) |
| Bug recall | 100% (11/11) |
| ...bugs needing other files | 6/6 |
| ...bugs visible in the diff | 5/5 |
| Precision | 88% (15/17 comments real) |
| False alarms on clean PRs | 0 across 2 clean PRs |
| Comments dropped by post-filter | 0 |
| Reviewer cost per PR (mean / p95) | $0.0214 / $0.0253 |
| Review latency per PR, whole pipeline (mean / p95) | 8.5s / 27.8s |
| ...of which the LLM call (mean / p95) | 5.2s / 7.4s |
| Related code per PR (mean lines / mean s) | 285 / 2.6s |
| Needed chunk reached the prompt | 6/6 labelled PRs |
| Judge cost (total) | $0.1730 |
| Total cost of this run | $0.4510 |

## Per PR

| PR | Clean | Bugs caught | Comments (real) | Related lines (needed?) | Reviewer $ | Latency (LLM) | Error |
|---|---|---|---|---|---|---|---|
| pr_01 | no | 1/1 | 2 (2) | 300 (-) | 0.0228 | 27.8s (5.2s) |  |
| pr_04 | no | 1/1 | 2 (1) | 188 (yes) | 0.0184 | 6.7s (5.1s) |  |
| pr_09 | no | 1/1 | 1 (1) | 299 (-) | 0.0187 | 5.7s (3.2s) |  |
| pr_10 | no | 1/1 | 1 (1) | 300 (-) | 0.0192 | 6.5s (4.7s) |  |
| pr_13 | no | 1/1 | 2 (1) | 280 (-) | 0.0242 | 7.2s (5.8s) |  |
| pr_15 | no | 1/1 | 2 (2) | 300 (-) | 0.0253 | 7.9s (5.7s) |  |
| pr_17 | no | 1/1 | 2 (2) | 299 (yes) | 0.0218 | 7.0s (5.5s) |  |
| pr_19 | no | 1/1 | 2 (2) | 297 (yes) | 0.0239 | 8.6s (7.3s) |  |
| pr_21 | no | 1/1 | 1 (1) | 273 (yes) | 0.0189 | 5.1s (4.0s) |  |
| pr_22 | no | 1/1 | 1 (1) | 300 (yes) | 0.0241 | 9.2s (7.4s) |  |
| pr_23 | no | 1/1 | 1 (1) | 299 (yes) | 0.0219 | 6.6s (5.0s) |  |
| pr_c2 | yes | 0/0 | 0 (0) | 270 (-) | 0.0168 | 3.9s (2.3s) |  |
| pr_c3 | yes | 0/0 | 0 (0) | 300 (-) | 0.0220 | 8.6s (6.7s) |  |

## Comments

- **pr_01** `src/marshmallow/fields.py:786` [major] caught bug 0: The comment flags the off-by-one `>=` check that rejects lists of exactly max_items. It proposes the same fix, `len(value) > self.max_items`.
- **pr_01** `src/marshmallow/fields.py:785` [minor] real: The code calls `list(value)` on the whole iterable before checking its length. A huge or unbounded generator is fully consumed and copied before rejection, which works against the stated goal of limiting huge payloads. Using `islice` to read at most `max_items + 1` items is a real, minor improvement.
- **pr_04** `src/marshmallow/utils.py:129` [critical] caught bug 0: The comment points to the same root cause: sep was inserted before value, so the un-updated schema.py caller passes the value as sep and value becomes None. It also describes the same wrong behaviour, a TypeError for non-strings and wrong splitting or None storage for strings, and suggests the same fix.
- **pr_04** `src/marshmallow/utils.py:145` [minor] NOT real: The claim is technically accurate, but `str.split('')` already raises a clear ValueError, and an empty separator is a nonsensical input. This is a contrived nitpick rather than a meaningful defect. The PR's real problem, reordering parameters so existing `set_value(d, key, value)` callers break, is not what this comment raises.
- **pr_09** `src/marshmallow/fields.py:1127` [major] caught bug 0: The comment flags the same falsy check on places=0 that skips quantization, which causes the same rounding regression, and it proposes the same fix.
- **pr_10** `src/marshmallow/fields.py:1174` [critical] caught bug 0: The comment flags the same root cause: "disabled" sits in the truthy set where "enabled" belongs. It also names the same effects, that deserialize('disabled') returns True and lowercase 'enabled' is rejected.
- **pr_13** `src/marshmallow/fields.py:1576` [major] caught bug 0: The comment says int() truncates where timedelta rounds to the nearest microsecond. It cites the same docstring example (123457 vs 123456), notes that negative values are affected, and suggests round().
- **pr_13** `src/marshmallow/fields.py:1576` [minor] NOT real: The comment admits that every error path is caught and only raises a vague worry about unbounded huge values. Large Python ints multiply cheaply, and the result is still caught as an OverflowError, so it identifies no real defect. It misses the actual truncation issue with `int()`.
- **pr_15** `src/marshmallow/fields.py:2000` [major] caught bug 0: The comment points to the unconditional val.lower(), which raises AttributeError for non-string or int-valued input with by_value. It also catches the TypeError from unhashable input. The suggested fix is the same as the known bug's fix.
- **pr_15** `src/marshmallow/fields.py:1950` [minor] real: Names or string values that collide after lowercasing do silently overwrite each other in the lookup dict, leaving a member unreachable. Unhashable values would also fail at construction. These are genuine edge cases in the new code, even though the `is False` consistency remark is off.
- **pr_17** `src/marshmallow/class_registry.py:99` [major] caught bug 0: The comment describes the same root cause: removing the duplicate-name RegistryError means Nested('Name') silently picks the first-imported schema, and the outcome depends on import order. It also suggests the same fix of keeping the RegistryError.
- **pr_17** `tests/test_registry.py:195` [minor] real: The PR silently changes how ambiguous names resolve, and that matters mostly for Nested fields. The rewritten test drops the Nested end-to-end check and only calls get_class directly, so the user-facing path is now untested. This is a legitimate test gap.
- **pr_19** `src/marshmallow/utils.py:33` [major] caught bug 0: The comment flags the same issue: is_collection now accepts only Sequence/Set, so generators, querysets and other iterables are rejected. It names the List._deserialize and Schema.__init__ failures and suggests restoring the duck-typed check.
- **pr_19** `src/marshmallow/utils.py:33` [minor] real: The claim is accurate. The old `hasattr`-based check excluded anything with a `strip` attribute, which covers `bytearray`. `bytearray` is registered as a `MutableSequence`, so the new check now treats it as a collection. That is a genuine behavior regression worth flagging, even if minor.
- **pr_21** `src/marshmallow/utils.py:79` [major] caught bug 0: The comment identifies the same root cause. errors='replace' suppresses the UnicodeDecodeError that String._deserialize relies on, so invalid UTF-8 is silently accepted and corrupted and the invalid_utf8 error becomes unreachable. It also suggests the same fix.
- **pr_22** `src/marshmallow/fields.py:901` [major] caught bug 0: The comment names the same root cause as the known bug: it reads from self.parent, which is the container field for nested Strings, so there are no opts and stripping is off. It describes the same wrong behaviour inside List, Tuple and Dict, and suggests the same fix using self.root.
- **pr_23** `src/marshmallow/schema.py:485` [minor] caught bug 0: The comment identifies the same root cause: every from_dict class shares the module 'marshmallow.schema', so class_registry.register silently skips a later class with the same name. It also describes the same wrong behaviour, Nested resolving to the stale first schema. It frames the scenario as calls from different modules and suggests a different fix, but the problem is the same.
