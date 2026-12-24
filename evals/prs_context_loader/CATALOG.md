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

## Batch 2

| PR | Change (what the author meant) | Bug (what it breaks) | Code needed to see it |
|---|---|---|---|
| pr_06 | Accept a lowercase `makefile` (GNU make's precedence), like `justfile` | `_collect_commands` still parses targets only for the name `Makefile`: the file is shown but its commands vanish (also for `Makefile` on case-insensitive filesystems) | `collect._collect_commands` (same file, outside the hunk) |
| pr_07 | Accept an absolute `--path` by making it relative to `--repo` | JSON formats accept a subdirectory (or symlink) as `--repo`; the path must be relative to the repository root, so it becomes `../…` (exit 2) or loses its leading directories | `git._discover_repository` |
| pr_08 | New `exact_path` selection reason | `_ordered_reasons` keeps only names in `_SELECTION_REASON_ORDER`, so the reason is silently dropped from Markdown and JSON | `agents._ordered_reasons` (same file) |
| pr_09 | New `Total source characters` audit line | The section-admission estimate (`minimum_cost`) assumes the audit holds exactly two numbers; the third makes it short by a few bytes, an over-budget selection is admitted, and the whole selection collapses to the 4 KiB head | `agents._select_agents_content` (same file) |
| pr_10 | Use package.json's `packageManager` as the script runner | A non-string value (null, number, list) raises `AttributeError` and fails the whole run, where every other extractor keeps parse problems local | none (visible in the hunk) |

Candidate dropped because the upstream suite caught it: relative commit dates (`%ar`), which break
byte-identical output across runs (five determinism tests failed). Ideas rejected before building,
because existing tests already pin them: a new `Availability` reason without a display sentence,
nested-scan symlink following, compact JSON skipping the nested scan, a bigger change-list limit,
parsing commands from the displayed (8 KiB) entry files.

## Clean PRs (no bug: they measure false alarms)

Same rules as the bug PRs (upstream suite and ruff pass, comparable size, a test in the PR), no
proof test.

| PR | Change |
|---|---|
| pr_c1 | `--focus` ignores generic request words (`add`, `implement`, `need`, `needs`, `please`) |
| pr_c2 | Directory tree also skips `.gradle`, `.svelte-kit` and `.turbo` |
| pr_c3 | Declared commands also read Poetry's `[tool.poetry.scripts]` (string values only, like `[project.scripts]`) |
| pr_c4 | A long audit heading is cut between characters, never inside an escape such as `\x1b` |

## Suspicious-but-correct clean PRs (batch 2 of clean PRs)

Clean PRs whose code *looks* wrong. They measure whether the reviewer raises false alarms on code
that a quick read gets wrong. Same rules as the other clean PRs. The `suspicious` field in each
JSON (never shown to the reviewer) says what looks wrong and why it isn't.

| PR | Change | Looks wrong because... | ...but it's correct because |
|---|---|---|---|
| pr_c5 | npm `preX`/`postX` hooks are hidden when `X` exists | `name[3:]` seems to hide `prettier`, `preview`, `postcss` | the rest of the name must itself be a script |
| pr_c6 | Makefile lines ending in `\` are joined before matching | `split("\n")` + `endswith("\\")` seems to break on CRLF files | `filesystem.read_validated_text` already normalises every line ending (outside the diff) |
| pr_c7 | Simplify the `\r`-at-a-read-boundary branch | looks like it changes how newlines are counted | exact refactor: both old arms did the same thing |
| pr_c8 | poethepoet `[tool.poe.tasks]` as `poe <name>` | `except (TypeError, StopIteration)` seems to swallow errors | skipping bad values locally is the repo's contract; `next()` is called directly, not in a generator |
