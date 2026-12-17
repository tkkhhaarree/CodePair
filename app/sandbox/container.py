"""Run one command in a throwaway, locked-down Docker container.

The container sees only `workdir` (mounted at /work), has no network, limited memory, CPU and
processes, and is killed when the time limit is hit. Build the image first:
    docker build -t codepair-sandbox app/sandbox
"""

import subprocess
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

IMAGE = "codepair-sandbox"
MEMORY = "1g"  # RAM cap; swap is capped to the same value, so no extra memory via swap
CPUS = "1"
PIDS = (
    256  # max processes: stops "fork bombs" (code that spawns processes until the machine freezes)
)
TIMEOUT_SECONDS = 120.0
MAX_OUTPUT_CHARS = 20_000  # per stream; pytest prints its summary at the END, so keep the end


@dataclass
class RunResult:
    exit_code: int | None  # None when it timed out (killed, no exit code of its own)
    stdout: str
    stderr: str
    timed_out: bool
    seconds: float


def docker_command(workdir: Path, command: list[str], name: str) -> list[str]:
    """The full `docker run ...` argument list for one sandboxed run.

    Rules:
    - `docker run`, removed when it exits, with the given container `name`.
    - No network. Memory capped at MEMORY with swap capped to the same value
      (`--memory-swap`), CPUS cpus, PIDS processes.
    - `workdir` mounted at /work and used as the working directory.
    - Then the image, then `command` as separate arguments (never one shell string).
    """
    output = ["docker", "run", "--rm", "--name", name]
    output.extend(["--network", "none"])
    output.extend(["--memory", MEMORY, "--memory-swap", MEMORY])
    output.extend(["--cpus", CPUS, "--pids-limit", str(PIDS)])
    output.extend(["-v", f"{workdir}:/work", "-w", "/work"])
    output.append(IMAGE)
    output.extend(command)
    return output


def run_in_container(
    workdir: Path, command: list[str], timeout: float = TIMEOUT_SECONDS
) -> RunResult:
    """Run `command` in a fresh sandbox container over `workdir`; always returns, never hangs.

    Rules:
    - Give each run a unique container name (two runs at once must not clash).
    - Run docker_command(...) with a time limit of `timeout` seconds; capture stdout and stderr
      as text (bad bytes replaced, never a crash).
    - If the time limit is hit: the container must be killed by name (stopping the local docker
      client alone leaves the container running), then return timed_out=True, exit_code=None,
      with whatever output was captured ("" if none).
    - stdout and stderr each keep only their LAST MAX_OUTPUT_CHARS characters.
    - `seconds` = wall time of the whole run.
    """
    name = f"codepair-{uuid.uuid4().hex[:12]}"  # random, so parallel runs never clash
    start = time.monotonic()
    try:
        done = subprocess.run(
            docker_command(workdir, command, name),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",  # bad bytes become "?" instead of crashing
            timeout=timeout,
            check=False,  # a failing test is a result, not an error
        )
    except subprocess.TimeoutExpired as timeout_error:
        # Python stopped waiting and killed the local `docker` client, but the container itself
        # keeps running inside Docker: kill it by name.
        subprocess.run(["docker", "kill", name], capture_output=True, check=False)
        return RunResult(
            exit_code=None,
            stdout=_tail(timeout_error.stdout),
            stderr=_tail(timeout_error.stderr),
            timed_out=True,
            seconds=time.monotonic() - start,
        )
    return RunResult(
        exit_code=done.returncode,
        stdout=_tail(done.stdout),
        stderr=_tail(done.stderr),
        timed_out=False,
        seconds=time.monotonic() - start,
    )


def _tail(output: str | bytes | None) -> str:
    """The last MAX_OUTPUT_CHARS characters as text. After a timeout, Python hands back the
    partial output as bytes (even with text=True) or None, so accept all three."""
    if output is None:
        return ""
    if isinstance(output, bytes):
        output = output.decode("utf-8", errors="replace")
    return output[-MAX_OUTPUT_CHARS:]
