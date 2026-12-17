# Review set: context-loader (post-cutoff demo repo)

Each PR is a branch in the local clone (`D:\context-loader`) made from `demo-main` (upstream
`fb2f6be`). Labels (`pr_*.json`) are never shown to the reviewer; neither are the proofs.

Rules every bug PR follows:
- **Passes the upstream test suite** (372 tests, minus the install tests). A bug the existing tests
  catch would never reach review, so such candidates were dropped.
- **Passes upstream ruff** (lint + format).
- **Proven:** `proofs/test_pr_NN.py` fails on the branch and passes with `proofs/pr_NN_fix.diff`, both
  in the sandbox: `python -m evals.check_proofs --dir evals/prs_context_loader --repo-path D:\context-loader`
- **Not guessable from the diff alone:** the broken promise lives in code the diff doesn't show.

## Batch 1

| PR | Change (what the author meant) | Bug (what it breaks) | Code needed to see it |
|---|---|---|---|
| pr_01 | Fall back to `CLAUDE.md` when `AGENTS.md` is absent | Downstream code recognises instructions by the name "AGENTS.md": JSON labels CLAUDE.md as an entry file, render files its body under the wrong section | `application._source_kind`, `render._included_source_bodies` |
| pr_02 | New tree kind `empty_directory` | `render._tree_line` doesn't know the kind and prints a bare name, i.e. "file". The PR's test edit (a file added to `bdir`) hides it | `render._tree_line` |
| pr_03 | New `instructions-first` layout in render | The CLI's `--layout` choices weren't updated: the option is rejected (exit 2), the feature is unreachable | `cli._parser` |
| pr_04 | Drop `--no-renames` to show renames | Porcelain `-z` gives a rename as two records; the parser raises on the bare source path, so any staged rename breaks the whole run | `git._working_tree_changes` (same function, outside the hunk) |
| pr_05 | Stop reading a file once the capture is full | `source_characters` must count the whole file (docstring + docs); the AGENTS audit now under-reports omitted characters (~324k instead of ~1.1M), and the rest of the file is no longer validated | `agents._selection_state` |

Candidates dropped because the upstream suite caught them: ASCII-only JSON, bounded
incomplete-directory list, reading entry files once, an un-escaped new `Availability` reason.
A 32 KiB README limit passed the suite but was dropped as weak (omission under the global limit is
designed behaviour).
