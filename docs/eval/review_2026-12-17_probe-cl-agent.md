# Review eval: probe-cl-agent (2026-12-17)

Reviewer: claude-sonnet-5-5 (effort medium)  |  Judge: claude-sonnet-5-5 (effort medium)  |  Line tolerance: +-3  |  Related code: agent with tools on index 'context-loader' (PR only up front)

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
| Reviewer cost per PR (mean / p95) | $0.0168 / $0.0168 |
| Review latency per PR, whole pipeline (mean / p95) | 6.9s / 6.9s |
| ...of which the LLM call (mean / p95) | 5.9s / 5.9s |
| Related code per PR (mean lines / mean s) | 0 / 0.0s |
| Needed chunk seen by the agent | 1/1 labelled PRs |
| Agent steps per PR (mean) / wrap-ups | 2.0 / 0 |
| Judge cost (total) | $0.0034 |
| Total cost of this run | $0.0202 |

## Per PR

| PR | Clean | Bugs caught | Comments (real) | Related lines (needed?) | Reviewer $ | Latency (LLM) | Error |
|---|---|---|---|---|---|---|---|
| pr_x1 | no | 1/1 | 1 (1) | 0 (yes) | 0.0168 | 6.9s (5.9s) |  |

## Agent runs

- **pr_x1**: 2 steps; needed seen: _change_lines @ step 1
  1. find_usages('display_text')
  2. submit_review

## Comments

- **pr_x1** `context_loader/filesystem.py:64` [major] caught bug 0: The comment identifies that removing the backtick escape breaks Markdown code spans in render.py (_change_lines, _command_line), causing early span closure, garbled output and Markdown injection, matching the known bug and its fixes.
