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
- **In-place methods return `None`:** `xs.append(x)`, `xs.sort()`, `d.update(...)` change the
  object and return `None`, so `xs = xs.append(x)` replaces the list with `None` (the next
  `.append` then crashes). Call them on their own line. Functions that build something new
  (`sorted(xs)`, `s.upper()`) return the new value.
- **Return the condition directly** (ruff SIM103): `return a >= b or c` instead of
  `if a >= b or c: return True` / `return False`. A comparison already is `True`/`False`.
- **Shadowing (ruff F811):** a local variable with the same name as an import (`cost_usd = 0`
  after `from ... import cost_usd`) hides the import from that line on. Harmless only by luck;
  delete unused imports, or pick another variable name. **`x += 1`** = `x = x + 1`.
- **`dataclasses.replace(obj)`** returns a COPY of a dataclass (optionally with some fields
  changed: `replace(log, agent="x")`). Change the copy, and the original stays as it was.
- **Two context managers in one `with`:** `with tempfile.TemporaryDirectory() as tmp, connect() as
  conn:` opens both, and closes both at the end (temp folder deleted, connection closed), even on
  errors.
- **`argparse` flag:** `add_argument("--agent", action="store_true")` = `args.agent` is `True` if
  `--agent` is typed, else `False` (a switch, no value after it).
- **`time.monotonic()`** = a clock that only moves forward (not changed by the system clock), for
  measuring elapsed time: `time.monotonic() - started` = seconds since `started`.
- **Keep `try` small:** wrap only the line that can raise, so a different bug with the same error
  type elsewhere isn't silently swallowed. `continue` = skip to the next loop item.
- **`@dataclass(frozen=True)`** = a class that is just named fields, read-only after creation
  (like a plain object you `Object.freeze`). Pydantic models are for data that needs validation.
- **`@cache`** (functools) remembers a function's result per argument: build something once, reuse it.
- **`Counter`** counts things: `Counter(c.kind for c in chunks)` -> `{"method": 692, ...}`.
- **Naming:** `snake_case` for functions/variables, `PascalCase` for classes, `UPPER_CASE` for
  constants (PEP 8, the community style; ruff can check it). A **leading underscore**
  (`_python_grammar`) = "private to this module, don't import it from outside": a convention
  only, Python doesn't block it (like a non-exported function in a JS module, but by habit).

## Docker

Postgres and Redis could be installed locally. Docker is used for three reasons:
1. Convenience - one `docker compose up -d`, same versions for everyone, easy to wipe.
2. **The sandbox (essential)** - agent-written code runs in a throwaway container with no network
   (`--network none`), CPU/memory/time limits. A local install cannot give that isolation.
3. Deploy - the same compose file runs on EC2.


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
- marshmallow is public, so part of this may be memory rather than reasoning (see "Memorisation
  (data contamination), measured" below).
- Cost ~ $0.012 and ~7 s per PR on Sonnet 5.5 at effort medium.

## Structured output (M1)

**Pydantic** - like a TypeScript interface that is also checked at runtime. A class describes a data shape; Pydantic validates real data against it,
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
- **How the eval works, per PR** (plain Python, not an agent; the judge is one LLM call per
  question, with no codebase access): reviewer gets diff + title + description only -> for each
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
- So for a public repo, part of the "cross-file" knowledge comes from training, not from the diff:
  scores are optimistic vs a private codebase, and the measured RAG gain will look smaller. Fair
  hard tests target code the model does NOT remember well; a fair follow-up is a lesser-known repo.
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
- **The parts and which model each uses:**
  | Part | Model? | When |
  |---|---|---|
  | Keyword search | none: Postgres word matching (`tsvector`) | every search |
  | Vector search | **embedding model** (GTE, a bi-encoder): reads ONE text, outputs its vector | every chunk once at index time + each query at search time |
  | Reranking (step 4) | **reranker** (a cross-encoder, a separate model): reads query + chunk TOGETHER, outputs a score | only the shortlist, at search time |
  | Reviewing | Claude | once per review, with the diff + top ~5 chunks |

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

- Postgres = normal SQL (like MySQL) plus extras. A tiny example with every piece:
  ```sql
  CREATE TABLE articles (
    id int, body text,
    tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', body)) STORED
  );
  CREATE INDEX ON articles USING GIN (tsv);

  SELECT id, ts_rank(tsv, to_tsquery('english', 'cats')) AS score
  FROM articles
  WHERE tsv @@ to_tsquery('english', 'cats')
  ORDER BY score DESC;
  ```
  - **`to_tsvector('english', body)`** turns a *document* into its word list (a `tsvector`), once,
    when stored: `'The cat sat on the mat'` -> `'cat':2 'mat':6 'sat':3` (common words dropped,
    words reduced to their stem, numbers = positions).
  - **`GENERATED ALWAYS AS (...) STORED`**: Postgres fills that column itself on every insert.
  - **GIN index** on it = fast word lookup (like a Mongo text index). It is an **inverted
    index**: the rows store chunk -> words, the GIN index stores the flip, word -> list of chunk
    ids (like the index at the back of a book). A search for `regist | valu` reads two lists
    and combines them, instead of opening every row. `ts_rank` then scores only those matches.
    Postgres builds it and keeps it in sync on every insert/update/delete by itself; we only
    wrote `CREATE INDEX` once. Cost: extra disk space and slightly slower writes, in exchange
    for fast reads (true of every database index).
  - **`to_tsquery('english', 'cats | running')`** turns the *search* into a query, every time:
    -> `'cat' | 'run'`. Arg 1 = language config (stemming rules + common-word list): **must be the
    same as the stored column's**, or the two sides stem differently and never match. Arg 2 =
    words in query syntax (`&` AND, `|` OR, `!` NOT); that's why `or_query()` strips symbols.
  - **`tsv @@ query`** (in `WHERE`) = does this row match? true/false. Rows with none of the words
    are dropped, not scored low.
  - **`ts_rank(tsv, query)`** (in `SELECT`) = how well? More occurrences and more of the query's
    words = higher. `AS score` names it for `ORDER BY score DESC`.
  - **How `ts_rank` scores, exactly:** it looks only inside the one chunk's `tsv` (which stores
    each word with its positions, e.g. `'valu':2,7`), so a word matched 3 times counts more than
    once, with diminishing returns. It does **not** know how rare a word is across the repo
    (no IDF): matching `self` counts as much as matching `registry`. And we call it with no length
    normalization (the default), so long chunks that repeat words win: why keyword alone ranked
    big tests and outlines high. Search engines' **BM25** (Elasticsearch) fixes both: rare words
    weigh more, long documents are penalised. We didn't switch: hybrid + RRF + reranker cover it.
  - Our query: the changed block's words, de-duplicated, OR-ed into one tsquery
    (`rate | get | code | upper`). GIN gives the chunks containing any of them, `ts_rank` scores
    each, top 20 go to RRF.
  - The query appears twice because one filters and one scores; in our code both use the same
    `%(q)s` placeholder.
