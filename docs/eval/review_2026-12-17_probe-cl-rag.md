# Review eval: probe-cl-rag (2026-12-17)

Reviewer: claude-sonnet-5-5 (effort medium)  |  Judge: claude-sonnet-5-5 (effort medium)  |  Line tolerance: +-3  |  Related code: from index 'context-loader'

## Summary

| Metric | Value |
|---|---|
| PRs run (failed) | 1 (0) |
| Bug recall | 100% (1/1) |
| ...bugs needing other files | 1/1 |
| ...bugs visible in the diff | 0/0 |
| Precision | 100% (2/2 comments real) |
| False alarms on clean PRs | 0 across 0 clean PRs |
| Comments dropped by post-filter | 0 |
| Reviewer cost per PR (mean / p95) | $0.0223 / $0.0223 |
| Review latency per PR, whole pipeline (mean / p95) | 32.2s / 32.2s |
| ...of which the LLM call (mean / p95) | 6.5s / 6.5s |
| Related code per PR (mean lines / mean s) | 297 / 25.1s |
| Needed chunk reached the prompt | 1/1 labelled PRs |
| Agent steps per PR (mean) / wrap-ups | n/a / 0 |
| Judge cost (total) | $0.0085 |
| Total cost of this run | $0.0308 |

## Per PR

| PR | Clean | Bugs caught | Comments (real) | Related lines (needed?) | Reviewer $ | Latency (LLM) | Error |
|---|---|---|---|---|---|---|---|
| pr_x1 | no | 1/1 | 2 (2) | 297 (yes) | 0.0223 | 32.2s (6.5s) |  |

## Comments

- **pr_x1** `context_loader/filesystem.py:64` [major] caught bug 0: The comment identifies the removed backtick escape in display_text, explains that render.py wraps output in single-backtick code spans, and that a backtick in a name closes the span early, corrupting the report and enabling Markdown injection. This matches the known bug's root cause and behaviour.
- **pr_x1** `context_loader/filesystem.py:64` [minor] real: The comment asserts that an existing test in a file not shown in the diff asserts backtick renders as \x60 and will now fail. The diff contains no test changes, and the claim is plausible given the docstring previously listed backticks, but we cannot verify the test's contents. It reads as specific and likely based on repo knowledge. A PR that changes escaping behavior without touching tests is a real gap if such a test exists; however, it's a guess about unseen code stated as fact. The Markdown-safety concern is also legitimate, since the report presumably uses backticks for code spans and a path containing a backtick could break formatting.
