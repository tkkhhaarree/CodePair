# Review eval: cl-rag (2026-12-17)

Reviewer: claude-sonnet-5-5 (effort medium)  |  Judge: claude-sonnet-5-5 (effort medium)  |  Line tolerance: +-3  |  Related code: from index 'context-loader'

PR set: `evals/prs_context_loader`

## Summary

| Metric | Value |
|---|---|
| PRs run (failed) | 14 (0) |
| Bug recall | 70% (7/10) |
| ...bugs needing other files | 3/5 |
| ...bugs visible in the diff | 4/5 |
| Precision | 71% (15/21 comments real) |
| False alarms on clean PRs | 3 across 4 clean PRs |
| Comments dropped by post-filter | 0 |
| Reviewer cost per PR (mean / p95) | $0.0222 / $0.0284 |
| Review latency per PR, whole pipeline (mean / p95) | 7.9s / 24.2s |
| ...of which the LLM call (mean / p95) | 5.6s / 8.7s |
| Related code per PR (mean lines / mean s) | 272 / 1.9s |
| Needed chunk reached the prompt | 3/9 labelled PRs |
| Agent steps per PR (mean) / wrap-ups | n/a / 0 |
| Judge cost (total) | $0.1254 |
| Total cost of this run | $0.4363 |

## Per PR

| PR | Clean | Bugs caught | Comments (real) | Related lines (needed?) | Reviewer $ | Latency (LLM) | Error |
|---|---|---|---|---|---|---|---|
| pr_01 | no | 1/1 | 1 (1) | 300 (NO) | 0.0200 | 24.2s (4.1s) |  |
| pr_02 | no | 1/1 | 3 (1) | 296 (NO) | 0.0281 | 9.2s (7.9s) |  |
| pr_03 | no | 0/1 | 2 (2) | 300 (NO) | 0.0265 | 7.1s (5.6s) |  |
| pr_04 | no | 1/1 | 1 (1) | 294 (NO) | 0.0220 | 5.4s (4.8s) |  |
| pr_05 | no | 1/1 | 1 (1) | 259 (NO) | 0.0219 | 8.0s (7.3s) |  |
| pr_06 | no | 0/1 | 2 (1) | 300 (yes) | 0.0237 | 5.6s (4.4s) |  |
| pr_07 | no | 0/1 | 3 (3) | 299 (NO) | 0.0284 | 9.9s (8.7s) |  |
| pr_08 | no | 1/1 | 2 (2) | 257 (yes) | 0.0222 | 8.0s (7.0s) |  |
| pr_09 | no | 1/1 | 1 (1) | 298 (yes) | 0.0223 | 7.8s (7.1s) |  |
| pr_10 | no | 1/1 | 2 (2) | 227 (-) | 0.0201 | 5.4s (4.7s) |  |
| pr_c1 | yes | 0/0 | 1 (0) | 295 (-) | 0.0217 | 4.7s (3.9s) |  |
| pr_c2 | yes | 0/0 | 0 (0) | 262 (-) | 0.0191 | 3.3s (2.7s) |  |
| pr_c3 | yes | 0/0 | 1 (0) | 247 (-) | 0.0182 | 5.8s (4.9s) |  |
| pr_c4 | yes | 0/0 | 1 (0) | 181 (-) | 0.0168 | 5.6s (4.7s) |  |

## Comments

