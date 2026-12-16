# Review eval: m4-agent-8 (2026-12-16)

Reviewer: claude-sonnet-5-5 (effort medium)  |  Judge: claude-sonnet-5-5 (effort medium)  |  Line tolerance: +-3  |  Related code: agent with tools on index 'marshmallow' (PR only up front)

## Summary

| Metric | Value |
|---|---|
| PRs run (failed) | 8 (0) |
| Bug recall | 67% (4/6) |
| ...bugs needing other files | 4/6 |
| ...bugs visible in the diff | 0/0 |
| Precision | 100% (5/5 comments real) |
| False alarms on clean PRs | 0 across 2 clean PRs |
| Comments dropped by post-filter | 0 |
| Reviewer cost per PR (mean / p95) | $0.0208 / $0.0294 |
| Review latency per PR, whole pipeline (mean / p95) | 16.2s / 62.1s |
| ...of which the LLM call (mean / p95) | 7.9s / 12.4s |
| Related code per PR (mean lines / mean s) | 0 / 0.0s |
| Needed chunk seen by the agent | 2/6 labelled PRs |
| Agent steps per PR (mean) / wrap-ups | 2.1 / 0 |
| Judge cost (total) | $0.0217 |
| Total cost of this run | $0.1878 |

## Per PR

| PR | Clean | Bugs caught | Comments (real) | Related lines (needed?) | Reviewer $ | Latency (LLM) | Error |
|---|---|---|---|---|---|---|---|
| pr_24 | no | 0/1 | 0 (0) | 0 (NO) | 0.0238 | 13.5s (12.4s) |  |
| pr_25 | no | 1/1 | 2 (2) | 0 (NO) | 0.0294 | 62.1s (10.0s) |  |
| pr_26 | no | 1/1 | 1 (1) | 0 (yes) | 0.0290 | 11.3s (10.0s) |  |
| pr_27 | no | 1/1 | 1 (1) | 0 (yes) | 0.0284 | 14.5s (8.3s) |  |
| pr_28 | no | 1/1 | 1 (1) | 0 (NO) | 0.0193 | 10.2s (8.5s) |  |
| pr_29 | no | 0/1 | 0 (0) | 0 (NO) | 0.0191 | 6.7s (5.6s) |  |
| pr_c4 | yes | 0/0 | 0 (0) | 0 (-) | 0.0122 | 7.2s (6.2s) |  |
| pr_c6 | yes | 0/0 | 0 (0) | 0 (-) | 0.0049 | 3.8s (2.5s) |  |

## Agent runs

- **pr_24**: 1 steps; needed seen: -
  1. submit_review
- **pr_25**: 3 steps; needed seen: -
  1. find_usages('attribute')
  2. search_code('field_obj.attribute or attr_name set_value in schema _deserialize')
  3. submit_review
- **pr_26**: 4 steps; needed seen: Schema._do_load @ step 3
  1. find_definition('is_iterable_but_not_string'), read_file('src/marshmallow/schema.py', 600, 700)
  2. read_file('src/marshmallow/schema.py', 790, 880)
  3. read_file('src/marshmallow/schema.py', 880, 960)
  4. submit_review
- **pr_27**: 2 steps; needed seen: Schema._invoke_field_validators @ step 1, Schema._run_validator @ step 1
  1. search_code('data_key used for error keys'), find_usages('data_key')
  2. submit_review
- **pr_28**: 2 steps; needed seen: -
  1. read_file('src/marshmallow/fields.py', 570, 670)
  2. submit_review
- **pr_29**: 2 steps; needed seen: -
  1. read_file('src/marshmallow/fields.py', 540, 650), find_usages('_nested_normalized_option')
  2. submit_review
- **pr_c4**: 2 steps; needed seen: -
  1. find_usages('ensure_text_type')
  2. submit_review
- **pr_c6**: 1 steps; needed seen: -
  1. submit_review

## Comments

- **pr_25** `src/marshmallow/fields.py:266` [major] caught bug 0: The comment identifies that a callable `attribute` is also used on the load side (Schema._deserialize with set_value, _invoke_field_validators), causing crashes or garbage for non-dump_only fields, and suggests dump_only or ignoring callables. This matches the known bug's root cause and behavior.
- **pr_25** `src/marshmallow/fields.py:266` [minor] real: The behavior described is accurate: the callable bypasses accessor and default, so AttributeError propagates. Marshmallow's default get_value swallows missing attributes returning default (so dump_default applies), whereas a callable raising AttributeError would raise instead. This is a real inconsistency/design gap, and Schema.get_attribute is bypassed too. It's minor but a legitimate edge case worth documenting or handling.
- **pr_26** `src/marshmallow/schema.py:627` [major] caught bug 0: The comment identifies the same root cause: a one-shot iterable is consumed in _deserialize while _do_load reuses the same data as original_data, so downstream consumers get an exhausted generator, and it proposes materializing in _do_load. It misses the specific zip(strict=True) ValueError crash for @validates_schema and says pass_original is the trigger, but the core bug (exhausted original_data) and fix match.
- **pr_27** `src/marshmallow/schema.py:513` [major] caught bug 0: The comment identifies the same root cause: _data_key is only used in _serialize/_deserialize while _invoke_field_validators and _run_validator still use the untransformed key, causing inconsistent error keys and wrong data_key argument to @validates. It also adds Pluck, which is extra but doesn't detract.
- **pr_28** `src/marshmallow/fields.py:663` [major] caught bug 0: The comment identifies the same root cause: fallback only when partial is None, so a parent's collection partial (empty sub-list) overrides the field's partial=True, contradicting the docstring. It proposes the same merge fix (True wins, union of collections). The extra partial=False claim is a minor addition.
