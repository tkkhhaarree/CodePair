"""Proof rule check: each planted bug's proof test must FAIL on the PR branch and PASS with the fix.

Both runs happen in the sandbox (app/sandbox): a temp copy of the branch (+ the fix patch), the
proof test and its helpers copied in, pytest in a locked-down container.

    python -m evals.check_proofs --dir evals/prs_context_loader --repo-path D:\\context-loader
    python -m evals.check_proofs ... --prs pr_01 pr_02
"""

import argparse
import json
import shutil
from pathlib import Path

from app.sandbox.container import run_in_container
from app.sandbox.workspace import workspace


def run_proof(repo: Path, branch: str, proof: Path, patches: tuple[str, ...]) -> tuple[bool, str]:
    """(passed, last lines of pytest output) for one proof test on `branch` + `patches`."""
    with workspace(repo, branch, patches) as folder:
        for helper in proof.parent.glob("_*.py"):  # shared helpers such as _repo.py
            shutil.copy(helper, folder / helper.name)
        shutil.copy(proof, folder / proof.name)
        result = run_in_container(
            folder, ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", proof.name]
        )
    tail = "\n".join(result.stdout.strip().splitlines()[-3:])
    return result.exit_code == 0, tail


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dir", required=True, type=Path, help="folder with pr_*.json")
    parser.add_argument(
        "--repo-path", required=True, type=Path, help="local clone of the demo repo"
    )
    parser.add_argument("--prs", nargs="*", help="only these PR ids")
    args = parser.parse_args()

    ok_count = checked = 0
    for meta_path in sorted(args.dir.glob("pr_*.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if (args.prs and meta["id"] not in args.prs) or meta["clean"]:
            continue
        proof = Path(meta["proof_test"])
        fix = Path(meta["fix_patch"]).read_text(encoding="utf-8")
        on_branch, branch_tail = run_proof(args.repo_path, meta["branch"], proof, ())
        with_fix, fix_tail = run_proof(args.repo_path, meta["branch"], proof, (fix,))
        ok = not on_branch and with_fix
        checked += 1
        ok_count += ok
        print(
            f"{meta['id']}: {'OK' if ok else 'BROKEN'}  "
            f"(branch: {'pass' if on_branch else 'fail'}, with fix: {'pass' if with_fix else 'fail'})"
        )
        if not ok:
            print("  branch:  ", branch_tail.replace("\n", "\n            "))
            print("  with fix:", fix_tail.replace("\n", "\n            "))
    print(f"{ok_count}/{checked} proofs hold")


if __name__ == "__main__":
    main()