- **pr_01** `context_loader/collect.py:513` [minor] caught bug 0: The comment flags that the CLAUDE.md fallback may be mishandled downstream because code assumes AGENTS.md, so the source could be reported under the wrong source or status. That is the same root cause as the known bug, but it is hedged with "may" and "verify". It never names the concrete symptoms: `_source_kind` returning "entry_file", or the body being filed under "Project Entry Files" in render. It does identify name-based inference and mislabeling in `_sources`, which matches the core.
- **pr_02** `context_loader/collect.py:361` [major] NOT real: The diff shows only part of `walk`; the comment speculates about early returns (depth limit) that are not visible and states them as fact. The comment is also internally muddled. It is plausible an early `return` exists (e.g., at depth limit, or when capped), which would return None and break the `-> int` contract, but nothing in the diff confirms it. The diff adds `return len(listing.entries)` at the end, and the hunk at line 312-313 shows `if listing.capped:` which might have a return inside. A capped listing has entries, so it wouldn't be empty anyway. The claim is speculative and likely partly false, so it's not a verified problem.
- **pr_02** `context_loader/collect.py:364` [major] caught bug 0: The comment pinpoints that render's `_tree_line` won't handle the new `empty_directory` kind and so renders empty directories without a trailing slash, like files. This matches the known bug's root cause and wrong behavior, and the suggested fix is the same.
- **pr_02** `tests/test_cli.py:934` [minor] NOT real: The test change was needed to keep the existing test's expectations valid; the new behavior is directly tested in test_directory_tree.py. The CLI-level rendering of empty directories is arguably a minor gap, but the comment's claim that it 'masks' the change is weak and mostly stylistic preference.
- **pr_03** `context_loader/render.py:59` [major] real: The comment is internally muddled, but its core point holds: the PR claims instructions are the last section dropped under the global limit, yet the added test only checks ordering and never exercises omission under a tight limit. That is a real test gap. The comment is hedged and partly self-contradictory, though, and the underlying behavior (sequential budget consumption, so first-rendered sections survive) is plausibly correct.
- **pr_03** `context_loader/render.py:443` [minor] real: The diff shows the old code fell back to the default order for any layout other than 'cache-friendly', and the new code does a direct dict lookup that raises KeyError for unknown values. This is a real behavior change for programmatic callers, though the comment hedges on whether validation exists elsewhere. It is a legitimate minor regression worth raising.
- **pr_04** `context_loader/git.py:513` [major] caught bug 0: The comment identifies the same root cause (removal of --no-renames causes R/C records to emit an extra bare source-path field that the parser treats as a normal record) and the same failure ('unable to parse repository Git state' for staged git mv), with the same fix options.
- **pr_05** `context_loader/filesystem.py:267` [major] caught bug 0: The comment pinpoints the same early break at line 267, and states both consequences from the known bug: validation of the rest of the file (NUL / invalid UTF-8) is skipped, and source_characters counts only what was read rather than the whole file. The suggested fix (keep reading to validate and count) matches too. The extra speculation about the scan limit is minor.
- **pr_06** `context_loader/collect.py:156` [major] real: The comment claims a command-extraction branch elsewhere in collect.py checks only `source.name == "Makefile"`. The diff does not show that code, but it adds "makefile" to _COMMAND_ENTRY_NAMES, which implies command extraction is name-based. The existing justfile handling is likely name-based too, probably with a `source.name in {"justfile","Justfile"}` check. A Makefile-only branch is plausible, and the test only checks the entry section, which fits the claim. The claim is specific and plausible, and the PR's addition of makefile to _COMMAND_ENTRY_NAMES suggests the author intended commands to be extracted, so a missed branch would be a real bug.
- **pr_06** `context_loader/collect.py:157` [minor] NOT real: The slicing by index is a mild fragility, but ENTRY_FILE_SPECS is a fixed constant and the existing code already used index-based slicing; the second claim is vague speculation ('may not') without evidence. Not a clearly real problem.
- **pr_07** `context_loader/cli.py:103` [major] real: The comment's core claims hold: os.path.relpath is purely lexical, so outside absolute paths become '../..' paths that get rejected by downstream validation with a message that no longer matches the documented 'absolute inside --repo' behavior. Symlinked or non-normalized --repo (e.g. macOS /var vs /private/var) combined with a resolved absolute path would wrongly reject an inside file. There is no explicit inside-repo check. The tests don't cover these cases. A minor part is slightly off: relpath normalizes '..' in the absolute path, which is the lexical behavior described, and it's rejected anyway, so that is harmless. Overall a real robustness and UX gap.
- **pr_07** `context_loader/cli.py:103` [minor] real: The comment is partly valid: os.path.relpath raises ValueError on different drives on Windows, or for an empty start path. We can't see the except clause, but it likely catches specific error types, so an uncaught ValueError is plausible. Also, an absolute path outside the repo becomes '../...' which the loader rejects, a good outcome. The repo-root-to-'.' claim is speculative. The Windows different-drive case is a real, if minor, edge case, and the claim hedges with 'likely'.
- **pr_07** `tests/test_cli.py:268` [major] real: The change converts absolute paths via os.path.relpath without checking containment, and the existing test with '/absolute/target.py' now passes only by accident via the '..' rejection. The comment correctly identifies this and the test gap for outside-absolute and symlinked --repo (relpath on non-resolved repo vs resolved path could yield '..' for legitimate paths). This is a valid, worthwhile test gap.
- **pr_08** `context_loader/agents.py:349` [major] caught bug 0: The comment identifies the same root cause: _ordered_reasons filters by _SELECTION_REASON_ORDER, which lacks "exact_path", so the new reason is silently dropped from the audit output. It also proposes the same fix.
- **pr_08** `tests/test_agents_selection.py:238` [minor] real: The PR adds a new `exact_path` reason, but the added test asserts only `path_match`, which existed before the change. The test would pass even if the new code were removed, so the new behavior is untested. The comment is accurate and the suggested fix is reasonable.
- **pr_09** `context_loader/agents.py:197` [major] caught bug 0: The comment identifies the same root cause: minimum_cost only accounts for two numeric fields and omits the new total line's digits, causing under-estimation, admission of a section that doesn't fit, and the RuntimeError path in _fit_agents_index. It doesn't mention the 4 KiB head fallback collapse explicitly, but it mentions the RuntimeError path, and the core bug matches.
- **pr_10** `context_loader/collect.py:184` [major] caught bug 0: The comment pinpoints the same line and root cause: packageManager assumed to be a string, non-string values (null, number, list) raise AttributeError on .split, crashing context collection. The suggested fix matches too.
- **pr_10** `context_loader/collect.py:186` [minor] real: The packageManager value is unvalidated repo content that is interpolated into a command string shown to an agent. A malicious value would appear as a runnable command, though the scripts' values are already shown and equally untrusted, so the added risk is marginal. There is also a real adjacent bug: if packageManager is not a string (e.g. a number), `.split` raises AttributeError and crashes. The comment itself, though, is about validation of the runner string, which is a reasonable hardening and a legitimate point, even if low severity. Restricting to known managers is also correct for functionality, since Corepack only supports a fixed set of managers (npm, pnpm, yarn).
- **pr_c1** `context_loader/agents.py:33` [minor] NOT real: The comment is speculative about code outside the diff, and its premise is internally inconsistent. Stopword filtering typically applies to both the query tokens and the section tokens, so a heading like "Add a Dependency" would lose "add" only for matching purposes. It could still match on "dependency". A focus of just "add" yielding no match is the intended behavior of this change, and the PR is explicitly meant to ignore such words. The concern about real technical uses like `git add` is marginal, since a focus of "git add" still matches on "git". The comment is hedged ("If the set is also applied...") and not a clear bug.
- **pr_c3** `context_loader/collect.py:163` [minor] NOT real: The comment is speculative: it asks the author to confirm unseen dedupe behavior and skipping of non-string values. The test already shows the inline-table entry (build) is skipped, so that concern is covered. The table_order variable existed before and likely exists precisely for dedupe/ordering. No concrete bug is demonstrated.
- **pr_c4** `context_loader/agents.py:174` [minor] NOT real: The comment's claim is internally contradictory: the old code did display_text(heading).strip(), so whitespace controls escaped by display_text (e.g. \x09) would not be stripped, rendering as "\x09Title". The new code strips only spaces first then escapes, giving the same "\x09Title" output. So the claimed behavior change ("Title" vs "\x09Title") is backwards; the old output was also escaped. Real differences are only subtle (e.g. NBSP, if display_text leaves it unescaped, was stripped by the old code but not now), which the comment doesn't accurately describe. The comment's central claim is wrong.
