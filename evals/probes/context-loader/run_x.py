"""Run the review eval on PRs from another folder (not evals/prs).

Run from the CodePair root, with TARGET_REPO_PATH set to the repo the PRs are for:
  PYTHONPATH=. python evals/probes/context-loader/run_x.py evals/probes/context-loader --label NAME [--repo context-loader [--agent]]
"""

import sys
from pathlib import Path

import evals.run_review_eval as ev

ev.PRS_DIR = Path(sys.argv[1])
sys.argv = ["run_review_eval", *sys.argv[2:]]
ev.main()
