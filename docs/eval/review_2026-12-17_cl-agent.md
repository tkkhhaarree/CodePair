# Review eval: cl-agent (2026-12-17)

Reviewer: claude-sonnet-5-5 (effort medium)  |  Judge: claude-sonnet-5-5 (effort medium)  |  Line tolerance: +-3  |  Related code: agent with tools on index 'context-loader' (PR only up front)

PR set: `evals/prs_context_loader`

## Summary

| Metric | Value |
|---|---|
| PRs run (failed) | 14 (1) |
| Bug recall | 78% (7/9) |
| ...bugs needing other files | 4/5 |
| ...bugs visible in the diff | 3/4 |
| Precision | 91% (10/11 comments real) |
| False alarms on clean PRs | 0 across 4 clean PRs |
| Comments dropped by post-filter | 0 |
| Reviewer cost per PR (mean / p95) | $0.0180 / $0.0406 |
| Review latency per PR, whole pipeline (mean / p95) | 10.2s / 33.0s |
| ...of which the LLM call (mean / p95) | 6.4s / 10.0s |
| Related code per PR (mean lines / mean s) | 0 / 0.0s |
| Needed chunk seen by the agent | 5/8 labelled PRs |
| Agent steps per PR (mean) / wrap-ups | 2.2 / 0 |
| Judge cost (total) | $0.0525 |
| Total cost of this run | $0.2868 |

## Per PR

| PR | Clean | Bugs caught | Comments (real) | Related lines (needed?) | Reviewer $ | Latency (LLM) | Error |
|---|---|---|---|---|---|---|---|
| pr_01 | no | 1/1 | 2 (1) | 0 (yes) | 0.0406 | 33.0s (10.0s) |  |
| pr_02 | no | 1/1 | 1 (1) | 0 (yes) | 0.0331 | 13.6s (9.0s) |  |
| pr_03 | no | 1/1 | 1 (1) | 0 (yes) | 0.0270 | 10.7s (6.8s) |  |
| pr_04 | no | 1/1 | 1 (1) | 0 (yes) | 0.0120 | 6.4s (5.7s) |  |
| pr_05 | no | 1/1 | 1 (1) | 0 (NO) | 0.0126 | 7.8s (7.1s) |  |
| pr_06 | no | 1/1 | 1 (1) | 0 (yes) | 0.0346 | 15.8s (9.2s) |  |
| pr_07 | no | 0/1 | 1 (1) | 0 (NO) | 0.0120 | 6.5s (5.8s) |  |
| pr_08 | no | 0/1 | 0 (0) | 0 (-) | 0.0000 | 0.0s (0.0s) | reviewer: LLMError: API call failed: BadRequestError: Error code: 400 - {'type': 'error', 'error': {'type': 'invalid_request_error', 'message': 'messages.3.content.0: Invalid `signature` in `thinking` block. The block is bound to a different conversation. Remove the block, or set `thinking.block_binding.prefix_mismatch_behavior` to "drop_block". That setting requires the `thinking-binding-controls-2026-08-01` value in the `anthropic-beta` header. The `tools` list differs from the one this block was created with.'}, 'request_id': 'req_011Ci7kMrxhidiFKQgwKQEih'} |
| pr_09 | no | 0/1 | 0 (0) | 0 (NO) | 0.0122 | 8.6s (4.8s) |  |
| pr_10 | no | 1/1 | 1 (1) | 0 (-) | 0.0103 | 5.7s (5.1s) |  |
| pr_c1 | yes | 0/0 | 1 (1) | 0 (-) | 0.0131 | 9.4s (6.4s) |  |
| pr_c2 | yes | 0/0 | 0 (0) | 0 (-) | 0.0053 | 2.8s (2.2s) |  |
| pr_c3 | yes | 0/0 | 1 (1) | 0 (-) | 0.0129 | 7.0s (6.3s) |  |
| pr_c4 | yes | 0/0 | 0 (0) | 0 (-) | 0.0088 | 4.9s (4.3s) |  |

## Agent runs

- **pr_01**: 3 steps; needed seen: _source_kind @ step 2
  1. read_file('context_loader/collect.py', 480, 530), find_definition('_select_agents_content')
  2. search_code('source="AGENTS.md" audit source name'), find_usages('AGENTS.md')
  3. submit_review
- **pr_02**: 3 steps; needed seen: _tree_line @ step 2
  1. read_file('context_loader/collect.py', 280, 400)
  2. search_code('scan_limit_directory kind rendering of tree entries'), find_usages('unreadable_directory')
  3. submit_review
- **pr_03**: 3 steps; needed seen: _parser @ step 2
  1. read_file('context_loader/render.py', 400, 500)
  2. search_code('cache-friendly layout choices')
  3. submit_review
- **pr_04**: 2 steps; needed seen: _working_tree_changes @ step 1
  1. read_file('context_loader/git.py', 480, 580)
  2. submit_review
- **pr_05**: 2 steps; needed seen: -
  1. read_file('context_loader/filesystem.py', 200, 300)
  2. submit_review
