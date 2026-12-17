# Setting up CodePair on a new machine

Everything is in git except three things you rebuild locally: the `.env` file (secrets), the
Postgres index (built from the demo repo) and the downloaded models (fetched on first use).

## 1. Install

- Python 3.12, Git, Docker Desktop.

## 2. Get both repos

```
git clone https://github.com/tkkhhaarree/CodePair.git
git clone https://github.com/tkkhhaarree/marshmallow.git
```

- The demo repo's default branch is `demo-main` (marshmallow 4.4.0, untouched): the base every PR
  diff in `evals/prs/` applies to. Keep it checked out there, and keep the folder name
  `marshmallow` (the index is stored under the folder name).
- The `pr-NN-*` branches hold each planted-bug PR. You only need them to re-run the proof tests;
  `git checkout pr-24-meta-max-length` creates the local branch from the remote one.

## 3. Python environment (in the CodePair folder)

```
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
```

`-e` installs CodePair itself in "editable" mode (imports read the source folder); `[dev]` adds
ruff and pytest. This also installs PyTorch (via sentence-transformers), so it takes a while.

## 4. `.env`

Copy `.env.example` to `.env`, then set:

- `ANTHROPIC_API_KEY` = your key (never commit `.env`; it's git-ignored);
- `TARGET_REPO_PATH` = where you cloned the demo repo, e.g. `D:\marshmallow`. (Moving to
  `D:\context-loader`: clone `xuanheng-tech/context-loader`, `git checkout -b demo-main fb2f6be`,
  then `python -m app.index.build D:\context-loader`. Until its PR set exists, set it per command.)

The rest (models, database URL) can stay as in the example.

## 5. Start Postgres and Redis

```
docker compose up -d
docker ps          # both containers should show "healthy"
```

## 6. Build the search index (once per machine, ~12 min on CPU)

```
.venv\Scripts\python -m app.index.build D:\marshmallow
```

The first run downloads the embedding model. It indexes the files git tracks in the demo repo's
current branch, so make sure `demo-main` is checked out.

## 6b. Build the sandbox image (once per machine, ~1 min)

Untrusted code (context-loader, PR branches, later agent patches) only runs in this image:
```
docker build -t codepair-sandbox app/sandbox
```
`tests/test_sandbox.py` skips its real-container tests when the image is missing.

## 7. Check it works

```
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m app.reviewer evals/prs/pr_01.diff                                  (~$0.01)
.venv\Scripts\python -m app.reviewer evals/prs/pr_23.diff --repo marshmallow --agent      (~$0.03-0.10)
```

Tests make no API calls. Each reviewer command makes real calls and prints its cost; every call is
also logged to `logs/llm_calls.jsonl` (local only, git-ignored).

## Optional: proof tests for the planted bugs

The proof tests (`evals/prs/proofs/`) run against marshmallow itself, with its own virtual
environment in the demo repo folder (`pytest` and `simplejson` are its `tests` dependency group):

```
cd D:\marshmallow
python -m venv .venv
.venv\Scripts\python -m pip install -e . pytest simplejson
```
