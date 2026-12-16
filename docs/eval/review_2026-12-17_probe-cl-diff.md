# Review eval: probe-cl-diff (2026-12-17)

Reviewer: claude-sonnet-5-5 (effort medium)  |  Judge: claude-sonnet-5-5 (effort medium)  |  Line tolerance: +-3  |  Related code: none (diff only)

## Summary

| Metric | Value |
|---|---|
| PRs run (failed) | 1 (0) |
| Bug recall | 100% (1/1) |
| ...bugs needing other files | 1/1 |
| ...bugs visible in the diff | 0/0 |
| Precision | 100% (1/1 comments real) |
| False alarms on clean PRs | 0 across 0 clean PRs |
| Comments dropped by post-filter | 0 |
| Reviewer cost per PR (mean / p95) | $0.0082 / $0.0082 |
| Review latency per PR, whole pipeline (mean / p95) | 8.4s / 8.4s |
| ...of which the LLM call (mean / p95) | 6.5s / 6.5s |
| Related code per PR (mean lines / mean s) | 0 / 0.0s |
| Needed chunk reached the prompt | 0/0 labelled PRs |
| Agent steps per PR (mean) / wrap-ups | n/a / 0 |
| Judge cost (total) | $0.0035 |
| Total cost of this run | $0.0117 |

## Per PR

| PR | Clean | Bugs caught | Comments (real) | Related lines (needed?) | Reviewer $ | Latency (LLM) | Error |
|---|---|---|---|---|---|---|---|
| pr_x1 | no | 1/1 | 1 (1) | 0 (-) | 0.0082 | 8.4s (6.5s) |  |

## Comments

- **pr_x1** `context_loader/filesystem.py:64` [major] caught bug 0: The comment identifies that removing the backtick escape lets a backtick in a path close a Markdown code span early, corrupting the report and allowing injection of Markdown content. This matches the known bug's root cause and behavior, and the suggested fix is the same.
