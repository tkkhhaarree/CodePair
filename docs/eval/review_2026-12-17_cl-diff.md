# Review eval: cl-diff (2026-12-17)

Reviewer: claude-sonnet-5-5 (effort medium)  |  Judge: claude-sonnet-5-5 (effort medium)  |  Line tolerance: +-3  |  Related code: none (diff only)

PR set: `evals/prs_context_loader`

## Summary

| Metric | Value |
|---|---|
| PRs run (failed) | 14 (0) |
| Bug recall | 30% (3/10) |
| ...bugs needing other files | 1/5 |
| ...bugs visible in the diff | 2/5 |
| Precision | 46% (6/13 comments real) |
| False alarms on clean PRs | 2 across 4 clean PRs |
| Comments dropped by post-filter | 0 |
| Reviewer cost per PR (mean / p95) | $0.0086 / $0.0126 |
| Review latency per PR, whole pipeline (mean / p95) | 4.7s / 6.9s |
| ...of which the LLM call (mean / p95) | 4.3s / 6.6s |
| Related code per PR (mean lines / mean s) | 0 / 0.0s |
| Needed chunk reached the prompt | 0/0 labelled PRs |
| Agent steps per PR (mean) / wrap-ups | n/a / 0 |
| Judge cost (total) | $0.0879 |
| Total cost of this run | $0.2090 |

## Per PR

| PR | Clean | Bugs caught | Comments (real) | Related lines (needed?) | Reviewer $ | Latency (LLM) | Error |
|---|---|---|---|---|---|---|---|
| pr_01 | no | 0/1 | 0 (0) | 0 (-) | 0.0049 | 3.2s (2.7s) |  |
| pr_02 | no | 0/1 | 2 (0) | 0 (-) | 0.0122 | 6.9s (6.6s) |  |
| pr_03 | no | 0/1 | 0 (0) | 0 (-) | 0.0080 | 3.7s (3.3s) |  |
| pr_04 | no | 1/1 | 1 (1) | 0 (-) | 0.0083 | 6.2s (5.8s) |  |
| pr_05 | no | 1/1 | 1 (1) | 0 (-) | 0.0080 | 5.5s (5.2s) |  |
| pr_06 | no | 0/1 | 2 (0) | 0 (-) | 0.0126 | 5.6s (5.2s) |  |
| pr_07 | no | 0/1 | 1 (1) | 0 (-) | 0.0107 | 4.8s (4.4s) |  |
| pr_08 | no | 0/1 | 1 (1) | 0 (-) | 0.0082 | 4.3s (3.9s) |  |
| pr_09 | no | 0/1 | 1 (0) | 0 (-) | 0.0082 | 4.3s (3.8s) |  |
| pr_10 | no | 1/1 | 1 (1) | 0 (-) | 0.0088 | 4.3s (3.8s) |  |
| pr_c1 | yes | 0/0 | 0 (0) | 0 (-) | 0.0056 | 2.5s (2.1s) |  |
| pr_c2 | yes | 0/0 | 0 (0) | 0 (-) | 0.0064 | 2.4s (1.9s) |  |
| pr_c3 | yes | 0/0 | 1 (0) | 0 (-) | 0.0088 | 6.6s (6.0s) |  |
| pr_c4 | yes | 0/0 | 2 (1) | 0 (-) | 0.0104 | 5.9s (5.4s) |  |

## Comments