- **"Closest" = mentions the words more, not closer in meaning.** "cats" finds cat/cats/Cat, but
  not "kitten", "feline" or a typo.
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
  `.strip()`). For a pr_23-style query, `register()` wasn't in the top 5.

### Embeddings and embedding models (step 3)

- **Embedding** = a list of numbers (e.g. 768) that stands for the *meaning* of a piece of text or
  code. Like GPS coordinates, but for meaning: texts that mean similar things get numbers that are
  close together, even with no word in common. Toy example with 2 numbers instead of 768:
  `"remove spaces at the ends"` -> `[0.81, 0.12]`, `text.strip()` -> `[0.79, 0.15]` (close),
  `"connect to the database"` -> `[0.05, 0.93]` (far away).
- **Vector vs embedding:** a *vector* is any list of numbers (like a JS array of numbers); an
  *embedding* is a vector made by a model to stand for meaning. In RAG talk the words are used
  interchangeably.
- **Closeness** = **cosine similarity**: compares the *direction* of two vectors (1 = same meaning,
  ~0 = unrelated).
- **Embedding model** = a neural network whose only job is text in -> vector out. It does NOT chat
  or write text (that's an LLM like Claude), and it never compares texts itself: it places each
  text on the "meaning map" *alone*; similarity is measured afterwards by comparing vectors. It
  learned "close = similar" from millions of pairs that belong together (a docstring and its code,
  a question and its answer), pulled close during training, with unrelated pairs pushed apart.
- **How search uses it:** at index time, once, embed every chunk and store the vectors; at search
  time, embed the query with the SAME model and return the closest chunks. A different model =
  a different "map", so vectors can't be compared; changing the model means re-embedding everything.
- Runs **locally** (sentence-transformers + PyTorch on the CPU): no API cost, and the code never
  leaves the machine.
- **Models that need `trust_remote_code=True`** ship their own Python code in the model repo, and
  the library runs it on load. Two risks: it runs someone else's code on your machine, and it can
  break when the libraries move on. Seen for real: `jina-embeddings-v2-base-code`'s code imports a
  helper that `transformers` 5 removed, so it no longer loads. Prefer models the library supports
  natively (we use GTE-ModernBERT), and pin the exact model version (`revision=<commit sha>`).

### Vector search in Postgres (step 3, `app/index/embed.py`, `app/retrieve/vector.py`)

- **pgvector** adds a `vector(768)` column type to Postgres, so vectors live next to the chunk
  rows (no separate vector database). `CREATE EXTENSION vector` turns it on once per database.
- **What is stored vs not:** each chunk row holds its text, its word list (`tsv`) AND its embedding.
  The *query's* embedding is never stored: it's made at search time, compared with the stored
  ones inside the SQL query, then thrown away.
- **What gets embedded:** `path + qualname + code`, so the file and function name add meaning.
- **`embedding <=> query_vector`** = cosine *distance* (0 = same direction/meaning, up to 2 =
  opposite). `ORDER BY embedding <=> v LIMIT k` = the k nearest chunks. We show
  `1 - distance` = cosine *similarity* (higher = better), like keyword search's score.
- **Normalized vectors** (length 1): cosine similarity is then just the dot product.
- **HNSW index** (`USING hnsw (embedding vector_cosine_ops)`): a graph of "neighbour" links that
  finds near vectors without comparing the query with every row. *Approximate*: very fast, may
  rarely miss the exact nearest one. (1179 rows would be fast anyway; it matters at 100k+ rows.)
- **Cost of local embeddings:** marshmallow (1179 chunks) took ~12 minutes on a laptop CPU, once.
  Each search embeds only the query (well under a second). Later, only changed chunks should be
  re-embedded instead of the whole repo.
- **First results:**
  - Toy check, similarity to "strip whitespace from a string": a `text.strip()` function 0.68,
    `String._deserialize` 0.48, `psycopg.connect` 0.34.
  - "decode bytes that are not valid utf-8" -> `ensure_text_type` (1st) and `String._deserialize`
    (2nd): exactly the pair pr_21's bug connects, found by meaning.
  - "a schema registered twice under the same name from the same module" -> registry *tests* fill
    the top 5; `class_registry.register` itself isn't there. Tests describe behaviour in plain
    words, so they sit close to plain-English queries.

### Keyword vs vector: why we need both

- **Keyword** = shares the *words*: exact names, and where a name is *used* (callers). No model,
  instant. **Vector** = shares the *meaning*: plain-English queries, related code with different
  names. Fuzzy on exact names, because an embedding squeezes a whole chunk into one "overall
  meaning" and one call inside a long function barely changes it.
- Measured on exact names (top 5 each):
  - `set_value`: keyword found `Schema._deserialize`, the real **caller** that pr_04 breaks;
    vector found the definition and its test, plus unrelated code that "feels" similar
    (`Uppercased`, `Constant._serialize`).
  - `_bind_to_schema`: keyword found `List._bind_to_schema` (pr_22's key), vector found
    `Mapping._bind_to_schema` and bind-related code. Overlapping but different.
- Each finds things the other misses, so step 4 merges them (**hybrid**); step 5 measures whether
  keyword really adds anything.
- **Search vs lookup (step 6):** search *ranks* chunks by how well they match (keyword, vector,
  or both = hybrid), so a test that mentions `register` 5 times can beat the definition. A
  **lookup** is a plain SQL filter with no ranking guesswork: "the chunk whose name is
  `register`" (definition) or "chunks whose code contains the word `register`" (usages). When
  we know the exact name, look it up; when we only have code and want similar *meaning*, search.

### Picking context for a review

- **"Closest vector" is not "what the reviewer needs."** Code a change *depends on* often looks
  nothing like it (`from_dict` vs `class_registry.register`): connected by a call, not by meaning.
- **A query = a search string for what we want to FIND** (not a description of the change).
  In a review it is built from the code by plain rules, never typed by a person. **The queries
  don't need to know there is a bug**: they just fetch the code connected to the change (like
  "go to definition" for a human reviewer); the LLM then spots the bug with that code in view.
- **Signals, from a changed line to the context to fetch:**
  1. **The enclosing function:** the changed line falls inside a chunk's `start_line..end_line`,
     so the whole changed function/method is the unit, not one line. The index holds the code
     *before* the PR, so match with the hunk's **old-side** line numbers (added lines shift the
     new side); a brand-new function isn't in the index, so take its name from the `+` lines.
  2. **Names used in the change** (calls, attributes, imports) -> keyword -> **callees**
     (`self.parent`, `_bind_to_schema` -> List/Dict's `_bind_to_schema`).
  3. **The changed function's own name** -> keyword -> **callers** and **tests**.
  4. **Same file:** its module outline and the class header.
  5. **Meaning:** the changed code -> vector -> **similar code** (same pattern elsewhere).
  Then merge, rerank, keep the top few. Name matching can't tell *how* a name is used (a call vs
  an unrelated variable), so this is a cheap *approximation* of a call graph; exact "who calls X"
  tools (`find_usages`) come in M4.
