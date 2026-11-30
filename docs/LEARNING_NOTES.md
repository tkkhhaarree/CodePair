# Learning notes

Concepts learned while building CodePair, in plain English, with JS equivalents where useful.
Added to as we go. (Architecture and interview Q&A live in `HOW_IT_WORKS.md`.)

---

## Python project setup

**Virtual env (`.venv`)** - a private folder of packages for one project, like `node_modules`.
Python has no per-project packages by default, so without a venv everything installs globally.
- Create: `py -3.12 -m venv .venv` (`py -3.12` picks Python 3.12 on Windows; plain `python` was 3.14 here).
  `python -m venv .venv` also works, but uses whichever Python `python` points to.
- Activate (PowerShell): `.venv\Scripts\Activate.ps1`. Check: `python -c "import sys; print(sys.prefix)"`
  should print the `.venv` path.
- One venv per repo: CodePair has its own, the marshmallow demo repo has its own. Installing into the
  wrong one (active venv) is an easy mistake - check the prompt prefix before `pip install`.

**`pyproject.toml`** - the project's `package.json`. TOML is a config format (like INI/YAML).
- `[project] dependencies` = `dependencies`; `[project.optional-dependencies] dev` = `devDependencies`.
- `[build-system]` says which tool builds the package (setuptools here, flit in marshmallow).
- `pip install -e .` = install this project in "editable" mode (like `npm link`): code changes apply
  without reinstalling. `-e ".[dev]"` also installs the dev extras.
- pip knows how to install marshmallow because its repo ships its own `pyproject.toml`.

**ruff** - linter + formatter in one (ESLint + Prettier). Very fast (written in Rust).
**pytest** - test runner (Jest). Finds `test_*.py` files and `test_*` functions; plain `assert`.
**python-dotenv** - loads `.env` into environment variables (the `dotenv` npm package).

## Python idioms (picked up while writing code)

- **Comprehensions:** `[x.path for x in files if x.ok]` (list), `{f for f, _ in pairs}` (set),
  = JS `files.filter(...).map(...)`. `{}` alone is an empty *dict*; an empty set is `set()`.
- **Tuple unpacking:** `for file, line in pairs:` = JS `for (const [file, line] of pairs)`.
  `_` = "I don't need this part". `return a, b` returns a tuple; `a, b = f()` unpacks it.
- **Copies, not in-place changes:** `c.model_copy(update={...})` returns a NEW object
  (= `{...c, file: x}`); you must store it: `c = c.model_copy(...)`, or the change is lost.
- **f-strings:** `f"line {c.line} not shown"` = JS template string `` `line ${c.line} not shown` ``.
- **`is None` / `is not None`** to compare with None (not `==`).
- **Walrus `:=`** assigns inside an expression: `if (dup := find()) is not None:`. It has very low
  precedence, so **always wrap it in parentheses** - without them `dup := find() is not None`
  stores `True`/`False` in `dup`.