- **pr_02** `context_loader/collect.py:361` [major] NOT real: The comment is speculative and hedged about code outside the diff. It says walk() may return None on early paths, then admits that is harmless. It also guesses that listing.entries is filtered, with no evidence in the diff. Entries are most likely the raw listing, and the diff shows no filtering step. Whether there are early returns that give a wrong count is unverified. The claim of a bug is unsupported.
- **pr_02** `context_loader/collect.py:364` [minor] NOT real: The comment is speculative: it asks to verify consumers without identifying any actual one that breaks. The overwrite claim is also weak, since the walk only runs for entries of kind directory that were descended into. The test suite already changed a CLI test to avoid empty dirs, suggesting consumers were considered. No concrete defect is shown.
- **pr_04** `context_loader/git.py:513` [major] caught bug 0: The comment identifies that removing --no-renames makes rename records two NUL-separated fields, and the parser treats each as an 'XY path' record, so the trailing old path is misparsed or raises. It suggests consuming the extra field after R/C, matching the known bug's root cause and fix.
- **pr_05** `context_loader/filesystem.py:267` [major] caught bug 0: The comment identifies that breaking on overflow stops source_characters counting (making it only a lower bound) and skips validation of the rest of the file (NUL/invalid UTF-8), matching both aspects of the known bug and a similar fix.
- **pr_06** `context_loader/collect.py:152` [major] NOT real: The old code returned ENTRY_FILE_SPECS[0], just_spec, *ENTRY_FILE_SPECS[1:], and docs list order pyproject, just, package.json, Makefile, Cargo, go.mod, so ENTRY_FILE_SPECS is likely [pyproject, package.json, Makefile, Cargo, go.mod]. The new code's index use ([1]=package.json, skip [2]=Makefile, [3:]) is then correct. The comment itself concedes it's correct if index 2 is Makefile and only raises fragility, which is a speculative style concern; the existing code was already index-based. The test also validates the behavior.
- **pr_06** `docs/reference.md:157` [nit] NOT real: The diff shows line 157 as a removed line (prefixed with '-' in the diff) and the new lines 158-159 as additions. The old sentence is removed, not left as context. The comment misreads the diff; the rendered doc is fine.
- **pr_07** `context_loader/cli.py:103` [major] real: The comment identifies genuine issues: relpath is lexical so a symlinked repo path (e.g. macOS /var vs /private/var, or a --repo given via symlink) won't map correctly, causing wrong relative paths or '..' rejections; on Windows a different drive raises an uncaught ValueError; and outside paths yield misleading '..' errors. Some claims are speculative (the existing test likely still passes via '..' rejection), but the core claim about lack of containment checking and symlink normalization is valid, especially since the README says symlinks are normalized.
- **pr_08** `tests/test_agents_selection.py:238` [nit] real: The PR's sole functional change is adding the `exact_path` reason, but the added test asserts only the pre-existing `path_match`. Removing the new line would leave the test passing, so the new behavior is untested. The comment's claim is accurate and the suggested fix is reasonable.
- **pr_09** `context_loader/agents.py:197` [nit] NOT real: The docs in the diff say omitted chars is measured against the whole normalized source, so selected+omitted equals normalized source length even with early scan end. The concern is speculative; the label is described as the normalized sum, and the test uses normalized content. No demonstrated bug.
- **pr_10** `context_loader/collect.py:184` [major] caught bug 0: The comment identifies the same root cause: packageManager assumed to be a string, so non-string values (123, null) cause AttributeError on .split that crashes the whole collection. It also adds an injection concern, but the core bug matches and the suggested fix is equivalent.
- **pr_c3** `context_loader/collect.py:166` [minor] NOT real: The comment is speculative: it admits it doesn't know how the loop body handles non-string values, and the test asserts they are filtered, so that part is not a demonstrated problem. The duplicate-name concern is also unverified, since the diff doesn't show whether declarations are de-duplicated downstream (table_order suggests sorting/dedup logic exists).
- **pr_c4** `context_loader/agents.py:174` [minor] real: The change from strip() on the escaped text to strip(" ") on the raw text does alter behavior for trailing tabs, newlines, and NBSP, and the comment states this accurately. It is hedged, though: it never pins down what the old or new output is, and the change may well be deliberate (stripping only spaces keeps escapes like \t visible). Still, it is an unflagged behavior change on the short-heading path with no test, so it is worth raising, though minor.
- **pr_c4** `context_loader/agents.py:182` [nit] NOT real: The comment is speculative: it raises a hypothetical about display_text without evidence that it is context-dependent. The function is an escaper for control characters (e.g. \x1b), which is almost certainly per-character, and the PR's own test checks the behavior. In Python, str iterates code points, so surrogate pairs are not a concern. The comment asks to "confirm", which makes it a low-value guess rather than a demonstrated problem.
