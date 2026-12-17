# Review eval: cl-agent-pr08-fix (2026-12-18)

Reviewer: claude-sonnet-5-5 (effort medium)  |  Judge: claude-sonnet-5-5 (effort medium)  |  Line tolerance: +-3  |  Related code: agent with tools on index 'context-loader' (PR only up front)

PR set: `evals/prs_context_loader`

## Summary

| Metric | Value |
|---|---|
| PRs run (failed) | 1 (0) |
| Bug recall | 100% (1/1) |
| ...bugs needing other files | 0/0 |
| ...bugs visible in the diff | 1/1 |
| Precision | 100% (2/2 comments real) |
| False alarms on clean PRs | 0 across 0 clean PRs |
| Comments dropped by post-filter | 0 |
| Reviewer cost per PR (mean / p95) | $0.0694 / $0.0694 |
| Review latency per PR, whole pipeline (mean / p95) | 48.0s / 48.0s |
| ...of which the LLM call (mean / p95) | 17.8s / 17.8s |
| Related code per PR (mean lines / mean s) | 0 / 0.0s |
| Needed chunk seen by the agent | 1/1 labelled PRs |
| Agent steps per PR (mean) / wrap-ups | 9.0 / 1 |
| Judge cost (total) | $0.0081 |
| Total cost of this run | $0.0775 |

## Per PR

| PR | Clean | Bugs caught | Comments (real) | Related lines (needed?) | Reviewer $ | Latency (LLM) | Error |
|---|---|---|---|---|---|---|---|
| pr_08 | no | 1/1 | 2 (2) | 0 (yes) | 0.0694 | 48.0s (17.8s) |  |

## Agent runs

- **pr_08**: 9 steps (wrap-up); needed seen: _ordered_reasons @ step 4
  1. read_file('context_loader/agents.py', 290, 352)
  2. search_code('path_match reasons focus_match')
  3. find_usages('_section_relevance'), search_code('reasons sorted tuple selection entry budget_fallback')
  4. find_definition('_ordered_reasons')
  5. search_code('_SELECTION_REASON_ORDER')
  6. read_file('context_loader/agents.py', 140, 166)
  7. search_code('_SELECTION_REASON_ORDER = (')
  8. read_file('context_loader/agents.py', 1, 90)
  9. submit_review

## Comments

- **pr_08** `context_loader/agents.py:349` [major] caught bug 0: The comment identifies the same root cause: _ordered_reasons filters by _SELECTION_REASON_ORDER, which lacks exact_path, so the reason is dropped from audit and JSON output. It hedges that it couldn't confirm, but the diagnosis and fix match the known bug.
- **pr_08** `tests/test_agents_selection.py:238` [minor] real: The PR adds the `exact_path` reason, but the new test only asserts `path_match`, which existed before. The new behavior is never tested, so removing it would not fail any test. The comment is accurate and the suggested fix is reasonable.