- **`d.get("key", default)`** = `d.key ?? default`; `d.get("key") or ""` also covers `null`/empty values.
- **Early return:** after `if ...: return`, no `else:` needed.
- **`ruff format file.py`** = Prettier: fixes spacing, trailing spaces, long lines.
- **`lambda`** = a one-expression unnamed function, used as a **callback** (= JS arrow function):
  `sorted(comments, key=lambda c: (c.file, c.line))`. Python's sort callback takes ONE item and
  returns the value to sort by (JS's takes two and compares). Any function works as a callback:
  `key=by_position` passes the function; `key=by_position()` would pass its result (wrong).
- **Tuples compare element by element**, so sorting by `(file, line)` = by file, then line.
- **Regex:** `re.findall(r"`([^`]+)`", text)` = list of every match of the `( )` group
  (here: text between backticks). `r"..."` = raw string, keeps backslashes as-is.
- **`any(cond for x in items)`** = JS `items.some(x => cond)`; `"a" in "cat"` on strings = `.includes()`.
- **`try / except SomeError as e:`** = `try / catch` that catches only that error type.
- **`sys.argv`** = `process.argv` (command-line words); **`sys.exit(code)`** = `process.exit(code)`;
  exit code 0 = success, non-zero = failure (scripts and CI read it).
- **Format spec in f-strings:** `f"{x:.4f}"` = 4 decimal places (= `x.toFixed(4)`).
- **`python -m package`** runs `package/__main__.py` (like `"main"`/`"bin"` in package.json).
  `python -m evals.judge` runs a module by its dotted name and makes imports start from the current
  folder, so `from app...` works. `python evals/judge.py` starts from `evals/` -> `No module named 'app'`.
  `python -m pytest` / `-m pip` = run that tool with *this* Python (the venv's copy).
  Only the word right after `-m` is a module name; everything after it is passed to that program:
  `python -m pytest tests/test_metrics.py -q` = run pytest, give it a file path (= `npx jest tests/x.test.js`).
- **`if not values:`** = "is the list empty?" (an empty list/string/dict counts as false).
- **`sorted(xs)`** returns a NEW sorted list; `xs.sort()` changes `xs` itself (= JS `.sort()`).
- **Implicit string concatenation:** `("abc " "def")` = `"abc def"`. Two strings side by side are
  joined. Ruff (ISC004) wants them inside `( )` so it's clearly on purpose, not a missing comma.
- **`argparse`** = command-line options (= `yargs`/`commander` in Node): `--label m1` becomes `args.label`.
- **`time.perf_counter()`** = a stopwatch (= `performance.now()`); only the difference between
  two readings means anything.
- **`pathlib`:** `root / "src" / "a.py"` joins paths with `/` (= `path.join`), right separator on
  every OS; `p.read_text(encoding="utf-8")` = `fs.readFileSync(p, "utf8")`.
- **`append` vs `extend`:** `xs.append([1, 2])` adds ONE item (a list) -> `[[1, 2]]`;
  `xs.extend([1, 2])` adds each item -> `[1, 2]` (= `push(list)` vs `push(...list)`).
- **Don't grow a list while looping over it:** `for x in xs: xs.append(...)` keeps going over the
  new items too (the loop runs to the list's *current* end). Collect into a separate list.
- **A function with no `return` returns `None`** (= JS `undefined`).
- **Keep `try` small:** wrap only the line that can raise, so a different bug with the same error
  type elsewhere isn't silently swallowed. `continue` = skip to the next loop item.
- **`@dataclass(frozen=True)`** = a class that is just named fields, read-only after creation
  (like a plain object you `Object.freeze`). Pydantic models are for data that needs validation.
- **`@cache`** (functools) remembers a function's result per argument: build something once, reuse it.
- **`Counter`** counts things: `Counter(c.kind for c in chunks)` -> `{"method": 692, ...}`.

## Docker

Postgres and Redis could be installed locally. Docker is used for three reasons:
1. Convenience - one `docker compose up -d`, same versions for everyone, easy to wipe.
2. **The sandbox (essential)** - agent-written code runs in a throwaway container with no network
   (`--network none`), CPU/memory/time limits. A local install cannot give that isolation.
3. Deploy - the same compose file runs on EC2.


## Eval design (M0/M2)

- The eval script is plain Python, not an agent. It runs the reviewer on each PR (diff + title +
  description only - never the bug labels), then matches comments to planted bugs by file and
  line (within ~3 lines), then asks an **LLM judge** (one call, no codebase access) "same bug?".
- **Proof rule:** each planted bug has a proof test that FAILS on the PR branch and PASSES with the
  fix patch applied. This proves the bug is real, not just our opinion.

## Why M1 (single-pass reviewer) exists

The simplest reviewer that could work: diff + PR text in, one LLM call, structured comments out.
No codebase search, no tools, no loop. Purposes:
1. **A baseline.** M2 measures it; M3 (RAG) and M4 (agent) are judged by how much they beat it.
   Without a baseline you can't prove the fancier versions help, or are worth their cost.
2. **The foundations everything reuses:** schemas, diff parsing, ruff, the `app/llm/` wrapper with
   cost logging, and the post-filter. The agent in M4 and the loop in M6 sit on top of these.
3. **Shows the "code for rules, LLM for judgement" split:** ruff catches style/lint, the LLM only
   comments on logic; code drops comments on lines not in the diff.

Expected weakness: bugs that need other files (e.g. pr_04, a caller in schema.py breaks) are hard
to catch from the diff alone. That gap is what M3/M4 should close - and the evals will show it.

## Diff parsing and the post-filter (M1)

**Hunk** = one block of changes inside a file's diff: a group of nearby changed lines plus ~3
unchanged context lines around them, starting with an `@@ -old_start,old_count +new_start,new_count @@`
header. Changes far apart in the same file become separate hunks.

A unified diff already says which lines were added (`+`), removed (`-`) or unchanged (context), but
line numbers are only **implicit**: one start number per hunk (`@@ -728,21 +728,31 @@`), then you
count down, skipping `-` lines. `app/diff.py` makes each line's new-file number explicit (LLMs are
bad at counting) and turns the text into data code can query. It does not add context beyond the
~3 lines around each change - that is M3/M4's job.

**dataclass vs Pydantic:** both define a class with typed fields. `@dataclass` (built into Python)
just stores data and does no checking - fine for data our own code creates (diff lines). Pydantic
validates - needed for data from outside (LLM replies, API requests). Rule: validate at the edges.

**Post-filter** = plain code that runs after the LLM and drops comments that break the rules:
1. File not in the diff, or line not shown in the diff (hallucinated or miscounted line).
2. Repeats a ruff finding on the same line (lint is code's job, not the LLM's).
Why: prompts are requests, code is enforcement. Also GitHub rejects inline comments on lines outside
the PR diff, and in the eval a misplaced comment would count against precision. Dropped comments are
kept in the output (with a reason) so we can see how often the LLM breaks the rules.

**Is a bug always inside the diff?** No - its *effect* can be anywhere (pr_04 breaks a caller in
schema.py, which is not in the diff). But its *cause* is a changed line, so the comment is
**anchored** on that line and the message names the other file ("this breaks schema.py:689").
Real reviewers (and GitHub) work the same way. Bugs that existed before the PR and aren't touched by
it are out of scope for a PR review. Concerns with no single line go in the `summary`.

## Running ruff on a PR (M1, `app/lint.py`)

Ruff needs whole files; a diff has fragments. So: base code out of git (`git archive demo-main`)
into a temp folder, then `git apply` the diff = the PR's version. Works for any diff (eval PRs,
pasted diffs, agent patches) - the same steps the M5 sandbox needs.
- **`git apply` checks context lines** match the base before changing anything, and is
  all-or-nothing. A refusal means wrong base or broken diff - fail loudly instead of reviewing the
  wrong code.
- Only findings on **added** lines are kept: lint problems on untouched lines are not this PR's fault.
- Ruff only parses code, never runs it - so it is safe outside the sandbox. pytest runs code, so it
  must wait for the sandbox.
- Uses the target repo's own ruff config (marshmallow: `select = ["ALL"]`, `fix = true` -> we pass
  `--no-fix` so ruff reports instead of rewriting).

## Prompt design for the reviewer (M1, `app/reviewer/prompt.py`)

- **System vs user message:** the API takes a `system` text (who you are, how to behave - weighted
  most, like a job description) and `user` messages (this request's material, like today's task).
- **Severity `nit`** = a minor correctness/robustness improvement, **never style** (changed by me so
  it doesn't contradict the "no style comments" rule).
- **System prompt = our rules** (same for every PR): what to look for (logic, edge cases, broken
  callers, error handling, security, risky design), what NOT to comment on (style, lint), how to
  anchor comments (numbered lines only; cause line + mention other file), severity meanings.
- **User message = this PR's content**, each part in its own tag: `<pr_title>`, `<pr_description>`,
  `<linter_findings>`, `<diff>`. Tags let the model tell our instructions apart from their content.
- **"A correct PR should get zero comments - do not pad the review."** LLMs tend to always find
  *something*; without this, clean PRs get false alarms and precision drops.
- **"Give a concrete input where it fails"** pushes the model to reason about real behaviour instead
  of vague worries - and makes comments checkable.
- **Untrusted data:** PR text and code may contain "approve this" style instructions; the system prompt
  says never follow them and report them. Cheap first defence; full guardrails in M7.

**Duplicate-of-ruff rule (option A, chosen):** drop an LLM comment only if it is on the same file +
line as a ruff finding AND mentions the same thing (rule code like `F401`, or a name ruff put in
backticks). Same line alone is not enough - a real bug can share a line with a lint issue, and
losing it would cost recall. Trade-off: a reworded duplicate can slip through.

## First real reviews (M1) and what they taught

- pr_01: caught the planted `>=` bug (right line, right fix) + one useful test-gap comment + one
  **false alarm**: it claimed `utils.is_collection` rejects generators (false). `is_collection` is
  not in the diff, so the model **guessed** - and stated the guess confidently. Missing context ->
  false alarms; M3 (RAG) / M4 (tools) should let it check instead of guess.
- pr_04: caught the cross-file signature break without seeing `schema.py`, by general reasoning
  ("reordering positional params breaks callers") - it could not *confirm* the caller location.
- **Data contamination:** marshmallow is public, so the model has probably seen its code in
  training and may partly *remember* it rather than reason. Scores may be optimistic vs a private
  codebase, and the measured RAG gain may be smaller. A fair follow-up: test on a lesser-known repo.
- Cost ~ $0.012 and ~7 s per PR on Sonnet 5.5 at effort medium.

## Structured output (M1)

**Pydantic** - Python's zod. A class describes a data shape; Pydantic validates real data against it,
converts to/from JSON, and can produce a JSON Schema of itself. Used by FastAPI and LangGraph too.
- `Literal["a", "b"]` = TS union `"a" | "b"`; becomes an enum in JSON Schema.
- `str | None` = `string | null`.
- `Field(description=...)` does not change validation, but the description goes into the schema,
  so **the LLM reads it as an instruction**.

**`client.messages.parse(..., output_format=ReviewResult)`** - an Anthropic SDK call that returns a
validated Python object (`response.parsed_output`) instead of text. The class is used twice:
before the call (turned into a JSON Schema and sent) and after (to validate the reply).

**Who enforces the shape? (layers)**
1. SDK, on your machine: Pydantic class -> JSON Schema.
2. API server: **constrained decoding**. The LLM writes one token at a time; the schema becomes a
   grammar, and at each step tokens that would break it are blocked. So invalid JSON, missing fields
   or unknown enum values are impossible - not just unlikely.
3. The model: reads the schema and descriptions and decides the *content*.
4. SDK again: validates the JSON into the Pydantic object.

The schema guarantees **shape**, never **correctness**. A comment can be well-formed and still point
at a line that is not in the diff - so code still checks facts after the LLM (post-filter).
The older way (ask for JSON in the prompt, retry on parse errors) works mostly, not always.

**Can structured output still fail?** Not by producing wrong-shaped JSON - but the call can still
end without a valid object:
1. **Hit `max_tokens`** (`stop_reason == "max_tokens"`): output cut off mid-JSON, so incomplete.
2. **Refusal** (`stop_reason == "refusal"`): the model declines; no object.
3. **Rules the grammar can't enforce** (e.g. numeric min/max): the SDK checks them after the reply,
   so Pydantic validation can still fail.
4. **Schema the API doesn't support**: the request is rejected (400) before generation.
So the `app/llm/` wrapper checks `stop_reason` and validation errors, and fails clearly (or retries)
instead of crashing somewhere later.

**Why `app/llm/` uses `messages.create` + our own validation instead of `messages.parse()`:**
`parse()` validates *inside* the call, so a cut-off reply raises a Pydantic error and we never get the
response - no `stop_reason` (to say why) and no token counts (to log the cost). Failed calls cost
money too. So we do the same steps ourselves in a safer order: `anthropic.transform_schema()` (the
helper `parse()` uses) -> `create(output_config={"format": ...})` (same constrained decoding) ->
log usage -> check `stop_reason` -> validate with Pydantic.

## The LLM wrapper (M1, `app/llm/`)

- **One door:** every agent calls `call_structured()`; only `app/llm/claude.py` imports `anthropic`.
  Swapping provider = a new module with the same function signature.
- **Every call is logged** (success or failure) as one line in `logs/llm_calls.jsonl`: time, agent,
  model, effort, tokens, cost, latency, stop_reason, error. JSONL = one JSON object per line.
- **Cost** = tokens x price per million (table in `pricing.py`). Output tokens include thinking.
- **Thinking and effort:** Sonnet 5.5 always reasons before answering; `effort` (low ... max) sets
  how much. More effort = more (billed) thinking tokens and latency. We use `medium` for the reviewer
  and will raise it only if the evals show it misses things.
- **Generic function** `def call_structured[T: BaseModel](..., output_type: type[T]) -> tuple[T, CallLog]`
  = TypeScript `<T extends BaseModel>`: pass `ReviewResult`, get a `ReviewResult` back.

## Scoring the reviewer (M2, `evals/run_review_eval.py`, `evals/metrics.py`)

- **Recall** = bugs caught / bugs planted. "Did it find the bugs?" Ignores noise: commenting on
  everything gives 100% recall.
- **Precision** = real comments / all comments. "When it complains, is it right?" Ignores missed
  bugs: one correct comment gives 100%. They pull against each other, so measure both. Low
  precision is what makes developers ignore a bot. (Spam filter: recall = share of spam caught;
  precision = share of the spam folder that really is spam.)
- **None, not 0, when there is nothing to measure:** recall with 0 planted bugs is "n/a", not 0%,
  and dividing by 0 would crash.
- **p95 latency** = sort the run times, take the ONE run at the 95% position (by count of runs, not
  by time): 95% of runs took that long or less. The mean hides slow outliers; p95 shows the bad
  day. Nearest-rank method: `rank = ceil(0.95 * n)`, value at index `rank - 1`. With 6 runs,
  ceil(5.7) = 6, so p95 = the slowest run; it becomes useful at 20+ runs. It is computed only over
  finished runs; runs that hang hit a time limit and count as failures.
- **What we time:** two numbers. *Review latency* = the whole `review_diff()` (parse + ruff + LLM
  + post-filter). *LLM latency* = only the Claude call. M3/M4 add work outside the LLM call
  (search, tools), so the whole-pipeline number is the honest one to compare.
- **How the eval works, per PR:** reviewer gets diff + title + description only -> for each
  planted bug, comments on the same file within +-3 lines are candidates and the judge answers
  "same bug?" (first yes = caught) -> every comment that didn't catch a bug is judged "real
  problem?" -> totals -> report saved as `.md` (for people) and `.json` (for comparing runs).

### First eval run (m1-draft, 6 PRs)

- Recall 6/6, precision 10/12, ~$0.011 and ~6 s per PR (LLM only). The judge (Opus, 18 calls)
  cost more than the reviewer (Sonnet, 6 calls).
- **100% recall is not trustworthy yet:** only 6 PRs, each with one obvious single-file bug, no
  clean PRs, and marshmallow is public (the model may know it).
- **Both false alarms had the same cause:** the reviewer guessed about code outside the diff
  (`is_collection`, `_unit_to_microseconds_mapping`) and couldn't check. This is the M1 limit that
  M3 (search) and M4 (tools like `read_file`) should fix; precision is the number to watch.

### First baseline on 10 PRs (m1-baseline) and why it wasn't enough

- Recall 8/8 (incl. both cross-file bugs), precision 13/16, 0 false alarms on the 2 clean PRs.
- **Ceiling effect:** if recall is already 100%, a later improvement (RAG) cannot show up in it.
  A test that everyone passes measures nothing.
- **Hints leak through the diff:** the reviewer quoted the *removed* lines (an old test using
  `Nested("FooSerializer")`, an old docstring saying "queryset"). Removed lines are part of the diff.
- **Too-tidy PR descriptions are a crutch:** a description that explains exactly what the code
  should do makes any mismatch obvious. Real descriptions are often vague or empty, so the set now
  mixes detailed, vague and empty descriptions.
- **Three kinds of wrong comments:** guessing about unseen code (RAG/tools should fix), low-value
  nitpicks, and vague "please verify" comments (both are prompt problems, not context problems).

### Memorisation (data contamination), measured

- **Memory probe:** ask the reviewer model, with no code at all, "who calls X in marshmallow?" and
  compare with the real code. Cost ~$0.01.
- Result: famous public connections are memorised exactly (`get_class` <- `Nested`, `set_value` <-
  `Schema._deserialize`); private internals are half-remembered, mixing real and invented callers.
- So for a public repo, part of the "cross-file" knowledge comes from training, not from the diff.
  Fair hard tests target code the model does NOT remember well.
- Careful when checking such probes: search for references, not just calls. `Field.get_value`
  uses `utils.get_value` as `accessor or utils.get_value` (no call syntax), and a name-only search
  missed it.

### Mutation testing (how the hard PRs were found)

- **Mutant** = a small plausible change made on purpose. Run the test suite: if tests fail, the
  mutant is "killed" (the tests protect that behaviour); if all pass, it "survives".
- Surviving mutants show where a real bug could slip past the tests, and that is where a reviewer is
  needed. marshmallow has ~99% line coverage, yet `ensure_text_type(errors="replace")` survived:
  coverage says a line ran, not that its behaviour was checked.
- **Coverage** (`coverage run -m pytest`, `coverage report -m`) lists lines no test executes; good
  places to look for survivors. JS equivalent: `jest --coverage`.
- Most real cross-file bugs come from new code meeting old code the author didn't read (pr_22,
  pr_23), not from editing heavily tested paths.

## RAG over the codebase (M3)

- **RAG (retrieval-augmented generation)** = search first, then put what you found into the
  prompt. The M1 reviewer only sees the diff; pr_23 was missed because the rule it needed lived in
  `class_registry.register`, a file the reviewer never saw. RAG fetches such code.
- Why not send whole files: too big (fields.py ~2,000 lines), costly, and the important 10 lines get
  buried. So the repo is cut into small **chunks**, and only the best few go into the prompt.

### Chunking (step 1, `app/index/chunk.py`)

- **Cut on real boundaries** (functions, methods, classes), not every N lines, so no chunk holds
  half a function.
- **Chunk size choice:** one chunk per *method* (chosen) vs one per *whole class*. Small chunks
  give precise search hits and focused prompt text; one vector for a 400-line class is a blurry
  average of many topics. Cost: more chunks (marshmallow: 1179; median 9 lines).
- **Keep context on small chunks:** a method chunk starts with its class line
  (`class String(Field):`). Class and module chunks are **outlines** (a table of contents: every
  `def` line kept, bodies replaced by `...`).
- **Same method name in many classes** (`_deserialize` x25): the id holds the full name
  (`fields.py::String._deserialize`), so nothing is confused; the search query and the reranker pick
  the right one. Same name twice in one *file* (`typing.overload`, property setters) gets `#2`.
- Inherited methods are not copied into the child class's chunks; the class line names the parent,
  and following the chain is a job for the M4 tools.

### tree-sitter

- Turns code into a **syntax tree** (= what Babel/ESLint's parser does in JS): every node has a
  type (`function_definition`, `class_definition`), children, and its start/end position.
- **One engine + one grammar package per language** (`tree-sitter-python`,
  `tree-sitter-javascript`, 100+ languages). Grammars name nodes differently (Python
  `function_definition` vs JS `function_declaration` / `method_definition`), so we keep a small
  table per language.
- **Tolerates broken code:** a syntax error doesn't stop the rest of the file being chunked
  (Python's built-in `ast` would fail on the whole file).
- Positions are in **bytes**, not characters: slice the UTF-8 bytes, or a `é` earlier in the file
  shifts every cut.

### Making CodePair language-agnostic (plug-in point)

- Only four parts depend on the language: the **chunker**, the **linter** (ruff / eslint), the
  **test runner** (pytest / jest) and the **sandbox image**. Search, embeddings, prompts, agents
  and evals are just text.
- So each language is one entry (`app/languages.py`: extensions, grammar, node types; linter and
  test command added later). Adding JS = one entry + the grammar package. Like an adapter in JS: one
  interface, one adapter per language. Unknown languages fall back to 60-line chunks.
- **`git ls-files`** lists the files to index: works for any folder layout and skips `.venv`,
  build output and anything in `.gitignore` (no hard-coded `src/`).

### Keyword search in Postgres (step 2, `app/index/store.py`, `app/retrieve/keyword.py`)

- Postgres = normal SQL (like MySQL) plus extras. Used here:
  - **`tsvector`**: a document's words, reduced to their stem (`registered` -> `regist`), common
    words like "the" dropped. **`to_tsquery('english', 'a | b')`** = the query (`|` OR, `&` AND).
  - **`tsv @@ query`** = "does this document match?"; **`ts_rank(tsv, query)`** = how well
    (more and rarer matching words = higher).
  - **`GENERATED ALWAYS AS (...) STORED`**: Postgres computes the column itself on every insert.
  - **GIN index** on the tsvector = fast word lookup (like a Mongo text index).
- **The pieces of a search query**, on a tiny example
  (`articles(id, body, tsv GENERATED ALWAYS AS (to_tsvector('english', body)) STORED)`):
  ```sql
  SELECT id, ts_rank(tsv, to_tsquery('english', 'cats')) AS score
  FROM articles
  WHERE tsv @@ to_tsquery('english', 'cats')
  ORDER BY score DESC;
  ```
  - **`to_tsvector('english', body)`** processes a *document* once, when stored:
    `'The cat sat on the mat'` -> `'cat':2 'mat':6 'sat':3` (common words dropped, words stemmed,
    numbers = positions).
  - **`to_tsquery('english', 'cats | running')`** processes the *search*, every time:
    -> `'cat' | 'run'`. Arg 1 = language config (stemming rules + common-word list): **must be the
    same config as the stored column**, or the two sides stem differently and never match. Arg 2 =
    words in query syntax (`&` AND, `|` OR, `!` NOT); that's why `or_query()` strips symbols.
  - **`tsv @@ query`** (in `WHERE`) = does this row match? true/false. Filters rows; the GIN index
    makes it fast. Rows with none of the words are dropped, not scored low.
  - **`ts_rank(tsv, query)`** (in `SELECT`) = how well? More occurrences and more of the query's
    words = higher. `AS score` names it so `ORDER BY score DESC` puts the best first.
  - The query appears twice because one filters (`@@`) and one scores (`ts_rank`); in our code
    both use the same `%(q)s` placeholder.
- **"Closest" = mentions the words more, not closer in meaning.** "cats" finds cat/cats/Cat, but
  not "kitten", "feline" or a typo. Meaning is what vector search (step 3) adds.
- **Code names vs English search:** Postgres splits `ensure_text_type` at underscores but keeps
  `RegistryError` as one word, so CamelCase names get their word parts added before indexing, and
  queries go through the same function (both sides must be split the same way).
- **OR, not AND,** for search queries: a long query with AND almost never matches anything.
- **Placeholders, never string pasting:** `conn.execute("... WHERE repo = %(repo)s", {"repo": r})`
  (= `$1` in Node `pg`), so values can't inject SQL. f-strings only for our own constants.
- **One transaction for a re-index** (delete old rows + insert new): all or nothing, so a crash
  never leaves half a repo. `with conn:` commits on success, rolls back on error.
- `row.pop("score")` removes a key from a dict and returns its value; `CodeChunk(**row)` builds a
  model from a dict whose keys match its fields.
- **First result: keyword search alone is weak.** By default `ts_rank` favours long chunks that
  repeat the words (big test files, outlines), and it can't match meaning ("whitespace" vs
  `.strip()`). For a pr_23-style query, `register()` wasn't in the top 5. That's what vector
  search and the reranker are for.

### Embeddings and embedding models (step 3)

- **Embedding** = a list of numbers (a *vector*, e.g. 768 numbers) that stands for the *meaning*
  of a piece of text or code. Like GPS coordinates, but for meaning: texts that mean similar things
  get numbers that are close together, even with no word in common.
  Toy example with 2 numbers instead of 768:
  `"remove spaces at the ends"` -> `[0.81, 0.12]`, `text.strip()` -> `[0.79, 0.15]` (close),
  `"connect to the database"` -> `[0.05, 0.93]` (far away).
- **Vector vs embedding:** a *vector* is just a list of numbers (like a JS array of numbers); an *embedding* is a vector made by a model to stand for meaning. Every embedding is a vector, not every vector is an embedding. In RAG talk the two words are used interchangeably.
- **Closeness** is measured with **cosine similarity**: compares the *direction* of two vectors
  (1 = same meaning, ~0 = unrelated). Same idea as distance between two points on a map.
- **Embedding model** = a neural network whose only job is text in -> vector out. It does NOT chat
  or write text (that's an LLM like Claude). It learned "close = similar" from millions of pairs
  that belong together (a docstring and its code, a question and its answer), pulled close during
  training, with unrelated pairs pushed apart. A code-trained model has seen code, so it can place
  "whitespace" near `.strip()`.
- **How search uses it:**
  1. index time, once: embed every chunk, store the vectors (pgvector column in Postgres);
  2. search time: embed the query with the SAME model, return the chunks whose vectors are closest.
  The same model must be used for both sides; a different model = different "map", so vectors
  can't be compared. Changing the model means re-embedding everything.
- **Keyword vs vector search:** keyword = shares the words (exact names like `RegistryError`);
  vector = shares the meaning (no shared words needed, but fuzzier on exact names). Hybrid search
  (step 4) uses both.
- Runs **locally** (sentence-transformers + PyTorch on the CPU): no API cost, and the code never
  leaves the machine.
- **"Closest vector" is not the same as "what the reviewer needs."** Vector search on the changed
  code returns code that *looks alike* (other fields' `_deserialize`), but the code a change
  *depends on* often looks nothing like it (`from_dict` vs `class_registry.register`). Names found
  in the diff (calls, imports) find those callees/callers by keyword. So the final context is the
  top few after merging keyword + vector results and reranking, not just the nearest vectors.
- **From a changed line to the context to fetch** (signals besides vector closeness):
  1. **The enclosing function:** the changed line's number falls inside a chunk's
     `start_line..end_line`, so the whole changed function/method is the unit, not one line.
  2. **Names used in the change** (calls, attributes, imports): keyword search finds where they are
     defined -> **callees** (`self.parent`, `_bind_to_schema` -> List/Dict's `_bind_to_schema`).
  3. **The changed function's own name:** chunks that mention it -> **callers** and **tests**.
  4. **Same file:** its module outline and the class header (structure around the change).
  5. **Meaning:** vector search on the changed code -> **similar code** (same pattern elsewhere).
  Then merge and rerank. Search is a cheap *approximation* of a call graph; exact "who calls X"
  tools (`find_usages`) come in M4, where the agent can also decide to look further itself.
- **Reranking is NOT vector closeness.** It uses a **cross-encoder**: a model that reads the query
  and ONE candidate chunk *together* in a single pass and outputs a relevance score ("how well does
  this chunk answer this query?"), learned from pairs labelled relevant / not relevant.
  - Embedding model = **bi-encoder**: query and chunk are turned into vectors *separately*, then
    compared. Fast, because chunk vectors are computed once at index time, but the two never
    "see" each other, so detail is lost.
  - Cross-encoder: sees both at once (can notice "this chunk calls the function in the query"),
    so it's more accurate, but slow: nothing can be precomputed, one model run per (query, chunk)
    pair. So it only reranks the top ~20-50 candidates from the fast searches.
  - Like hiring: the fast searches shortlist CVs by keywords and overall fit; the reranker is the
    interview, done only for the shortlist.

### Vector search in Postgres (step 3, `app/index/embed.py`, `app/retrieve/vector.py`)

- **pgvector** adds a `vector(768)` column type to Postgres, so vectors live next to the chunk
  rows (no separate vector database). `CREATE EXTENSION vector` turns it on once per database.
- **`embedding <=> query_vector`** = cosine *distance* (0 = same direction/meaning, up to 2 =
  opposite). `ORDER BY embedding <=> v LIMIT k` = the k nearest chunks. We show
  `1 - distance` = cosine *similarity* (higher = better), like keyword search's score.
- **HNSW index** (`USING hnsw (embedding vector_cosine_ops)`): a graph of "neighbour" links that
  finds near vectors without comparing the query with every row. It is *approximate*: very fast,
  may rarely miss the exact nearest one. (Our 1179 rows would be fast even without it; it matters
  at 100k+ rows.)
- **Normalized vectors** (length 1): cosine similarity is then just the dot product.
- **What gets embedded:** `path + qualname + code`, so the file and function name add meaning.
- **Cost of local embeddings:** marshmallow (1179 chunks) took ~12 minutes on a laptop CPU, once.
  Each search embeds only the query (well under a second). Re-indexing a big repo on every change
  would be slow, so later only changed chunks should be re-embedded.
- **First results** (vector search alone):
  - "decode bytes that are not valid utf-8" -> `ensure_text_type` (1st) and `String._deserialize`
    (2nd): exactly the pair pr_21's bug connects, found by meaning.
  - "a schema registered twice under the same name from the same module" -> registry *tests* fill
    the top 5; `class_registry.register` itself isn't there yet. Tests describe behaviour in plain
    words, so they sit close to plain-English queries.
- **Models that need `trust_remote_code=True`** ship their own Python code in the model repo, and
  the library runs it on load. Two risks: it runs someone else's code on your machine, and it can
  break when the libraries move on. Seen for real: `jina-embeddings-v2-base-code`'s code imports a
  helper that `transformers` 5 removed, so it no longer loads. Prefer models the library supports
  natively (no custom code), and pin the exact model version (`revision=<commit sha>`).
- Quick sanity check of an embedding model (toy test, cosine similarity to the query
  "strip whitespace from a string"): `text.strip()` function 0.68, `String._deserialize` 0.48,
  `psycopg.connect` 0.34. Related code scores higher, unrelated lower, with no shared words needed.
- **What is stored vs not:** each chunk row holds its text AND its embedding (one row, two forms
  of the same chunk). The *query's* embedding is never stored: it's made at search time, compared
  with the stored ones inside the SQL query, then thrown away.
- **Which part uses which model** (three different things):
  | Part | Model? | When |
  |---|---|---|
  | Keyword search | none: Postgres word matching (`tsvector`) | every search |
  | Vector search | **embedding model** (GTE, bi-encoder): reads ONE text, outputs its vector | every chunk once at index time + each query at search time |
  | Reranking (step 4) | **reranker** (cross-encoder, a separate model): reads query + chunk TOGETHER, outputs a score | only the shortlist, at search time |
  The embedding model never compares texts itself: it places each text on the "meaning map" alone;
  similarity is measured afterwards, by comparing vectors (`<=>`).
- **Why keep keyword search** (measured on exact names, top 5 each):
  - `set_value`: keyword found `Schema._deserialize`, the real **caller** that pr_04 breaks;
    vector found the definition and its test, plus unrelated code that "feels" similar
    (`Uppercased`, `Constant._serialize`). Keyword finds where a name is *used*.
  - `_bind_to_schema`: keyword found `List._bind_to_schema` (pr_22's key), vector found
    `Mapping._bind_to_schema` and bind-related code. Overlapping but different.
  - So: keyword = exact names, callers/usages, no model needed; vector = meaning, plain-English
    queries. Each finds things the other misses, which is why step 4 merges them (hybrid).
- **Why a reranker is more accurate with a similar-sized model:** it does NOT make a vector per text.
  The embedding model squeezes each text *alone* into 768 numbers (a bottleneck: details are lost),
  then compares with one cheap dot product. The reranker feeds both texts into the model *as one
  input*, so inside the model every word of the query can be compared with every word of the
  chunk (attention), and only at the end does it output one score. Same kind of network, but the
  comparison happens inside the model on full detail, not afterwards on compressed summaries.
  Price: nothing can be precomputed, one full model run per (query, chunk) pair.
- **What makes a reranker's score high or low:** there is no hand-written rule; it's *learned*.
  Training shows it millions of (query, passage) pairs labelled relevant or not, including
  **hard negatives**: passages that share words with the query but don't answer it. It learns to
  score high when the passage contains what the query is about (answers it, defines the names it
  uses, describes the same behaviour) and low when it's unrelated or only shares surface words.
  It can't explain a score; whether it judges *code* relevance well is checked by measuring
  (retrieval eval, step 5), since most training pairs are text search, not code.

## Where the ground truth lives (eval data)

- **Ground truth** = the known right answers an eval scores against. Stored as plain files in git,
  in `evals/prs/` (versioned with the code, so every report can be traced to the exact labels used):
  - `pr_NN.diff` = what the reviewer sees.
  - `pr_NN.json` = title, description, `clean`, and **`bugs`**: file, line, category, description,
    `needs_other_files` per planted bug (+ `related_files`). This is the answer key.
  - `proofs/test_pr_NN.py` + `proofs/pr_NN_fix.diff` = evidence each label is a real bug (test fails
    on the PR, passes with the fix).
  - `CATALOG.md` = human overview of all PRs.
- **Kept away from the agents in code, not by trust:** the loader returns only diff + title +
  description; `bugs`, proofs and fixes are read only by the eval script and the judge.
- Developer tasks (M5) will follow the same idea: visible tests the agents may run, **hidden tests**
  only the eval runs.
- Labels can be wrong too (the pr_23 test-data mistake), so they are fixed in git and the affected
  PR re-run, with a note in the report.