- **Worked example** (made up): the diff changes `rate = get_rate(code)` to
  `rate = get_rate(code.upper())` inside `apply_discount`, at old line 2 of `cart.py`.
  1. `SELECT id FROM chunks WHERE path = 'cart.py' AND start_line <= 2 AND end_line >= 2`
     -> `cart.py::apply_discount` (the changed chunk).
  2. Names on the changed lines: `rate`, `get_rate`, `code`, `upper` -> drop noise -> `get_rate`.
  3. Queries (as built after step 6's "search vs lookup" fix):
     - `get_rate` (a name the change **uses**) -> SQL lookup on `qualname` -> its definition;
     - `apply_discount` (the changed function's **own name**) -> SQL whole-word match in chunk
       text -> callers, then tests;
     - the changed lines as one text block -> **hybrid**: keyword (all its words OR-ed into one
       full-text query) + vector (the block embedded as one vector), merged with RRF.
  4. Pick within 300 lines, skipping `apply_discount` itself (already in the diff): each query's
     best chunk first ("slots"), then fill -> `get_rate` shows `RATES = {"save10": 0.1}`.
  5. Only now the LLM: lowercase keys + `.upper()` = every lookup misses, discount silently 0.
  Steps 1-4 are plain code; the bug is invisible from the diff alone.
- **Noise names** (step 6, not built yet): built-ins (`upper`, `len`), local variables (`rate`,
  `code`), and - simplest and language-agnostic - **any name the repo doesn't define** (not a
  `qualname` in the `chunks` table: nothing to fetch). Noise only goes into *name* queries; the
  vector query takes the changed code whole (the model reads meaning, words like `upper` included).
  Some noise slips through (a local variable named like a repo function); that only adds junk
  candidates that the top-5 cut / reranker mostly drops. Dropping a NEEDED name is worse (the bug
  becomes uncatchable), so when unsure, keep the name.
- **Where filtering happens:** `tsv` keeps all words of a chunk (Postgres only drops English stop
  words like `the`, `if`, `for`, and stems the rest); Python keywords and built-ins are dropped
  only when building queries from a diff (`identifiers()` + `reserved_words`).
- **Picking within 300 lines ("slots"):** each query's best new chunk goes in first, then leftover
  space is filled from the RRF-merged list. Plain RRF rewards chunks found by many queries, so the
  one chunk only a single query finds (often the needed definition: 1/61) can lose to a noisy chunk
  every query touches (~3/62). Slots guarantee each query a seat; the cost is that a noisy query
  gets a seat too (an extra chunk is cheaper than a missed one).
- **The queries never reach the LLM.** They are search strings for Postgres. The reviewer gets a
  prompt: system prompt (rules) + user message (title, description, ruff findings, numbered diff,
  and the queries' *results* as `<related_code>` blocks).
- Reviews use hybrid without the reranker (up to 12 queries x 2.7 s would be too slow, and it barely
  helped on code queries); the reranker serves the M4 `search_code` tool (one English query at a time).

### Merging two result lists: reciprocal rank fusion (step 4)

- Keyword scores (`ts_rank`, ~0.06) and vector scores (cosine, ~0.7) are on different scales, so
  they can't be added. **RRF ignores the scores and uses only positions**: each chunk gets
  `1 / (60 + rank)` from every list it appears in (rank 1 = top), summed; sort by the total.
- Example: A is #1 in keyword only -> 1/61 = 0.0164. B is #3 in keyword and #2 in vector ->
  1/63 + 1/62 = 0.0320. B wins: **being found by both searches beats being top in one.**
- **60** is a damping constant (from the original paper, and the usual default): it keeps #1 from
  dominating (1/61 vs 1/62 is a small gap), so agreement between lists matters more than position.
- Trade-off: no weights to tune and no score scaling, but it forgets *how much* better #1 was
  than #2.

### Reranking (step 4)

- **Not vector closeness.** A **cross-encoder** reads the query and ONE candidate chunk *together*
  as one input and outputs a relevance score.
  - Embedding model (**bi-encoder**): each text squeezed *alone* into 768 numbers (a bottleneck:
    details are lost), then compared with one cheap dot product. Fast, since chunk vectors are
    precomputed.
  - Reranker: inside the model every word of the query can be compared with every word of the chunk
    (attention), so it can notice "this chunk defines the function the query calls". Same kind of
    network (a transformer), similar size; the difference is *where* the comparison happens: on
    full detail inside the model, not afterwards on compressed summaries.
  - Price: nothing can be precomputed, one full model run per (query, chunk) pair. So it only
    reorders the ~20-50 candidates from the fast searches. Like hiring: the searches shortlist CVs,
    the reranker is the interview, done only for the shortlist.
- **What makes the score high or low:** no hand-written rule; it's *learned* from millions of
  (query, passage) pairs labelled relevant or not, including **hard negatives** (passages that share
  words with the query but don't answer it). High when the chunk is about what the query is about
  (does it, defines its names, answers it); low when unrelated or only sharing surface words.
- It can't explain a score, and most training pairs are text search, not code, so whether it helps
  is checked by measuring (step 5: hybrid vs hybrid + reranker).
- **Easy vs hard test (measured, marshmallow, 2026-12-01).** "Right chunk + 19 random chunks":
  MiniLM-L6 (web-trained, 22M) put it #1 in 13/14, GTE reranker (code-aware, 149M) 14/14. On the
  real search shortlist (~35 candidates that all look related = hard negatives), both mostly
  matched plain hybrid and only rescued one query (`Pluck` #14 -> #2/#5). GTE was ~9x slower on CPU
  (16 s vs 1.9 s per 20 candidates). Lesson: a toy test only shows a model *works*; whether it's
  *worth it* needs the real candidates, as step 5 measures.
- **What real code tools do (from their public posts, not verified inside):** there is no
  single recipe. Some lean on plain search (grep / keyword), some on embeddings, many add a
  **code graph** (who calls what, from parsing), and agent tools (Claude Code) search step by step
  with grep and file reads instead of a pre-built index. Rerankers are standard in general RAG
  (Cohere, Voyage); for code, structure (exact callers, imports, tests) usually matters more
  than a better relevance score. For us: hybrid is the base, the reranker is optional (step 5
  decides), and exact tools like `find_usages` come in M4.
- **If the reranker rescores every candidate, the merge order doesn't change its result**: the
  reranker throws the first-stage scores away. Merging two lists into one ranked list (e.g.
  reciprocal rank fusion) still matters when (1) the shortlist is cut before reranking, to save CPU
  time, or (2) there is no reranker: "hybrid alone" is its own mode in the step 5 comparison, and a
  fallback if the reranker is too slow.

### Retrieval eval: what the numbers taught (step 5)

- **Recall@5** = share of queries with a right chunk in the top 5. **Mean rank of hits** adds
  *how high* (1.5 = usually first): two modes with equal recall can differ there.
- **Split by query type**, or the average hides the story: keyword was 9/10 on names but 5/10 on
  English; the reranker only helped English. Test the kinds of queries the system will really send.
- **Vector search did well even on names and code** (90%): the embedding model has read a lot of
  code. Keyword missed whenever the words differ (`is_collection` in a code line still lost to
  longer chunks that repeat the words).
- **Hybrid > either alone** (90% vs 67% / 87%): each covers the other's misses (n01 `register`:
  vector missed, keyword found; e02 "decode bytes...": keyword missed, vector found).
- **Small test sets:** 1 query = 3.3 points at n = 30, so 27 vs 28 is noise; only big gaps count.
- **Reading the misses beats staring at the total:** some "misses" are vague queries or narrow
  labels (`super()._bind_to_schema` could mean any parent class), not search failures.

### Building the review context: what the first check taught (step 6)

- **Good search scores didn't carry over.** Hybrid was 10/10 on name queries in step 5, yet as
  planned (hybrid for every query) only 2 of 6 cross-file PRs got their needed chunk. Step 5 asked
  "is it in the top 5?"; step 6 needs "is it the *one* chunk that wins a slot?", and real diffs
  bring noise the hand-written queries didn't have.
- **Three causes, found by reading the misses:** the PR's own test files add fake names
  (`MySchema`); common names (`get`, `load`, `Schema`, 38-382 chunks each) pass the "repo defines
  it" filter; search ranks tests that repeat a name above its definition.
- **Fix = lookups for names** (definition by `qualname`, usages by whole word), hybrid only for
  the changed code: 6/6. Filters alone gave 2-3/6, so the lookups did most of the work.
- **Comments and docstrings are part of a chunk's text**, so they affect every search except the
  definition lookup (`qualname` comes from the syntax tree):
  - keyword + vector: docstrings help English queries (they *describe* the code in words); a
    comment that mentions a name boosts that chunk; an outdated comment misleads;
  - usage lookup: `# see register()` counts as a "usage" (so do strings). Fixable later by
    matching only real code nodes with tree-sitter;
  - query side: changed comment lines feed the changed-code query and the name list.
  - Attack angle (M7): a PR's comments shape the *queries*, so they can steer which code is
    fetched; the fetched code itself comes from the index (the repo before the PR).
- **Overfitting warning:** fixes designed while looking at the same 6 PRs score themselves well.
  Judge them on data they weren't tuned on (the review eval, new PRs).

### Growing the review set without rigging it (before M4)

- **Selection bias:** keeping only PRs the diff-only reviewer misses would make RAG/agents look
  better by construction. So PRs were chosen by fixed rules (cross-file, suite passes, no hints),
  never by running a reviewer.
- **A good test suite kills most planted bugs:** 16 of 19 one-line mutations of marshmallow
  internals were caught by its own tests. Bugs that survive live in **new features** whose new
  code misses an old hidden rule (shallow field copies, `partial=[]` passed to every field...).
- **The overfitting warning came true:** the context picker, tuned on the first 6 cross-file PRs
  (6/6), got the needed chunk for 3 of the 6 new ones (9/12 overall). Exact-name lookups can't
  find a rule like "`Field.__deepcopy__` is shallow" when the diff never names it; that's a job
  for an agent that reasons about what to look up (M4).

### What RAG changed in the review (step 6b)

- **Recall 10/11 -> 11/11**: the only gain is pr_23, the one bug that needs an obscure rule the
  model doesn't remember. The other cross-file bugs were caught from memory even without context.
  So a public repo **hides most of RAG's value**; the gain shows where memory runs out.
- **Context is not free:** ~285 extra lines = ~2.3x cost per PR, and 2 more speculative comments
  (precision 94% -> 88%, maybe noise). More context gives the model more to "wonder about".
- **Measure the parts, then the whole:** the context check (did the needed chunk reach the
  prompt?) showed retrieval worked (6/6) before spending money on the LLM eval; the review eval
  then showed whether the reviewer used it.
- **First-call latency** is model loading, not search: load models once per process.
- **On 22 PRs (one run each), recall tied (14/17 vs 14/17) but on different bugs.** Single LLM
  runs swing by a few items; differences that small are noise. Compare modes over repeated runs,
  or on data where the gap is large.
- **Contamination decides what an eval can show:** a famous public repo lets the model answer
  from memory, so retrieval/agents can't prove their worth there. Use little-known code to
  measure context; use a small subset + cheap judge to keep eval cost sane.

## Agents (M4)

### What the M4 agent is

- M1: one call, sees the diff. M3: one call, sees the diff + related code that *our code* picked.
  M4: **many calls in a loop**, and the model picks what to look up with tools, so it can find
  things no rule would (pr_24's `Field.__deepcopy__` is never named in the diff).
- **Each LLM call asks the same question: "given everything so far, what next?"** The answer is
  tool requests or the final review (`submit_review`).
- **The API has no memory:** each call re-sends the whole conversation. "Memory" is the growing
  `messages` list in the graph state. So cost grows per step (hence step/size limits and
  prompt caching) and a very long loop could outgrow the context window.

### Words: model, agent, node, role

- **The model (LLM):** Claude on Anthropic's servers; reads the conversation, decides the next
  action, remembers nothing between calls.
- **An agent** = model + tools + a loop where the model chooses what to do next. The M1/M3
  reviewer is not one (one call, context chosen by our code); the M4 reviewer is.
- **The `agent` node:** one box in our graph = one model call.
- **"Reviewer" is a role,** set by the system prompt. The M5 developer agent will be the same model
  with another role, other tools and its own graph; M6 connects the two in a parent graph.
- **M3 vs M4:** same index and searches; the difference is who picks the chunks (our code, before
  one call vs the model, on demand through tools).

### How an agent "calls a tool" (tool use)

- **Tools are plain Python functions** (`app/tools/repo.py`). The model never runs code; it only
  *asks* for a call, and our code runs it.
- One round: (1) we send the conversation **plus tool definitions** (name, description, a JSON
  Schema of the arguments); (2) the model replies either with text or with a `tool_use` block,
  e.g. `{"name": "find_definition", "input": {"name": "__deepcopy__"}}`, and `stop_reason:
  "tool_use"`; (3) our code calls the matching function and sends the output back as a
  `tool_result` message; (4) repeat until the model stops asking (or a limit hits).
- **How it chooses:** it is trained to read the descriptions and decide what would help, like a
  person choosing which search to run. So the **descriptions are prompts**: say what each tool
  returns, which code version it shows, and when to use it. Vague descriptions = wrong tools.
- The model can ask for several tools in one turn; we run them all and return all results.
  `tool_calls` is a list (empty, one, or several). All the results go back in ONE `ToolResults`
  message, matched by `call_id`; splitting them across messages teaches the model to stop calling
  tools in parallel. Wrap-up answers every pending call ("not run") for the same reason.
- **Who sends what:** no human in the loop. Our graph builds every message (the PR, tool results,
  "invalid review" errors, the wrap-up note) and `call_with_tools` sends the WHOLE list to the API
  each step. To the model all of it arrives from the "user" side, so it can't tell a tool result
  from PR text except by type: that's why tool results are untrusted too.
- **`read_file` can read any file of the repo as it would look after the PR** (not only changed
  files), 200 lines per call, inside the repo only, and only when the model asks. Typical pattern:
  search the index (before the PR) to find a place, then `read_file` for its new version.
- **Two views of the code:** `read_file` shows the PR's version (base + diff, rebuilt in a temp
  folder); `find_*` / `search_code` show the index = code *before* the PR. Each result's header
  says which, so the agent doesn't mix up line numbers (comments must use NEW line numbers) and
  can reason "callers were written for the old signature".
- **Tool results are capped** (6 chunks / 200 lines, with "N more not shown; narrow the query"),
  so one call can't flood the prompt, and the agent learns to ask more precisely.
- **Tool arguments are untrusted input:** the LLM chooses them after reading untrusted PR text, so
  `read_file` refuses paths outside the repo (`../../.env`) and names must be identifiers. Bad
  input returns a short message instead of raising, so the agent can correct itself.
- Ending: we add a `submit_review` tool whose arguments are the final `ReviewResult`; calling it
  ends the loop and gives a validated, structured answer.

### The agent's conversation: our own message types (step 2, option A)

- The agent's memory is a list of messages, re-sent on every call. We keep it in **our own
  types** (`app/schemas.py`): `UserText` (our text, e.g. the PR), `AssistantTurn` (the model's
  `text` + `tool_calls` it wants run), `ToolResults` (one `ToolResult` per call, matched by
  `call_id` = the call's id). `app/llm/claude.py` converts them to the API format just before
  each call. Why: the graph, the UI and the loop never see provider shapes, so swapping provider
  touches one module (option B, storing the API's dicts directly, was less code but leaks them).
- API quirk the converter hides: tool results go back with role **user** (they come from our side).
- `AssistantTurn.raw` keeps the API's content blocks **exactly** as returned and is what we send
  back. Rebuilding the turn from `text`/`tool_calls` would drop the **thinking blocks**, which
  carry a signature and must come back unchanged.
- `call_with_tools` does **one** step (send, get the next turn, log it). Running tools and looping
  belong to the agent's graph (step 3), so the LLM wrapper stays small and testable without an API.
- Caching in it: one marker on the system prompt (caches tools + system, identical every step)
  plus a top-level automatic marker (caches the growing conversation).

### Prompt caching (why agent loops stay affordable)

- The API is stateless: every loop step re-sends the whole conversation, so step 6 pays again
  for steps 1-5. **Prompt caching** lets Anthropic keep the processed start of a prompt for a
  while; a later request that begins with **exactly the same bytes** reads it from cache.
- Price (Sonnet 5.5): a cache **read** costs 0.05x the normal input price; writing it once costs
  1.25x (5-minute lifetime, refreshed by each read). Two requests already break even.
- It is a **prefix match**: order is tools -> system -> messages, and one changed byte (a
  timestamp in the system prompt, tools in a different order) invalidates everything after it.
  An agent loop fits perfectly: each step only *appends* to the conversation.
- Turned on with a `cache_control` marker on a content block (or a top-level field that places
  it automatically). `usage` reports `cache_creation_input_tokens` / `cache_read_input_tokens`;
  cost logging must count those at their own prices.

### Our first LangGraph graph (step 3, `app/reviewer/agent.py`)

- **State** = one dict every node reads (`ReviewState`, a `TypedDict`: a dict with fixed, typed
  keys). A node returns only the keys it changes; LangGraph merges them in.
- **Reducer:** `messages: Annotated[list[Message], operator.add]` means "when a node returns
  `messages`, *add* its items to the list" (`operator.add` on lists = `+`). Without it, the
  returned list would *replace* the conversation. `steps`, `review` etc. have no reducer: replaced.
- **Nodes** = plain functions `state -> dict of changes`: `agent` (one LLM step), `tools` (run the
  calls), `wrap_up` (last call, only `submit_review` offered).
- **Conditional edges** = a function that reads the state and returns the NAME of the next node:
  `should_continue` -> "tools" / "wrap_up"; `after_tools` -> "agent" / "wrap_up" / "end".
  Plain edges always go the same way (`START -> agent`, `wrap_up -> END`).
- `graph.compile()` checks the wiring; `graph.invoke(start_state)` runs until END and returns the
  final state. `recursion_limit` is LangGraph's own safety cap on node runs; ours (8 steps) is lower.
- **Ending with a tool:** `submit_review`'s arguments ARE the final `ReviewResult`, so the answer is
  structured and validated. Invalid arguments go back as an error result, and the model fixes them.
- **Every `tool_use` needs a `tool_result`** before the next call, even calls we skip, so wrap-up
  first answers pending calls with "not run".
- Python bits: a **`Protocol`** describes a shape ("anything with these methods"), so the graph
  accepts `RepoTools` or a test fake without inheritance. **`f(**args)`** passes a dict as keyword
  arguments (`{"name": "x"}` -> `f(name="x")`); a wrong key raises `TypeError`, which we turn into
  an error result. **Dependency injection:** `build_graph(..., llm=call_with_tools)` lets tests pass
  a fake LLM, so the whole loop is tested with no API calls.
- **State is a dict:** read it with `state["steps"]`, not `state.steps` (a `TypedDict` is only a
  type hint over a plain dict). LangGraph also accepts a Pydantic model or dataclass as state
  (then dot access works); we use `TypedDict` because it's what the LangGraph docs use and nodes
  return plain dicts anyway. Objects *inside* it use dots: `state["messages"][-1].tool_calls`.
- **`state["messages"]`** = the whole conversation, oldest first, alternating: `UserText` (the PR),
  then `AssistantTurn`, `ToolResults`, `AssistantTurn`, ... Right after the agent node, `[-1]` is
  always the model's latest turn.
- **Why a graph, not a `while` loop:** the flow is visible (the diagram is the code structure),
  each node is small and testable, and M6 reuses the idea: each agent is a graph, and the
  developer <-> reviewer loop is a parent graph.
- **`submit_review` vs `wrap_up`:** `submit_review` is a tool, the model's way to hand over the
  final review (a clear "done" signal + structured, validated arguments). `wrap_up` is a node, our
  fallback route when the model stops or hits a limit: it still gets the answer through
  `submit_review` (the only tool offered). Wrap-up is not guaranteed (a tool call can't be forced);
  if it fails there's no review. Alternatives: plain text at the end (fragile to parse, or one more
  call); structured output on every call (works, but retries need our own handling); always ending
  through wrap-up (one extra call on every review).
- **Three checks on a review, each for something different:** Pydantic (every review: is it
  well-formed? fields, types, allowed values); the post-filter (every review: is each comment on a
  line shown in the diff, and not a repeat of ruff?); the eval (testing only: is it right? planted
  bug labels + an LLM judge). Pydantic checks shape, never correctness.

### First real agent run (pr_23, 2026-12-16)

- 2 steps: one `search_code`, then `submit_review` with the exact planted bug (schema.py:483, the
  "same name, same module is skipped" rule in `class_registry.register`) and nothing else.
  $0.023, about the same as M3 RAG on this PR; diff only missed this bug.
- **Caching isn't free:** writing the cache costs 1.25x input, reading it 0.05x. The run wrote
  ~6.5k tokens and read 3.4k once, so with 2 steps caching barely paid off; it pays from ~3-4 steps.
  Read the per-call log (`logs/llm_calls.jsonl`) to see writes vs reads.
- **LLM time != wall time:** the calls were ~1 min apart because `search_code` loaded the
  embedding and reranker models on first use. The CLI now prints both.
- **Can't tell yet what it saw:** one search, then a precise rule from another file. Either the
  search returned that function, or the model knows public marshmallow (contamination). The trace
  shows the calls, not their results; step 5 should check whether the needed chunks appeared.

### Did the agent see the code? (`evals/trace.py`, step 5)

- `needed_seen` walks the conversation: each `AssistantTurn` is step+1; each tool result is
  scanned for needed chunks; the first step a chunk shows up is kept.
- `chunks_in(output, needed)` scans one tool result's text, in two ways:
  - index tools label each chunk (`--- path lines a-b (qualname) ---`), so read the label;
  - `read_file` has no labels, only numbered lines, so it counts if the lines shown cover
    at least half of a needed chunk in the same file.
- Syntax used there:
  - `findall` with 2 groups returns a list of tuples: `[("src/a.py", "Foo.bar"), ...]`,
    so `for path, qualname in ...` unpacks each one.
  - `.match()` tries only at the start of the text and returns a match object or `None`;
    `if m:` checks for "found"; `m.group(1)` is the first `( )` part.
  - `"./src/a.py".removeprefix("./")` gives `"src/a.py"` (unchanged if the prefix isn't there).
  - `range(start, end + 1)`: the end is excluded, so +1 includes the last line.
  - Sets: `a & b` = items in both (intersection); `dict.keys()` acts like a set, so
    `found & needed.keys()` keeps only the ids that are in `needed`.
  - `covered * 2 >= total` is "at least half" without dividing (no float rounding).

### What the first agent eval taught (step 5, 8 PRs)

- Same recall as diff only (4/6), but 2 of the 4 catches came without fetching the needed code:
  the model remembered public marshmallow. Measuring *what the agent saw* is what exposed this;
  the score alone would have looked like "tools work".
- Agents can be lazy: ~2 steps of 8 allowed; one PR submitted with no tool call. Freedom to
  explore doesn't mean it will explore.
- 6 bugs, one run: differences of 1 bug are noise. Small evals answer "does it work, roughly what
  does it cost", not "which is better".

### Choosing an uncontaminated repo (2026-12-17)

- If I (an LLM) pick a repo from memory, it is by definition in training data. Use an objective
  rule instead: the repo was created after the reviewer model's training cutoff (Sonnet 5.5: June
  2026). Candidate: xuanheng-tech/context-loader (created 2026-08-18, ~3.4k lines, 8 modules).
- **Memory probe** ($0.01): ask the model to write a function from memory. It recited
  marshmallow's `class_registry.register` nearly verbatim; for context-loader it said it didn't know.
- **One-PR trial** (backtick escape removed in `display_text`, breaking Markdown code spans in
  `render.py`): diff only, RAG and agent all caught it. The agent fetched the callers first
  (`find_usages`) and named them. Lesson: a bug that a smart reader can guess from the diff alone
  doesn't separate the modes; planted bugs must depend on a contract only visible in other files.

### First eval on context-loader (2026-12-17, 10 bug + 4 clean PRs, ~$0.93)

| | Diff only | RAG | Agent |
|---|---|---|---|
| Bug recall | 3/10 | 7/10 | 7/9 (+ pr_08 after the fix below: 8/10) |
| Cross-file bugs | 1/5 | 3/5 | 4/5 |
| Precision | 46% | 71% | 91% |
| False alarms on 4 clean PRs | 2 | 3 | 0 |

- On a repo the model has never seen, related code roughly doubles recall. On marshmallow, diff
  only looked as good as RAG: memory was filling the gaps.
- The agent is the cleanest reviewer (precision, no false alarms) and fetched the needed code
  before catching it (5 PRs, mostly at step 2).
- Each mode misses different PRs; pr_07 (path relative to `--repo`, not the root) beat all three.
  Why (looked into 2026-12-22): every mode found real side issues on the right line, but the key
  fact (`--repo` can be a subfolder) is in another file. The agent answered at step 1 without
  looking anything up, because the diff looked self-contained. Lesson: an agent with tools can
  still miss by being overconfident. "Didn't look" and "couldn't find" need different fixes.
- Why no prompt fix: changing the prompt until one eval PR passes is overfitting to the test
  set. Wait for the same pattern in more runs, then fix and re-measure on the whole set.
- One run, 14 PRs: 1-2 PR differences are noise; the diff-vs-context gap is the signal.

### Thinking blocks are tied to the conversation (the wrap-up bug)

- The model "thinks" in `thinking` blocks before answering. We send them back on every call, so
  it keeps its reasoning across steps (that is required with tools).
- Current Claude models check that a returned thinking block belongs to the *same* conversation:
  same earlier messages **and the same tool list**. Change either and the API answers 400.
- Our wrap-up step offered only `submit_review` (to force a final answer), so every review that
  reached wrap-up failed. Forcing with `tool_choice` isn't allowed on this model either.
- Fix (option A): offer the same tools on every step; steer with the wrap-up note instead; if the
  model still calls another tool, answer it "Not run" (`answer_wrap_up`). pr_08 re-run: 9 steps,
  wrap-up worked, bug caught ($0.08).
- General rule for agent loops: treat the history and the tool list as append-only. Don't edit
  or swap them mid-conversation; add a new message instead.

### What Langfuse (tracing) is for, vs our call log

- Our call log: one flat line per LLM call (agent, model, tokens, cost, latency). Good for adding
  up cost; it can't show how calls relate.
- A **trace** = one whole run (one review), as a tree of steps: LLM calls ("generations"), tool
  calls and other work ("spans"), each with its input, output, time and cost, nested in order.
- So tracing answers "what happened in this review, step by step, and why did it end that way?",
  not just "what did the calls cost". Langfuse also compares runs and filters slow or costly ones.

- Visual agent builders (n8n, Langflow, Flowise, Dify; LangGraph Studio for LangGraph) show each
  run's data flowing node to node in their own built-in run view. Langfuse is not a builder: it
  only records and displays runs, and several of those builders can also send their traces to it.
  Our LangGraph nodes (agent, tools, wrap_up) would appear the same way, as steps in one trace.

- Why a tool and not our own logging? Recording is the easy part (a table of steps with a run id,
  parent id, input, output, time, cost). What a tool adds is everything around it: a UI to browse
  trees, LLM-aware views (prompt and reply side by side, token and cost per model), search and
  filters across runs, comparing runs, attaching eval scores to a trace, prompt versions. Building
  that is days of UI work that isn't this project's point; using the standard tool is also what
  teams do (and what interviewers ask about). Trade-off: a dependency and, for the cloud version,
  data leaving the machine.

### Decorators (`@traced("tool")` in `app/llm/tracing.py`)

- Black box: a decorator takes a function in and gives back a new function that does the same job
  plus something extra (here: open a trace step, record input and output, close it).
- `@traced("tool")` above `def read_file` means `read_file = traced("tool")(read_file)`.
- Three layers, because it takes an argument: `traced(kind)` (the factory, remembers `kind`) ->
  `decorator(func)` (remembers `func`) -> `wrapper(*args, **kwargs)` (runs on every call).
- `*args, **kwargs` = "whatever arguments the caller passed", forwarded unchanged to `func`.
- `@wraps(func)` copies the name and docstring onto the wrapper, so the step is named
  `read_file`, not `wrapper`.
- The `with observation(...)` block closes the step even if `func` raises, so a failed tool call
  still shows up, and the error still reaches the caller.

### How tracing is wired, and the double-counted cost (M4 step 6)

- One switch: tracing is on only if both Langfuse keys are in `.env`; otherwise every helper does
  nothing, and tests force it off (`tests/conftest.py`), so no test sends data.
- Nesting is automatic: Langfuse is built on OpenTelemetry, which keeps "the current step" per
  thread. A step opened inside another becomes its child, even across LangGraph nodes, so no
  parent id is passed around.
- The bug the first real trace showed: every LLM call appeared twice. The Anthropic SDK (2.9) has
  its own OpenTelemetry spans, and Langfuse collects any span in the process. Both copies carried a
  cost, so the dashboard would have counted every call twice. Fix: `Anthropic(open_telemetry=False)`.
  We keep our own step because it carries the agent name and effort and doesn't depend on the
  provider.
- Lesson: check the first real trace by hand. Auto-instrumentation from libraries can add steps you
  didn't write.

### LangChain vs LangGraph

- **LangChain** = a big toolkit of building blocks for LLM apps: one wrapper class per provider
  (`ChatAnthropic`, `ChatOpenAI`), prompt templates, document loaders, vector-store adapters,
  tool definitions. Like a large npm utility library: convenient, but it hides what happens.
- **LangGraph** = a small library (from the same company) for the **control flow** of an agent:
  you draw it as a graph. **State** = one shared object (messages, step count); **nodes** = plain
  functions that take the state and return updates; **edges** = which node runs next, including
  **conditional edges** ("if the model asked for a tool go to `tools`, else end"). Loops are
  allowed, which is what an agent needs. Like a state machine (XState), or Express middleware
  that can jump back.
- **They are separate:** LangGraph nodes can call any code, e.g. our own `app/llm/` wrapper and
  the plain `anthropic` SDK. We use LangGraph for the loop and skip LangChain's model wrappers,
  so cost logging and provider swapping stay in one module.
- Why a graph library at all (vs a `while` loop): named steps, built-in step limits, saving and
  resuming state, streaming each step (for the M8 UI), tracing per node, and the M6 parent graph
  (developer <-> reviewer) is just a bigger graph of the same pieces.

- **Who does what in the loop:** Claude decides *which* tool and arguments (or that it's done);
  our code inside the nodes does the work (`agent` node = one LLM call through `app/llm/`,
  appends the reply; `tools` node = runs the requested Python functions, appends results);
  LangGraph carries the state between nodes and follows the edges (our rule: tools requested ->
  `tools`, `submit_review` or a limit -> END). No real "waiting": each node is a normal call.

## Sandbox (`app/sandbox/`, started before the context-loader review set)

- **Why:** untrusted code (a little-known repo, PR branches, later the developer agent's patches)
  runs only in a throwaway container. context-loader is also Linux-only, so it can't run on Windows
  at all. Marshmallow's tests ran locally: famous, trusted, cross-platform; a shortcut, not the rule.
- **Image vs container:** the image (`app/sandbox/Dockerfile`: Python 3.12 + git + pytest, normal
  user) is built once, with network. Each run starts a fresh container from it and deletes it after.
- **Limits per run:** `--network none`, `--memory` (+ same `--memory-swap`, so swap can't add RAM),
  `--cpus`, `--pids-limit` (stops fork bombs), and a time limit enforced by us.
- **Mount a temp copy (option A):** `workspace()` exports a branch with `git archive` into a temp
  folder, applies patches, and deletes it afterwards. The container sees only that copy at /work.
- **Windows line endings:** with `core.autocrlf=true`, git hands out CRLF files, even via
  `git archive`. `git -c core.autocrlf=false ...` keeps LF, which Linux tools and patches expect.
- **`tarfile.extractall(filter="data")`:** refuses absolute paths and `../` in archive entries, so
  an archive can't write outside the target folder.
- **`check=False`:** `subprocess.run` doesn't raise on a non-zero exit by default; saying it
  explicitly shows we read `returncode` ourselves.

### Building the context-loader review set (batch 1)

- **A planted bug must get past the project's own tests.** A real PR only reaches review after CI
  passes, and later the agents may run the tests. context-loader's suite is strict (372 tests): of
  9 candidate bugs, 4 were caught by it and dropped. Each candidate costs ~85 s to check in the sandbox.
- **What slips past a strict suite:** new features whose new path isn't wired up everywhere it
  should be (a new layout the CLI can't select, a new tree kind render doesn't know, a new
  instructions file other modules don't recognise). Tests cover the old paths, not the new
  combination: exactly the cross-file gap a reviewer is for.
- **A realistic bad test edit:** pr_02 adds a file to a test folder so an old assertion passes,
  which hides the bug. Real PRs do this.
- **Proof check in the sandbox** (`evals/check_proofs.py`): every proof fails on the branch and
  passes with the fix, both runs in a fresh container.

### Building the developer task set (batch 1, 2026-12-23)

- **Visible vs hidden tests:** visible tests are like the example in a bug report: enough to know
  you fixed the headline case. Hidden tests are the grader's full checklist (variants, edge cases,
  "don't break this"). An agent that overfits to the visible tests passes them and fails hidden ones.
- **Real gaps beat planted bugs:** feeding the parser odd but legal inputs in the sandbox (a
  `define` block, grouped targets `&:`) found behaviour that is simply wrong today. Nobody designed
  it to be found, so it's a fairer test than a bug we planted ourselves.
- **Three ways a task can be broken:** already done (tests pass on base), unsolvable or badly
  specified (tests fail even with the reference fix), or harmful (the fix breaks other tests).
  The proof rule checks all three; `check_task` collects every broken rule instead of stopping at
  the first, so one run shows the whole picture.
- **Score against the original tests:** an agent can make tests pass by editing them. So scoring
  uses the hidden tests + the repo's own suite as it was, ignoring the agent's changes to `tests/`.
- **Python: a 1-item tuple needs a trailing comma.** `(text,)` is a tuple; `(text)` is just text in
  brackets. `()` is the empty tuple (here: "no patches, base alone").
- **Python: unpacking in a loop.** `for label, key in [("visible", "visible_tests"), ...]:` splits
  each pair into two names, so one loop body handles both test files.
- **Python: empty list is falsy.** `ok=not problems` is True exactly when no problem was added.

## Where the ground truth lives (eval data)

- **Ground truth** = the known right answers an eval scores against. Stored as plain files in git,
  in `evals/prs/` (versioned with the code, so every report can be traced to the exact labels used):
  - `pr_NN.diff` = what the reviewer sees.
  - `pr_NN.json` = title, description, `clean`, and **`bugs`**: file, line, category, description,
    `needs_other_files` per planted bug (+ `related_files`). This is the answer key.
  - `proofs/test_pr_NN.py` + `proofs/pr_NN_fix.diff` = **proof rule**: the test FAILS on the PR
    branch and PASSES with the fix applied, so each label is a real bug, not just our opinion.
  - `CATALOG.md` = human overview of all PRs.
- **Kept away from the agents in code, not by trust:** the loader returns only diff + title +
  description; `bugs`, proofs and fixes are read only by the eval script and the judge.
- The judge uses only each bug's `file`, `line` and `description`. `related_files` /
  `needs_other_files` (written in M0 for later) are unused so far. They're too thin to test
  retrieval on their own: only 6 PRs have them, they name files not chunks, and a diff is not yet
  a query (step 6 builds that). So step 5 uses a separate hand-labelled query set; the 6 PRs get
  chunk labels in step 6, and recall can then be split by `needs_other_files`.
- Developer tasks (M5) will follow the same idea: visible tests the agents may run, **hidden tests**
  only the eval runs.
- Labels can be wrong too (the pr_23 test-data mistake), so they are fixed in git and the affected
  PR re-run, with a note in the report.
- **In real life there is no answer key for a new PR.** The eval is a test bench used *before*
  shipping (like a unit test suite: a change that drops recall isn't shipped), assuming the test set
  looks like real work. Live PRs only give **proxies**: 👍/👎 on comments (M9), whether the author
  fixed the commented line, bugs found after the merge, and small hand-labelled samples.
- **Why the review eval doesn't apply the reviewer's `suggested_fix` and run tests:** the fix is
  text, not a patch (turning it into code needs another LLM step, which we'd then be testing too);
  finding a bug and fixing it are different skills (a correct finding with a weak or missing fix
  would score as a miss); and running code needs the sandbox (M5). The idea itself is right: in M6
  the developer agent turns comments into real changes and **hidden tests** judge the result. A
  possible add-on after M6: comment -> patch -> sandbox -> does the bug's proof test now pass?
