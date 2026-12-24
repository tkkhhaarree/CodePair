# How CodePair works

Kept up to date after every milestone. Concept explanations for learning live in `LEARNING_NOTES.md`.
Setting up on a new machine: `SETUP.md`.

**Status:** M0 done for the review set (22 PRs: 17 planted bugs, 12 of them cross-file, and 5
clean; grown from 13 before M4). Developer task set (`evals/tasks/`, context-loader): batch 1 done,
5 tasks that pass the proof rule (`python -m evals.check_tasks`); target 15-20 before M5 scoring.
M1 done: `python -m app.reviewer evals/prs/pr_01.diff` prints filtered review comments with cost.
M2 done: official baseline `docs/eval/review_2026-11-29_m1-baseline-v2.md` - recall 10/11,
precision 15/16, 0 false alarms on clean PRs, ~$0.009 and ~5 s per PR.
M3 done: related code from the indexed repo (`--repo marshmallow`) -
`docs/eval/review_2026-12-03_m3-rag.md`: recall 11/11 (the baseline's one miss, pr_23, now caught),
precision 15/17, 0 false alarms, ~$0.021 and ~8.5 s per PR. On all 22 PRs: recall ties diff only
(14/17), precision up (83% vs 73%), 0 false alarms, ~2x the cost.
M4 done (reviewer agent with tools): tools (`app/tools/repo.py`), one LLM step with tools
(`call_with_tools`), the LangGraph loop (`app/reviewer/agent.py`), `--agent` CLI, evals, and
Langfuse tracing (`app/llm/tracing.py`, on when the keys are in `.env`). Demo repo moved to
`context-loader` (post-cutoff, see below); on its 14 PRs: diff only 3/10, RAG 7/10, agent 8/10
with 91% precision and 0 false alarms. Next: more tasks, suspicious-but-correct clean PRs, then M5.

---

## 30-second pitch

Two AI agents work on a real Python codebase like a developer and a senior reviewer. The developer
agent takes a task and opens a PR; the reviewer agent reviews it with knowledge of the whole codebase;
they go back and forth until the reviewer approves or a round limit is hit. The key idea: **the tests
decide, not the agents' opinions** - success is measured by hidden tests neither agent has seen.

## Architecture (so far)

```
CodePair (this repo)                       marshmallow demo repo (D:\marshmallow)
  app/schemas.py   data shapes      <-->     demo-main  = marshmallow 4.4.0, untouched
  evals/prs/       review test set           pr-NN-*    = one branch per planted-bug PR
  docker-compose   Postgres + Redis
```

### Key files at a glance

```
TEST DATA (evals/prs/, evals/prs_context_loader/; pick with --prs-dir)   REVIEWER (app/)                        EVAL (evals/)
pr_NN.diff ----------------------> reviewer/load.py  (diff+title+desc only)
pr_NN.json (title, desc,  --+          |
            bugs = answer key)|        v
proofs/ (test + fix: proof)  |     reviewer/review.py  review_diff()  <------- run_review_eval.py
                             |       |- diff.py      parse diff, number lines     |  for each PR
                             |       |- lint.py      rebuild PR code, run ruff    |
                             |       |- reviewer/prompt.py  rules + PR as data    |
                             |       |- llm/         Claude call, cost log        |
                             |       |- reviewer/filter.py  drop bad comments     |
                             |       v                                            v
                             |     ReviewOutput (comments) ------------------> judge.py
                             +------------------------------------------------>  (same bug? real?)
                                                                                  |
                                                                    metrics.py -> docs/eval/ report

RAG (M3)
marshmallow repo -> index/chunk.py (+ languages.py) -> index/embed.py -> index/store.py (Postgres, via db.py)
                    split into functions/classes       one vector       chunks + full-text index
                                                       per chunk        + embedding column
                                                                             |
                              retrieve/keyword.py (words)  <-----------------+
                              retrieve/vector.py  (meaning) <----------------+

REVIEWER AGENT (M4)
reviewer/agent.py (LangGraph) --> llm/ call_with_tools()  one step: conversation + tools -> next turn
        |  runs the tool calls the model asks for
        v
tools/repo.py  read_file (PR version, on disk) | find_definition, find_usages, get_tests_for,
               search_code (index = code before the PR, reuses retrieve/)

TASK SET (before M5)
evals/tasks/task_NN/  task.json (title, description = what the developer sees; base branch;
                      paths below) | visible/ (agent may run) | hidden/ + reference.diff (eval only)
evals/check_tasks.py  proof rule per task, in the sandbox (_helpers.py copied next to the tests)

TRACING (M4, optional)
llm/tracing.py  review step (review.py) > LLM calls (claude.py) + tool calls (@traced) -> Langfuse
```

- **Target codebase:** now `xuanheng-tech/context-loader` (Apache-2.0, created after the model's
  training cutoff; clone at `D:\context-loader`, branch `demo-main`; review set in
  `evals/prs_context_loader/`). Before: marshmallow 4.4.0 (MIT, ~5k lines, fork
  https://github.com/tkkhhaarree/marshmallow), kept as the "contaminated" comparison in `evals/prs/`.
- **Proofs:** `python -m evals.check_proofs --dir evals/prs_context_loader --repo-path D:\context-loader`
  runs every proof test in the sandbox, on the PR branch (must fail) and with the fix (must pass).
- **Infra:** Docker Compose runs Postgres 16 with pgvector (for M3 search) and Redis (for the M8 queue).

### M1 reviewer pipeline (single pass)

```
base from git -> temp repo -> apply diff -> ruff on changed files (repo's own config)
    -> keep findings on added lines ------------------------------------+
                    |                                                   |
                    v                                                   |
numbered diff + PR title/description + ruff findings ("already reported")|
    -> LLM reviewer -> LLM comments -> post-filter                      |
                         (drop: lines not in diff, repeats of ruff)     |
                                          |                             |
                                          v                             v
                                FINAL REVIEW = LLM comments + ruff findings
```

| Module | Job (input -> output) |
|---|---|
| `app/schemas.py` | Shapes the LLM must return: `ReviewResult` = summary + list of `ReviewComment` |
| `app/diff.py` | diff text -> files/hunks/lines with explicit line numbers; `format_for_llm` (numbered diff), `commentable_lines` (added + context, for the post-filter), `added_lines` (`+` only, for ruff) |
| `app/lint.py` | diff text -> this PR's ruff findings. `lint_diff` coordinates: `build_pr_tree` (base from git + `git apply` into a temp folder, `PatchError` if the diff doesn't fit), `run_ruff` (all findings in changed files), then filter to added lines |
| `app/llm/` | `call_structured(agent, system, user, output_type, model, max_tokens, effort)` -> (validated Pydantic object, `CallLog`), or `LLMError` (API error, cut off at max_tokens, refusal, failed validation). The only module that imports `anthropic`. Logs every call, success or failure, to `logs/llm_calls.jsonl`; prices in `pricing.py`. `python -m app.llm` = smoke test. M4: `call_with_tools(agent, system, messages, tools, model)` -> (`AssistantTurn`, `CallLog`): ONE step of an agent (no loop, no tool running), prompt caching on. The conversation is our own types (`UserText`, `AssistantTurn`, `ToolResults` in `app/schemas.py`), converted to the API format only here |
| `app/reviewer/load.py` | `pr_NN.diff` path -> `PRInput` (diff + title + description only; the JSON's bug labels are never returned) |
| `app/reviewer/prompt.py` | `SYSTEM_PROMPT` (the reviewer's rules) + `build_user_message()` (PR text, ruff findings, numbered diff in tags) |
| `app/reviewer/filter.py` | LLM comments + commentable lines + ruff findings -> (kept, dropped-with-reason). Drops: file not in diff, line not shown, repeats a ruff finding (same line AND same topic) |
| `app/reviewer/review.py` | `review_diff(diff, title, description)` -> `ReviewOutput` (summary, kept comments, dropped, ruff findings, `CallLog`). Called by the CLI and the M2 eval |
| `app/reviewer/__main__.py` | CLI: `python -m app.reviewer evals/prs/pr_01.diff` prints the review and its cost |

Only the LLM comments are scored in the eval; ruff findings are shown but not scored.
`build_pr_tree` will be reused by the M5 sandbox and the M4 tools (the PR's code on disk).

### M2 review eval

```
for each evals/prs/pr_NN:
  review_diff(diff, title, description)          (bug labels never passed in)
  recall:    each planted bug -> comments on same file within +-3 lines -> judge "same bug?"
  precision: comments that caught a bug = real; others -> judge "real problem?"
totals -> recall, precision, false alarms on clean PRs, cost + latency (mean, p95)
       -> docs/eval/review_<date>_<label>.md + .json
```

| Module | Job (input -> output) |
|---|---|
| `evals/judge.py` | (bug or comment + diff excerpt) -> `JudgeVerdict` (reason first, then yes/no). Model and effort from `JUDGE_MODEL` / `JUDGE_EFFORT`, separate from the reviewer's |
| `evals/metrics.py` | `recall`, `precision`, `mean`, `p95` (nearest-rank); each returns None when there is nothing to measure |
| `evals/run_review_eval.py` | `python -m evals.run_review_eval --label NAME [--prs pr_01 ...] [--repo marshmallow [--agent]]` -> per-PR results, summary, saved report. `--agent` adds steps, wrap-ups, each step's tool calls, and whether the agent's tool results showed a labelled needed chunk (and at which step) |
| `evals/trace.py` | `needed_seen(messages, needed)` -> {needed chunk id: step first seen}, from the agent's tool results (index chunk headers, or `read_file` lines covering at least half the chunk). Eval only: separates "saw the code" from "knew it from memory" |

### M2 baseline (m1-baseline-v2, single-pass reviewer, diff only)

| Metric | Value |
|---|---|
| Bug recall | 10/11 (91%) |
| Precision | 15/16 comments real (94%) |
| False alarms on clean PRs | 0 on 2 |
| Reviewer cost per PR (mean / p95) | ~$0.009 / $0.012 |
| Latency per PR, whole pipeline (mean / p95) | 5.0 s / 7.0 s |

What it shows:
- **Caught cross-file bugs it could not see** (pr_21, pr_22): the fix needs knowledge of other
  marshmallow files, and the model had it from memory (contamination, see Q&A).
- **The one miss (pr_23) needs an obscure internal rule** (`class_registry.register` skips a
  same-name class from the same module). The reviewer called the PR clean. This is the kind of bug
  retrieval (M3) should catch.
- **The one wrong comment (pr_13) was a guess about unseen code** (an earlier `float()` call ruled
  out the claimed input). More context should help precision, not only recall.
- **It found a real mistake in our own test data** (pr_23's test was pasted into the middle of an
  existing test). Fixed, and pr_23 re-run; the report has a note.
- Earlier runs (draft on 6 PRs, first baseline on 10 PRs) scored 100% recall: too easy to show any
  improvement, which is why vague descriptions and three hard cross-file PRs (found by mutation
  testing) were added.

### M3 RAG: the whole picture

```
ONCE PER REPO (index)                          EVERY REVIEW (retrieve)
repo -> chunks -> embeddings ---> Postgres <--- queries built from the changed lines:
                  (+ full-text)   (chunks          names it uses   -> SQL lookup (definitions)
                                   table)          its own names   -> SQL lookup (usages)
                                                   the code block  -> hybrid (keyword + vector, RRF)
                                                 -> pick within 300 lines ("slots")
                                                 -> added to the reviewer prompt as related code
(the reranker is used by the search_code tool, not here: too slow for ~12 queries per review)
```

- Index once, search many times: a repo is chunked and embedded once (minutes); each review then
  only embeds its few queries (milliseconds). Re-index when the repo changes.
- Example (pr_23): the diff adds a `register(...)` call to `from_dict` -> definition lookup for
  `register` -> retrieves `class_registry.register` -> the reviewer sees the
  "same name, same module is skipped" rule it was missing.
- Per-review flow (step 6, `app/retrieve/context.py`, plain code, no LLM):
  1. diff -> source files only (the PR's own test files and unknown languages are skipped: noise);
  2. changed lines (OLD line numbers: the index holds the code before the PR) -> the smallest
     chunk containing each one = the changed functions;
  3. names on the changed lines, minus keywords/built-ins, kept if the repo defines them and they
     aren't too common (more than 2.5% of chunks, floor 30: `get`, `load`, `Schema`);
  4. queries, each run its own way: a name the change **uses** -> its definition (SQL lookup on
     `qualname`); a changed function's **own name** -> its usages (SQL, whole word in the code,
     source before tests); the **changed code** -> hybrid search (keyword + vector, RRF);
  5. pick within 300 lines, skipping the changed chunks: each query's best first ("slots"), then
     fill by RRF over all lists;
  6. (step 6b) prompt = title + description + ruff findings + numbered diff + `<related_code>`
     blocks (path and line numbers, marked as untrusted data, "for context only").
- The same search is reused later: as the `search_code` tool for the reviewer agent (M4) and the
  developer agent (M5), and in the MCP server (M10). Step 5 measures it on its own (recall@5).

### M3 indexing

```
git ls-files -> each file -> language entry? -- yes -> tree-sitter tree -> chunks:
                                              |        function, method (with its class line),
                                              |        class outline, module outline
                                              +- no --> 60-line windows (fallback)
```

| Module | Job (input -> output) |
|---|---|
| `app/languages.py` | `LanguageSpec` per language (extensions, grammar, node types); `language_for(path)`. The only place that names a language |
| `app/index/chunk.py` | repo folder -> list of `CodeChunk` (`chunk_repo`, `chunk_file`). CLI: `python -m app.index.chunk <repo> [name]` |
| `app/index/words.py` | `searchable(text)`: adds the word parts of CamelCase names (`RegistryError` -> registry error) so full-text search finds them |
| `app/db.py` | `connect()` to Postgres from `DATABASE_URL`; rows as dicts |
| `app/index/store.py` | `chunks` table (one row per chunk, `repo` column, generated `tsvector` + GIN index, `embedding vector(768)` + HNSW index); `save_chunks` replaces a repo's rows in one transaction |
| `app/index/embed.py` | local embedding model (`EMBEDDING_MODEL` in `.env`, CPU, loaded once): `embed_texts(texts)` -> one 768-number normalized vector per text; `embed_query(text)` |
| `app/index/build.py` | `python -m app.index.build <repo>`: chunk + embed + save (marshmallow: ~12 min on CPU, almost all of it embedding) |
| `app/retrieve/keyword.py` | `keyword_search(conn, repo, query, k)` -> top-k `SearchHit` by `ts_rank`; query words joined with OR. CLI: `python -m app.retrieve "query"` |
| `app/retrieve/hybrid.py` | `rrf_merge(lists)` -> one list, each chunk once, scored by reciprocal rank fusion |
| `app/retrieve/rerank.py` | `rerank(query, hits, k)`: cross-encoder (`RERANKER_MODEL` in `.env`) rescores every candidate, keeps top k |
| `app/retrieve/search.py` | `search(conn, repo, query, k, mode)`, modes `keyword` / `vector` / `hybrid` / `rerank` (default). CLI: `python -m app.retrieve "query" --mode hybrid` |
| `app/retrieve/context.py` | `build_context(conn, repo, diff)` -> `Context` (related chunks, changed chunks, queries): the per-review flow above. Check: `python -m evals.run_context_check` |
| `app/retrieve/vector.py` | `vector_search(conn, repo, query, k)` -> top-k `SearchHit` by cosine similarity (`1 - (embedding <=> query)`), via the HNSW index. CLI: `python -m app.retrieve "query" --mode vector` |

marshmallow: 1179 chunks from 37 files (692 methods, 269 functions, 181 classes, 37 modules),
median 9 lines.

### M3 retrieval eval (step 5, `evals/run_retrieval_eval.py`)

30 hand-labelled queries (`evals/retrieval/queries.json`), 10 of each type: **name** (a name from a
diff), **code** (a line that calls something; needed = its definition), **english** (what the M4
agent may type). Hit = a needed chunk in the top 5. Report: `docs/eval/retrieval_2026-12-02_m3-step5.md`.

| Mode | name | code | english | all | mean rank of hits | s/query |
|---|---|---|---|---|---|---|
| keyword | 9/10 | 6/10 | 5/10 | 67% | 2.6 | 0.01 |
| vector | 9/10 | 9/10 | 8/10 | 87% | 1.8 | 0.17 |
| hybrid | **10/10** | **10/10** | 7/10 | 90% | **1.5** | 0.17 |
| hybrid + MiniLM | **10/10** | 9/10 | **9/10** | **93%** | 1.6 | 2.70 |

- Hybrid beats either search alone, and is perfect on the two query types reviews will send
  (name, code). The reranker only helps english queries (2 misses rescued) and loses one code
  query, at ~16x the time. One query = 3.3 points, so hybrid vs rerank (27 vs 28) is a tie.
- Test files crowd the top 5 for english queries (e01: 4 of 5 hits were tests).
- Caveats: one repo, 30 queries, labels and queries written by us (may flatter the method).

### M3 result: review with related code vs diff only (step 6b)

Same 13 PRs, same reviewer (Sonnet 5.5, effort medium) and judge. Baseline:
`review_2026-11-29_m1-baseline-v2.md` (+ pr_23 re-run). With RAG: `review_2026-12-03_m3-rag.md`.

| Metric | Diff only (M2) | + related code (M3) |
|---|---|---|
| Bug recall | 10/11 | **11/11** |
| ...bugs needing other files | 5/6 | **6/6** |
| ...bugs visible in the diff | 5/5 | 5/5 |
| Precision | 15/16 (94%) | 15/17 (88%) |
| False alarms on clean PRs | 0 on 2 | 0 on 2 |
| Reviewer cost per PR (mean) | $0.009 | $0.021 (~2.3x: ~285 extra lines of input) |
| Latency per PR, whole pipeline (mean / p95) | 5.0 s / 7.0 s | 8.5 s / 27.8 s |
| ...of which the LLM call (mean) | 4.4 s | 5.2 s |

What it shows:
- **The one bug the baseline missed is now caught.** pr_23 needs an obscure rule inside
  `class_registry.register`; the definition lookup put that function first in the context, and the
  reviewer named the rule. The needed chunk reached the prompt in 6/6 labelled PRs.
- **The other 5 cross-file bugs were already caught without context**: the model knows public
  marshmallow from training (contamination). On a private repo the gain should be larger; this
  set can't show it.
- **Precision dipped by 2 comments** (pr_04, pr_13): both minor "what if" nitpicks the judge
  rejected. At this size that is within run-to-run noise, but worth watching: more context can
  invite more speculative comments.
- **Cost is the real price**: ~2.3x per PR. Latency p95 (27.8 s) is the first PR loading the
  embedding model; later PRs spend ~1-2 s on context. A long-running worker (M8) loads it once.
- Caveats: 11 bugs (1 bug = 9 points), one run per setup (LLM output varies), and the judge
  sees only the diff, not the related code.

### Re-run on the full 22-PR set (2026-12-03)

Reports: `review_2026-12-03_m2-diff-only-22.md`, `review_2026-12-03_m3-rag-22.md` (one run each).

| Metric | Diff only | + related code |
|---|---|---|
| Bug recall | 14/17 | 14/17 |
| ...bugs needing other files | 9/12 | 9/12 |
| Precision | 19/26 (73%) | **20/24 (83%)** |
| Real false alarms on 5 clean PRs | 1 | **0** |
| Reviewer cost per PR (mean) | $0.010 | $0.022 |
| Latency per PR, whole pipeline (mean) | 5.7 s | 7.6 s |

- **Same recall, different bugs.** RAG caught pr_23 and pr_26 (needed code was in the prompt);
  diff only caught pr_24 and pr_29 (RAG argued a wrong mechanism on pr_24, and called pr_29 clean
  although the needed chunk was there). Single runs swing by a few bugs: that is noise, not signal.
- **Two "misses" are scoring artefacts:** pr_25 (diff only) and pr_27 (RAG) have comments that
  describe the planted bug but sit more than 3 lines from the single labelled line. Counting
  them, both modes found 15/17. A future fix: label a bug with a line range.
- **Main lesson: the model knows public marshmallow.** It catches most "hidden" cross-file bugs from
  memory in every mode, so this repo can't show what retrieval or an agent adds to recall. What RAG
  does show is a more careful reviewer (higher precision, no false alarms), at ~2x the cost.
- **Data mistake found:** pr_c4's docstring claims invalid UTF-8 always becomes a validation error,
  which is untrue on the dump path; RAG flagged it and the judge agreed. To fix in the PR.
- **Next time:** a small, little-known repo (where memory can't help) is the honest way to measure
  RAG and agents. Evals now run on a small subset with a cheaper judge to keep cost down.

### M4 reviewer agent

Instead of our code choosing the context (M3), the model chooses: it calls tools to look things up,
and our code runs them.

```
M3:  our code picks chunks  ->  [PR + chunks]  ->  Claude (1 call)  ->  review

M4:  [PR]  ->  Claude: "show me X"  ->  tools fetch chunks  ->  Claude: "show me Y"  ->  ...
                                                         ->  Claude: submit_review  ->  review
```

Same index, same searches; the difference is who decides which chunks to look at.

The full flow (`review_diff(..., repo=..., agent=True)`, CLI:
`python -m app.reviewer evals/prs/pr_23.diff --repo marshmallow --agent`):

1. **Prepare** (plain code): rebuild the repo as it looks after the PR in a temp folder
   (`build_pr_tree`: base branch + `git apply` the diff), for `read_file`; run ruff on the changed
   lines; first message = title + description + numbered diff + ruff findings (no related chunks).
2. **Loop** (Claude decides, our code runs the tools):
   1. send Claude the conversation so far + the tool list;
   2. Claude asks for tools -> our code runs them (search tools read the M3 index = code BEFORE the
      PR; `read_file` reads the temp folder = AFTER the PR) and adds the results -> back to 1;
   3. Claude calls `submit_review` -> Pydantic checks it -> valid: done; invalid: the error goes
      back to Claude to fix;
   4. no tool calls, or a limit hit -> wrap-up: one last call with a "submit now" note and the
      same tool list (decision #25); any other tool it calls is answered "not run".
3. **Finish** (plain code): post-filter (drop comments on lines not in the diff, and ruff
   repeats); return the review + steps + total cost. Every call is logged.

Example (pr_25 style: `get_value` now calls `self.attribute(obj)` when `attribute` is callable):
Claude gets the diff -> `find_usages("attribute")` -> sees `Schema._deserialize` / `set_value` ->
`find_definition("_deserialize")` -> sees loading also uses `attribute` as a key -> `submit_review`
with a comment on the changed line: "loading breaks when attribute is a callable". 3 calls, each
re-sending the whole conversation (the repeated part cached).

One agent step:

```
conversation so far (UserText, AssistantTurn, ToolResults ...) + tool list
   -> call_with_tools()  (app/llm/, prompt caching on)
   -> AssistantTurn: text + tool_calls
        tool_calls?  yes -> run them (app/tools/) -> append ToolResults -> next step
                     no / submit_review -> stop          (the loop = step 3, LangGraph)
```

The graph (`app/reviewer/agent.py`):

```
START -> agent --should_continue--> tools --after_tools--> agent (loop)
               +-> wrap_up -> END          +-> END       (submit_review gave a valid review)
                                           +-> wrap_up   (limit reached)
```

- **agent** node: one `call_with_tools` step with all tools. **tools** node: runs each call;
  `submit_review` is a tool whose arguments are a `ReviewResult`, validated with Pydantic (invalid
  -> error result, the model fixes it). Unknown tools and bad arguments -> error results too.
- **wrap_up** (decision #25): no tool calls left, or a limit reached, without a review -> answer any
  pending calls with "not run", add a note, and make one last call with the same tools as every
  step; `answer_wrap_up` keeps a valid `submit_review` and answers any other call "not run".
- Limits: 8 steps, 300k tokens (all steps, cached included), 180 s. `submit_review` is always
  allowed through, even at the limit.

| Module | Job (input -> output) |
|---|---|
| `app/tools/repo.py` | `RepoTools(conn, repo, tree)`: `read_file(path, start, end)` (PR version), `find_definition(name)`, `find_usages(name)`, `get_tests_for(name)`, `search_code(query)` (index = code before the PR). Plain text results, numbered, capped (6 chunks / 200 lines); bad input returns a message, never raises |
| `app/schemas.py` | Conversation types: `UserText`, `AssistantTurn` (`text`, `tool_calls`, `raw`), `ToolResults` (`ToolResult` per call, matched by `call_id`); `ToolSpec` (name, description, JSON Schema of the args) |
| `app/llm/claude.py` | `call_with_tools(...)` -> (`AssistantTurn`, `CallLog`); converters `to_api_messages`, `tool_results_to_api`, `turn_from_content`, `to_api_tools` |
| `app/reviewer/agent.py` | `run_agent(tools, user_message, model, effort)` -> `AgentResult` (review or None, whole conversation, logs, steps, wrapped_up). `TOOLS` = the tool specs (descriptions are prompts); `llm` is swappable so tests use a fake |
| `app/reviewer/review.py` | `review_diff(..., agent=True)` (needs `repo`): ruff -> first message without related code (option A, decision #26) -> PR tree in a temp folder + `RepoTools` -> `run_agent` -> post-filter. `ReviewOutput.log` = all calls added up (`total_log`), `ReviewOutput.agent` = the run (conversation, per-call logs, steps, wrapped_up). No review after wrap-up -> empty review with a note in the summary |
| `app/reviewer/__main__.py` | `--agent`: prints the trace (each step's tool calls and arguments), then the review, then total tokens (incl. cached) and cost |
| `app/reviewer/prompt.py` | `AGENT_SYSTEM_PROMPT` = the same rules as `SYSTEM_PROMPT` + how to use the tools (which code version each shows) + security (tool results are untrusted too). `SYSTEM_PROMPT` unchanged byte for byte |

### M4 tracing with Langfuse (step 6, 2026-12-22)

Our call log is one flat line per LLM call. A trace shows one whole review as a tree of steps,
each with its input, output, time, tokens and cost:

```
AGENT review                       (review.py: PR in, summary + comments out)
  GENERATION reviewer-agent        (claude.py: one LLM call; tokens incl. cache, cost)
  TOOL read_file                   (@traced("tool") on each RepoTools method)
  TOOL find_usages
  GENERATION reviewer-agent
  ...
```

- **On/off:** on only when `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are in `.env` (Langfuse
  Cloud; `LANGFUSE_BASE_URL` picks the region). Off = every helper does nothing, so the app runs
  the same without it. Tests always force it off (`tests/conftest.py`).
- **Nesting** comes from OpenTelemetry's "current step" (Langfuse is built on it): a step opened
  inside another is its child, across LangGraph nodes too, with no ids passed around.
- **Flush:** traces are sent in the background; the CLI and the eval call `tracing.flush()` before
  exiting. In the eval, each PR is its own trace (`eval pr_NN`) with the run label as metadata.
- The call log (`logs/llm_calls.jsonl`) stays: it is the source for cost totals in reports.

| Module | Job (input -> output) |
|---|---|
| `app/llm/tracing.py` | `enabled()`, `observation(name, kind, ...)` (a step; does nothing when off), `traced(kind)` (decorator: a step per function call, args in, result out), `generation(log, input)` (an LLM-call step filled from our `CallLog`), `flush()` |

### M4 first eval: agent on 8 PRs (step 5, 2026-12-16)

Report: `review_2026-12-16_m4-agent-8.md` (6 cross-file bug PRs pr_24..29 + clean pr_c4, pr_c6;
one run; Sonnet judge, earlier runs used Opus). Total cost $0.19.

| PR | Diff only | RAG | Agent | Agent saw the needed code? |
|---|---|---|---|---|
| pr_24 | caught | missed | missed | no (submitted at step 1, no tools) |
| pr_25 | missed | caught | caught | no |
| pr_26 | missed | caught | caught | yes, step 3 |
| pr_27 | caught | missed | caught | yes, step 1 |
| pr_28 | caught | caught | caught | no |
| pr_29 | caught | missed | missed | no |
| **Total** | 4/6 | 3/6 | **4/6** | 2/6 |

- Agent: precision 5/5, 0 false alarms, ~$0.021 per PR (same as RAG), ~2 steps per PR, never
  hit a limit.
- **It caught 2 bugs (pr_25, pr_28) without seeing the needed code.** On pr_25 its comment names
  `Schema._deserialize` and `set_value`, functions it never fetched: memory of public marshmallow.
  `needed_seen` makes the contamination visible instead of a guess.
- **It is lazy:** ~2 steps, and on pr_24 none, even though 8 were allowed. It explores only when
  the diff looks suspicious to it, so bugs that look fine in the diff alone (pr_24, pr_29) are missed.
- 6 bugs, one run: a 1-bug change is noise. The honest result: same recall as diff only, same
  cost as RAG, perfect precision on this subset.
- Next: a little-known repo, where memory can't help, to measure what tools really add; maybe a
  prompt nudge to check the callers of changed code before submitting.

### Switching the demo repo: marshmallow -> context-loader (decided 2026-12-17)

Why: the model knows public marshmallow (M3 hinted it; `needed_seen` proved it on 2 of 4 M4
catches), so no eval on it can show what RAG or tools add.

- **Pick rule (objective, not from memory):** created after the reviewer's training cutoff
  (Sonnet 5.5: June 2026), MIT/Apache, a few thousand lines, several modules, existing tests.
  Found by GitHub search. Choice: `xuanheng-tech/context-loader` (Apache-2.0, created 2026-08-18,
  ~3.4k lines in 8 modules: model, collect, git, filesystem, render, agents, application, cli;
  standard library only; tests call `git`). Runner-up: `karanb192/itr-wala` (tax engine, but
  mostly one big file).
- **Memory probe** (`evals/probes/context-loader/probe.py`, $0.01): Sonnet wrote marshmallow's
  `class_registry.register` from memory almost verbatim; on context-loader it said it didn't know.
- **One-PR trial** (`evals/probes/context-loader/pr_x1.*`, run with `run_x.py`; reports
  `docs/eval/review_2026-12-17_probe-cl-{diff,rag,agent}.md`, $0.06): removing the backtick
  escape in `filesystem.display_text` breaks Markdown code spans in `render.py`. All three modes
  caught it; the agent called `find_usages('display_text')` first and named the callers it saw.
  The bug was guessable from the diff, so it didn't separate the modes.
- **Local setup:** cloned to `D:\context-loader`, branch `demo-main` made at upstream `fb2f6be`,
  indexed as `context-loader` (491 chunks, 8 min). Not forked yet (needed for the public demo repo).
- **Next:** build the new review set on it: ~15-20 PRs whose bugs depend on a contract visible
  only in another file (not guessable from the diff), a few clean PRs, proof tests run in the
  sandbox. marshmallow results stay as the "contaminated" comparison.

### Sandbox, first version (`app/sandbox/`, built for the context-loader proof tests)

```
workspace(repo, branch, patches)          ->  temp folder: git archive of the branch (LF endings)
                                               + patches applied; deleted afterwards
run_in_container(folder, command, timeout) ->  docker run --rm --network none --memory 1g
                                               --memory-swap 1g --cpus 1 --pids-limit 256
                                               -v folder:/work  codepair-sandbox  command
                                           ->  RunResult(exit_code, stdout, stderr, timed_out, seconds)
```

| Module | Job (input -> output) |
|---|---|
| `app/sandbox/Dockerfile` | Image `codepair-sandbox`: Python 3.12, git (`/usr/bin/git`, context-loader needs it), pytest 9.1.1, non-root user. Built once with network; runs have none |
| `app/sandbox/workspace.py` | `workspace(repo, ref, patches)` (context manager) -> temp folder with `ref`'s files and the patches applied, deleted on exit. Forces `core.autocrlf=false` (Windows git would hand out CRLF) and extracts with `filter="data"` (no `../` escapes). `WorkspaceError` on a bad ref or patch |
| `app/sandbox/container.py` | `docker_command(workdir, command, name)` -> the `docker run` list; `run_in_container(workdir, command, timeout)` -> `RunResult`. Unique container name per run; on timeout the container is killed by name (killing the local docker client leaves it running); output keeps the last 20k chars per stream |

A fresh copy per run, deleted afterwards: every run starts from a known state (proof test on the
PR, then on PR + fix), and nothing an untrusted run writes (e.g. a planted `conftest.py`) survives.

### Context-loader review set and first eval (2026-12-17)

**The set** (`evals/prs_context_loader/`, details in `CATALOG.md`): 10 bug PRs + 4 clean PRs, each
a branch in the local clone. Every bug PR passes the upstream suite (372 tests) and ruff, and has a
proof test that fails on the branch and passes with the fix, both in the sandbox. Candidates the
upstream suite already caught were dropped (5 of them); what slips through is mostly *a new feature
not wired up everywhere* (a new name, kind, reason or option that another function doesn't know).
5 bugs need code in another file, 4 need code elsewhere in the same file, 1 is visible in the diff.

**First eval** (one run each, Sonnet judge, ~$0.93 total; reports `review_2026-12-17_cl-*`):

| | Diff only | RAG | Agent |
|---|---|---|---|
| Bug recall | 3/10 | 7/10 | 7/9 -> 8/10 after the wrap-up fix (pr_08 re-run) |
| ...needing other files | 1/5 | 3/5 | 4/5 |
| Precision | 46% | 71% | 91% |
| False alarms on 4 clean PRs | 2 | 3 | 0 |
| Reviewer cost per PR | $0.009 | $0.022 | $0.018 |
| Latency per PR (mean / p95) | 4.7 s / 6.9 s | 7.9 s / 24 s | 10 s / 33 s |

- **On a repo the model has never seen, context roughly doubles recall** (3 -> 7-8 of 10). On
  marshmallow diff only had looked as good as RAG: memory was filling the gaps.
- **The agent is the cleanest reviewer:** best precision, no false alarms, cost below RAG. It
  fetched the needed code before catching the bug in 6 PRs (mostly at step 2).
- **Retrieval leaves gaps:** RAG's prompt contained the needed chunk in only 3 of 9 labelled PRs.
- **Every mode missed pr_07** (absolute `--path` made relative to `--repo` instead of the repo root).
  Known hard case, investigated 2026-12-22: all three commented on the right line with real but
  different issues (symlinks, Windows drives, no inside-repo check); none saw that `--repo` may be
  a subfolder (shown only in `git.py`; even the diff's `require_repository_root=...markdown` line
  hints at it). The agent submitted at step 1 with **no lookups**, its only bug PR without any.
  So: didn't look, not couldn't find. No prompt change on one PR's evidence (that would be tuning
  to the test); recheck whether this repeats in M5/M6 agent runs.
- One run, 14 PRs: 1-2 PR differences are noise; the diff-only vs context gap is the signal.

### Developer task set, batch 1 (2026-12-23)

**What a task is** (`evals/tasks/task_NN/`): `task.json` holds the title and description (a bug
report or a small feature request, written like a real issue), the `base` branch to start from,
and the paths to `visible/` tests (the agents may run them), `hidden/` tests and `reference.diff`
(the eval only; no loader ever hands these to an agent).

**Proof rule** (`python -m evals.check_tasks --repo-path D:\context-loader [--skip-suite]`), all
in the sandbox:
1. visible and hidden tests FAIL on the base (the task isn't already done);
2. both PASS with the reference patch (it can be solved);
3. the upstream suite (372 tests) PASSES with the reference patch (solving it breaks nothing).

| Task | Kind | Where the gap came from | Hidden tests |
|---|---|---|---|
| task_01 | bug | real gap: text inside a Makefile `define ... endef` listed as targets | 12 |
| task_02 | bug | real gap: grouped targets (`a b &: deps`) not listed | 6 |
| task_03 | bug | planted on branch `task-03-just-bom`: a justfile with a BOM loses its first recipe | 6 |
| task_04 | feature | Hatch scripts (`[tool.hatch.envs.*.scripts]`) as declared commands | 8 |
| task_05 | feature | setext headings (`Title` + `====`) in AGENTS.md section selection | 9 |

All 5 hold (base + each fix: 372 passed, 4 skipped). **Real gaps** were found by probing the
repo's parser in the sandbox with odd inputs; they are more honest than planted bugs because
nobody designed them to be found. The one **planted** bug also passes the upstream suite: BOM
handling for justfiles was untested.

- **Hidden tests check the spec, not the reference code:** they cover the variants named in the
  description (prefixes, nesting, ordering, invalid values) plus guards that must keep working
  (a `define-docs:` target, a file without a BOM). Visible tests cover only the headline case, so
  passing them doesn't guarantee the hidden ones: that gap is what the M5/M6 eval measures.
- **Features must not need upstream test changes.** M5 scoring = hidden tests + the original
  suite, ignoring the agent's edits under `tests/`. So a feature that requires editing an upstream
  test (e.g. a new CLI flag: a contract test hard-codes the flag set) is out.

## Key design decisions and trade-offs

**1. Review test set = real branches with planted bugs.**
Each PR in `evals/prs/` is a real branch on the demo repo with a realistic change (docstrings,
changelog-style notes, the author's own passing tests) that hides one bug.
- Each PR has `pr_NN.diff` (what the reviewer sees) and `pr_NN.json` (title, description, and the
  bug labels: file, line, category, description).
- Trade-off: hand-made PRs are slow to build (13 so far, target 20-30), but the labels are exact.
- PR descriptions are mixed like real ones: some detailed, some vague, some empty, so a tidy
  description can't hint at the bug.
- The hard PRs were found by **mutation testing**: change a line in marshmallow, keep the change
  only if the existing tests still pass (the mutant "survives"), so the bug is one the repo's own
  tests miss.

**2. Proof rule: every planted bug is proven, not asserted.**
A proof test (in `evals/prs/proofs/`) must FAIL on the PR branch and PASS once the fix patch is
applied. This stops us from labelling "bugs" that are really just opinions.

**3. The reviewer never sees the answer key.**
The reviewer gets only the diff, title and description. The `bugs` field is never passed to it.
Proof tests are never shown to any agent.

**4. Eval matching = code first, LLM judge second.** (Built in M2.)
Code checks file and line (within ~3 lines); an LLM judge then decides "is this the same bug?" and
"is this comment a real problem?". The judge has no codebase access, so precision may be
underestimated - a known trade-off.

**5. Code comes from git, not from the Windows folder.**
On Windows, git converts line endings to CRLF on disk. The Linux sandbox (M5) must take code from
git (`git archive` / clone), and diff files are forced to LF via `.gitattributes`.

**6. Structured output for agent messages.** (M1)
The reviewer answers in a Pydantic shape (`ReviewResult` with `ReviewComment`s), enforced by the
API's constrained decoding. The shape is guaranteed; the content is still checked by code.

**7. Model is configurable.** `REVIEWER_MODEL` in `.env`; starting with Claude Sonnet 5.5 for cost.
`REVIEWER_EFFORT=medium` (how much the model reasons); raised only if evals show missed bugs.

**8. Log first, validate second.** The SDK's `messages.parse()` validates inside the call, so a
cut-off reply raises before we see its token usage. `app/llm/` instead calls `messages.create` with
the same JSON Schema (constrained decoding), logs usage and cost, checks `stop_reason`, and only then
validates. Every call - including failures - is logged.

**9. Duplicate-of-ruff rule = same line AND same topic.** An LLM comment is dropped as a ruff
repeat only if it is on a ruff-flagged line and mentions the rule code or the flagged name.
Same-line-only would be simpler but can delete a real bug sharing the line (hurts recall).

**10. Prompt separates rules from data.** Rules live in the system prompt; PR content goes in
tagged blocks marked as untrusted. The prompt explicitly allows zero comments, to keep false alarms
on clean PRs down. `nit` is defined as a minor correctness/robustness point, never style, so it
does not contradict the "no style comments" rule.

**11. Cheap and certain steps run before the expensive one.** `review_diff` checks settings, parses
the diff and runs ruff (which also proves the diff applies) before the LLM call, so a bad setting or
a broken diff costs $0.

**12. Logic and presentation are separate.** `review_diff()` returns a `ReviewOutput` object and
never prints or handles errors; the CLI (`__main__.py`) turns errors into friendly messages and
prints the review. The eval, playground and GitHub App call `review_diff()` directly. The CLI is the
manual way in, for trying and debugging single PRs.

**13. The eval checks line position in code, meaning with an LLM judge.** A comment can only
catch a bug if it is on the same file within +-3 lines (cheap, certain); only those candidates go to
the judge. The judge is a stronger model than the reviewer and writes its reason before its verdict.

**14. Latency is measured twice.** Whole review (parse + ruff + LLM + filter) and the LLM call
alone. Later milestones add work outside the LLM call (search, tools), so only the whole-pipeline
number compares fairly across milestones. p95 is reported next to the mean to show slow outliers.

**15. One chunk per method, not per class.** (M3) Small chunks give precise search hits and focused
prompt text; a whole-class chunk gets one blurry vector and wastes prompt space. Each method chunk
starts with its class line, and class/module chunks are outlines, so context isn't lost.

**16. Language support is a plug-in.** (M3) Only the chunker, linter, test runner and sandbox
image depend on the language. Each language is one `LanguageSpec` entry; the rest of `app/` never
names a language. Only Python is filled in; unknown languages fall back to line windows.

**17. git decides which files belong to the repo.** (M3) `git ls-files` instead of hard-coded
folders: works with any layout and skips `.venv`, build output and git-ignored files.

**18. Keyword search: code names split into words, queries use OR.** (M3) Postgres full-text
search is built for English, so CamelCase names get their word parts added before indexing, and
the query goes through the same splitter. OR (any word) instead of AND, since long queries would
otherwise match nothing; `ts_rank` puts chunks with more matching words first.

**19. Embedding model: `gte-modernbert-base`, local.** (M3) Runs on the CPU with
sentence-transformers: no API cost, and the code never leaves the machine. Apache 2.0, no custom
model code, 768 numbers per vector, reads up to 8192 tokens (we cap at 2048 to bound CPU time),
pinned to one revision. The first pick, `jina-embeddings-v2-base-code`, broke on current
`transformers` (its custom code imports a removed function), and newer Jina models are
non-commercial. Trade-off: indexing is slow on CPU (~12 min for marshmallow, once per repo);
queries take milliseconds.

**20. Vectors live in the same Postgres table.** (M3) pgvector adds an `embedding` column next
to the text and `tsvector`, instead of a separate vector database. One store, one transaction on
re-index, and hybrid search (step 4) can join keyword and vector results in plain SQL. HNSW makes
nearest-neighbour lookups fast but approximate. Trade-off: a dedicated vector DB scales further,
which a few thousand chunks per repo doesn't need.

**21. Retrieval = hybrid (RRF) + a small reranker that rescores every candidate.** (M3)
Keyword and vector search each return 20; reciprocal rank fusion merges them by position (their
scores are on different scales). The reranker then rescores all ~30-40 merged candidates, so the
merge order doesn't affect its result; RRF order is used for "hybrid without reranker". Default
reranker: `ms-marco-MiniLM-L6-v2` (22M, web-trained, ~2-4 s per query on CPU) over
`gte-reranker-modernbert-base` (149M, code-aware, ~25-35 s per query): in a first check GTE was
slightly more accurate (14/14 vs 13/14 on an easy test), but too slow for live reviews. Planned
for M8: "quick review" (MiniLM) vs "deep review" (GTE) choice in the playground. Step 5 measures
whether either reranker beats plain hybrid at all.

**22. Related code for a review: exact lookups for names, hybrid search for the code.** (M3)
Reviews use hybrid without the reranker (step 5: a tie on the name and code queries reviews
send, at 1/16 of the time); the reranker stays for english queries (M4 `search_code`, M8 "deep
review"). Names from the diff are **looked up**, not searched: search ranks by shared words, so a
test that repeats `register` beat its definition, and `set_value`'s needed caller came 8th.
Measured on the 6 cross-file PRs (does a needed chunk reach the prompt?): hybrid for every
query 2/6; + skipping test files and common names 2-3/6; + lookups for names **6/6**.
Picking: "slots" (each query's best first, then RRF) over plain RRF, because RRF rewards
agreement and outvotes a query that is the only one finding its chunk. Caveat: the fixes were
designed while looking at those same 6 PRs; the review eval is the real test. Trade-off:
lookups match the word, not real calls (a same-named method elsewhere also matches); M4's
`find_usages` can be smarter.

**23. Agent tools: plain functions, two code views, capped, untrusted arguments.** (M4) The tools
are ordinary Python that the model can only *request*. `read_file` shows the PR's version (a temp
copy of base + diff); the index tools show the code before the PR, and every result's header says
which. Results are capped (6 chunks / 200 lines, with "N more not shown") so one call can't flood
the prompt. Arguments come from a model that has read untrusted PR text, so paths must stay inside
the repo and names must be identifiers; bad input returns a message the agent can act on.
Trade-off: the index lags the PR (new functions aren't in it), which `read_file` covers.

**24. Agent conversation in our own types; one LLM step per call.** (M4) Own `UserText` /
`AssistantTurn` / `ToolResults` (option A) over storing Anthropic's dicts (option B): the graph,
the UI and the loop never see provider shapes, keeping the swap-the-provider-in-one-module rule;
cost: a small converter in `app/llm/`. `AssistantTurn.raw` keeps the API's blocks and is sent back
unchanged (thinking blocks must not be rebuilt). `call_with_tools` makes ONE call; running tools
and looping belong to the agent graph, so limits (steps, tokens, time) live in one place and the
wrapper is testable with a fake client. Prompt caching: a marker on the system prompt (tools +
system, identical every step) plus automatic caching of the growing conversation.

**25. When a limit is hit before the review: one wrap-up call (option A).** (M4) The agent may stop
calling tools without submitting, or run out of steps/tokens/time. Instead of returning nothing
(option B: free, but the reading is wasted and an eval counts every bug as missed), we answer any
pending calls with "not run", add a note, and make one last call. Forcing a tool call isn't possible (Sonnet 5.5 rejects forced
`tool_choice`). The first version offered only `submit_review` in that call, but the model's
thinking blocks are bound to the conversation *and its tool list*: a changed list made the API
reject the call (400), so every review that reached wrap-up failed (found on context-loader
pr_08). Now the call offers the same tools as every step and the note steers it; another tool call
is answered "not run" and not executed. Cost: one extra call when it happens. If even that fails, the result
has no review and says so (`wrapped_up`, `review=None`).

**26. The agent starts with the PR only, no related code (option A).** (M4) Its first message is
title + description + numbered diff + ruff findings; every other piece of code it sees, it fetched
with a tool. The eval then shows cleanly what tool use adds over diff only and over M3 RAG, and the
first prompt (re-sent every step) stays small. Option B (M3's 300 lines up front, plus tools) might
save a step or two, but every step would cost more and the eval couldn't tell RAG's effect from the
agent's.

**27. Demo repo must postdate the model's training cutoff.** (M4) A well-known repo lets the model
answer from memory, so recall can't show what retrieval or tools add. Picked by an objective rule
(created after the cutoff, found by search) because a repo an LLM can name is already in its
training data; checked with a $0.01 memory probe. Cost: the review set is rebuilt (a few days).
Option B, renaming marshmallow's identifiers, was cheaper but leaves the structure recognisable,
with no way to tell how much memory still leaks.

**28. Sandbox code gets in by mounting a temp copy (option A).** (M4/M5) One prebuilt image; each
run mounts a throwaway copy at /work. Option B, building an image with the code inside per run, is
fully sealed from the host disk but adds ~5-10 s per run and leftover images. The copy is
deleted after each run anyway, so A gives nearly the same safety for much less cost.

**29. Tracing with Langfuse Cloud, optional and our own steps (option A).** (M4) A hosted
Langfuse needs only two keys; option B, self-hosting it in Docker Compose, keeps data on the
machine but adds several services to run (it needs its own Postgres, ClickHouse and Redis).
Self-hosting can come with the EC2 deploy (M10) if needed. Tracing is optional, so no keys = no
change. LLM steps are written by our `app/llm/` wrapper, not by the Anthropic SDK's built-in
spans (turned off): ours carry the agent name and effort and stay the same if the provider changes.

**30. Fresh tasks on context-loader, not marshmallow (option A).** (M5) Tasks are new bugs and
features in the post-cutoff repo, checked by the same proof rule as the review set. Option B,
reusing the planted-bug PRs as "fix this" tasks, was cheaper but the model would be fixing bugs
it was told about by our own review set (and their fixes are in our repo). Fresh tasks cost a few
hours each; they also let some be real gaps, not only planted ones.

## Failure modes and how they are handled

| Failure | Handling |
|---|---|
| Planted bug is not actually a bug | Proof rule: test must fail on branch, pass with fix |
| Answer key leaks to the reviewer | Loader passes only title + description, never `bugs` |
| Patches fail to apply in Linux | Diffs kept LF; sandbox code taken from git |
| LLM returns malformed output | Structured output (constrained decoding) + Pydantic validation |
| LLM comments on lines not in the diff | Post-filter in code drops them (M1), with a reason |
| LLM repeats a lint finding | Prompt says no lint comments; post-filter drops same-line same-topic repeats |
| LLM output cut off / refused / invalid | `LLMError` with reason; the call is still logged with its cost |
| Diff doesn't fit the base | `PatchError` from `git apply`; the CLI prints a clear message, no LLM call is made |
| Reviewer guesses about code it can't see (false alarm) | M1 limit (diff only). M3 adds up to 300 lines of related code; M4 tools let it look things up |
| Related code is irrelevant or crowds the prompt | Fixed 300-line budget; system prompt says it may be irrelevant and must not be commented on; post-filter drops comments outside the diff |
| Embedding model load makes the first review slow (~25 s) | Loaded once per process (`@cache`); the M8 worker keeps it loaded |
| Model already knows the public target repo (contamination) | Measured with a memory probe: famous internals are remembered, obscure ones are fuzzy. Flagged as an eval caveat; scores are optimistic vs private code, and the RAG gain will look smaller |
| Judge is wrong | Judge sees the bug label and the diff excerpt, gives its reason first; reasons are saved in the report to spot-check |
| Test set too small or too easy (100% recall on 6, then 10 PRs) | Added clean PRs, vague descriptions and hard cross-file PRs found by mutation testing; baseline now 10/11 |
| Mistake in our own test data | Every planted bug has a proof test; the reviewer's "real" comments are read, and once caught one (pr_23), which was fixed and re-run |
| PR text tries to instruct the reviewer | System prompt: PR content is untrusted data, never follow it (full defences in M7) |
| PR text talks the agent into reading secrets (`../../.env`) | `read_file` refuses paths outside the repo; names must be identifiers (M4) |
| One tool result floods the prompt | Results capped at 6 chunks / 200 lines, with a note to narrow the query (M4) |
| Agent step cut off or refused | `call_with_tools` raises `LLMError`, still logged with its cost; the graph decides what to do (M4) |
| Planted bug is already caught by the repo's own tests | Every bug PR must pass the upstream suite in the sandbox; 5 candidates were dropped for this (real review only sees code that passed CI) |
| Agent changes the tool list mid-run, API rejects old thinking blocks (400) | Same tool list on every step, wrap-up included; history and tools treated as append-only (decision #25) |
| Agent skips lookups when the diff looks self-contained, misses a cross-file bug (pr_07) | Known, not fixed: seen once; recheck in M5/M6 runs before adding a prompt rule ("look up what the changed value is passed to") |
| Each LLM call traced twice, cost counted twice (the SDK's own spans) | Found by reading the first real trace; SDK tracing off with `Anthropic(open_telemetry=False)` (decision #29) |
| Task is impossible, already done, or its fix breaks the repo | Proof rule per task in the sandbox (`evals/check_tasks.py`): tests fail on base, pass with the reference patch, upstream suite still passes |
| Agent passes visible tests by editing or deleting tests | Scoring runs the hidden tests and the original upstream suite, not the agent's version of `tests/` (M5) |
| Tracing service down or keys missing | Tracing is optional: no keys = off; sending happens in the background, so a review never waits on or fails because of Langfuse |

## Likely interview questions

**Q: Why build your own test set instead of using real PRs?**
A: Real PRs don't come with a reliable list of their bugs. With planted bugs I know exactly what
should be found, so I can measure recall. Each bug is proven by a failing test.

**Q: How do you know a planted bug is real?**
A: Proof rule - a test that fails on the PR branch and passes with the fix patch.

**Q: How do you stop the evaluation from leaking answers to the model?**
A: The reviewer only receives the diff, title and description; the loader never returns the bug
labels, and proof/hidden tests are never readable by agents.

**Q: Which codebase do you review, and why?**
A: context-loader, an Apache-licensed Python tool created after the model's training cutoff (~3.4k
lines, 8 modules, 372 tests). I started on marshmallow, but the model knew it from training, so the
eval couldn't show what retrieval adds. The new repo was chosen by an objective rule, not by asking
the model.

**Q: Could the model just remember the codebase?**
A: Partly, and I measured it. marshmallow is public, so it is in the training data (data
contamination). A memory probe (asking the model about internals with no code shown) showed it
remembers the well-known connections but is fuzzy on obscure ones. The baseline matches: it caught
two cross-file bugs it couldn't see, and missed the one that needs an obscure registry rule. So
scores are optimistic compared with a private codebase, and the RAG gain will look smaller here. A
fair follow-up is adding PRs from a lesser-known repo.

**Q: How do you get reliable JSON out of an LLM?**
A: Structured output: the SDK turns a Pydantic class into a JSON Schema and the API constrains
decoding to it, so the reply always matches the shape. Correctness is still checked in code.

**Q: What do precision and recall mean for a code reviewer?**
A: Recall = share of real bugs it caught; precision = share of its comments that point to a real
problem. You need both: a bot that comments on everything has high recall and is ignored by the team.

**Q: Why report p95 latency and not just the average?**
A: The average hides slow outliers. p95 is the time 95% of reviews finish within, so it tells you
what nearly every user experiences. I time the whole review and the LLM call separately, because
RAG and tools add time outside the LLM call.

**Q: How do you chunk code for RAG, and why that way?**
A: With tree-sitter, along real boundaries: one chunk per function and method, plus outline chunks
for classes and files. Small chunks make search precise and keep the prompt short; each method
keeps its class line for context. Repeated names get unique ids from the full name and file.

**Q: Could this work on a JavaScript repo?**
A: The language-specific parts are isolated in one entry per language (grammar, node types, later
the linter and test command). Adding JS means one entry plus the tree-sitter-javascript grammar;
search, prompts and agents don't change.

**Q: How does an LLM "call a tool"?**
A: It doesn't run anything. We send the tool names, descriptions and argument schemas with the
conversation; the model answers with a `tool_use` request; our code runs the plain Python function
and sends the output back as a `tool_result`; repeat. The API is stateless, so the whole
conversation is re-sent each step, and prompt caching makes the repeated part cheap.

**Q: Why your own message types instead of the provider's format?**
A: So only `app/llm/` knows the provider. The agent graph, the UI and the loop use three small
types; a converter maps them to the API just before each call. The model's turn is also kept raw
and sent back unchanged, because thinking blocks must not be edited.

**Q: How did you know your eval was contaminated, and what did you do?**
A: The agent caught bugs whose needed code it never fetched (`needed_seen` showed 2 of 4), and
one comment named functions it hadn't looked up. A memory probe confirmed it: the model wrote a
marshmallow function from memory. I moved to a repo created after the model's training cutoff,
chosen by that rule rather than by asking the model, and re-checked with the same probe.

**Q: What did adding context do to the reviewer's results?**
A: On a repo the model had never seen, diff only caught 3 of 10 planted bugs; with retrieved code
7, and the tool-using agent 8, with 91% precision and no false alarms on clean PRs. Half the bugs
need code from another file, and only RAG or the agent can see it. On a famous repo the gap was
hidden, because the model filled it from memory.

**Q: What broke when you moved to a newer model, and how did you find it?**
A: The agent's last "wrap-up" step offered a smaller tool list to force a final answer. Newer
Claude models bind their thinking blocks to the conversation, tool list included, so the API
rejected that call. One PR in the eval failed with that error; the fix was to keep the tool list
identical on every step and steer with an instruction instead. Rule: treat an agent's history and
tools as append-only.

**Q: How do you observe what your agent did?**
A: Two layers. Every LLM call is logged to a file (agent, model, tokens, cost, latency), which is
what cost reports add up. On top, Langfuse tracing shows each review as a tree: the review, each
LLM call with its prompt, reply, tokens and cost, and each tool call with its arguments and result.
Tool calls are traced with a small decorator, and nesting comes from OpenTelemetry context, so no
ids are passed around. The first real trace showed every call twice: the Anthropic SDK emits its
own spans, so cost was double counted. I turned those off and kept ours.