- **pr_06**: 3 steps; needed seen: _collect_commands @ step 2
  1. read_file('context_loader/collect.py', 100, 160), search_code('ENTRY_FILE_SPECS definition')
  2. find_usages('_COMMAND_ENTRY_NAMES'), search_code('Makefile target parsing commands')
  3. submit_review
- **pr_07**: 1 steps; needed seen: -
  1. submit_review
- **pr_08**: 0 steps; needed seen: -
- **pr_09**: 2 steps; needed seen: -
  1. search_code('chars_omitted chars_selected computed')
  2. submit_review
- **pr_10**: 2 steps; needed seen: -
  1. read_file('context_loader/collect.py', 165, 192)
  2. submit_review
- **pr_c1**: 2 steps; needed seen: -
  1. search_code('_MATCH_TOKEN_STOPWORDS usage')
  2. submit_review
- **pr_c2**: 1 steps; needed seen: -
  1. submit_review
- **pr_c3**: 2 steps; needed seen: -
  1. read_file('context_loader/collect.py', 135, 210)
  2. submit_review
- **pr_c4**: 2 steps; needed seen: -
  1. find_definition('display_text')
  2. submit_review

## Comments

- **pr_01** `context_loader/collect.py:513` [major] caught bug 0: The comment identifies the core root cause: the CLAUDE.md fallback is stored as instructions but downstream _source_kind only maps "AGENTS.md" to agents, so it gets labeled entry_file. It adds an extra agents.py concern, but the main bug is captured and the fix matches.
- **pr_01** `context_loader/collect.py:512` [minor] NOT real: The comment is speculative and mostly describes intended behavior. Falling back only on NOT_PRESENT is a reasonable design choice, and the claim that CLAUDE.md's unusable status replaces NOT_PRESENT is accurate but arguably desirable. The only concrete point is the lack of tests, and the diff shows none, but the comment is vague and hedged, with unclear policy concerns.
- **pr_02** `context_loader/collect.py:364` [major] caught bug 0: The comment identifies the same root cause: render._tree_line doesn't handle the new "empty_directory" kind, falls through to `return path`, and prints the empty directory without a trailing slash so it looks like a file. It also suggests essentially the same fix.
- **pr_03** `context_loader/render.py:36` [major] caught bug 0: The comment identifies the same root cause: the CLI's hardcoded argparse choices in cli._parser omit the new layout, so `--layout instructions-first` errors and the feature is unreachable. Its suggested fix also matches the known fix of deriving the choices from VALID_LAYOUTS.
- **pr_04** `context_loader/git.py:513` [critical] caught bug 0: The comment identifies the same root cause (removed --no-renames leads to rename records with a bare source path record) and the same failure (consume misparses and raises ContextLoaderError for staged renames), and suggests the same fixes.
- **pr_05** `context_loader/filesystem.py:267` [major] caught bug 0: The comment targets the same break at line 267 and identifies both consequences from the known bug: validation of the rest of the file is skipped (NUL/invalid UTF-8) and source_characters becomes only a partial count that callers would misreport. Its suggested fix (remove the break, keep scanning, skip only buffering) matches the known fix.
- **pr_06** `context_loader/collect.py:150` [major] caught bug 0: The review comment identifies the same root cause: _collect_commands only handles source.name == "Makefile", so a lowercase makefile's targets are never parsed and no `make` commands appear under Declared Commands, with the justfile precedent noted. The fix matches too.
- **pr_07** `context_loader/cli.py:103` [minor] real: relpath is purely lexical against the raw --repo string, so a symlinked or non-normalized --repo (e.g. macOS /tmp vs /private/tmp) with an absolute editor path under the real location yields a '../..' result that is rejected despite being inside the repo. The PR says symlinks are normalized, so this is a real edge case. The Windows cross-drive ValueError is also real; the surrounding try block likely only catches specific errors, so it could crash. The suggestion is reasonable.
- **pr_10** `context_loader/collect.py:184` [major] caught bug 0: The comment identifies the same root cause (packageManager not validated as a string, so null/number/object makes .split raise AttributeError and crash collection) at the same line, and its suggested fix uses an isinstance check with fallback to npm. The extra note about unsanitized interpolation is additional but does not detract.
- **pr_c1** `context_loader/agents.py:33` [minor] real: The claim that `_MATCH_TOKEN_STOPWORDS` is shared by `_matching_tokens` for headings, bodies and paths is plausible given the name and existing entries like "docs", "path" and "section", though the diff doesn't show it. If so, the side effect is real: headings like "Add Plugin" lose "add" as a match token, though "plugin" would still match, so the impact is modest. It is a legitimate design concern, and the test only checks focus behavior. The risk is a guess about unseen code, but it is likely true.
- **pr_c3** `context_loader/collect.py:163` [nit] real: The comment claims duplicate entries when both tables declare the same script. The diff shows the tables are all extended into declarations with no dedupe visible, so duplicates are plausible; there may be later dedupe by name that we can't see. The scenario is realistic during migration. But the claim that Poetry prefers [project.scripts] is roughly true in Poetry 2. Severity nit, still a legit edge case, though unverified code beyond the diff may dedupe.
