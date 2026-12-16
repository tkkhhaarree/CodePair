"""Read an agent's conversation after a run: what did it actually look at? (M4 step 5)

Used only by the eval: the needed-chunk labels come from evals/prs/*.json, which the agent never
sees. The question it answers: did the agent catch a cross-file bug because it fetched the code
that shows the bug, or without seeing it (e.g. from memory of public marshmallow)?
"""

import re

from app.schemas import AssistantTurn, Message, ToolResults

# The three kinds of lines to recognise in a tool result's text. re.MULTILINE makes ^ and $
# mean start / end of each LINE (not of the whole text), since one output holds many lines.

# Index tool chunk header, e.g. "--- src/pkg/a.py lines 10-20 (Schema.__init__) ---".
# findall() -> [(path, qualname), ...], one tuple per header in the text.
CHUNK_HEADER = re.compile(r"^--- (\S+) lines \d+-\d+ \((.+)\) ---$", re.MULTILINE)

# read_file header, e.g. "--- src/pkg/a.py (PR version) ---". It is the first line of the output:
# FILE_HEADER.match(text) -> a match object or None; .group(1) = the path.
FILE_HEADER = re.compile(r"^--- (\S+) \(PR version\) ---$", re.MULTILINE)

# A numbered code line, e.g. "  380 |     def __init__(".
# findall() -> ["380", "381", ...]: strings, so convert them with int().
NUMBERED_LINE = re.compile(r"^\s*(\d+) \| ", re.MULTILINE)


def chunks_in(output: str, needed: dict[str, tuple[int, int]]) -> set[str]:
    """The needed chunks that one tool result shows (its output text)."""
    found: set[str] = set()

    # Case 1: an index tool's result. Each chunk has a header naming it.
    for path, qualname in CHUNK_HEADER.findall(output):
        found.add(f"{path}::{qualname}")

    # Case 2: a read_file result. No chunk names, only a file path and line numbers.
    file_header = FILE_HEADER.match(output)
    if file_header:
        path = file_header.group(1).removeprefix("./")
        shown = {int(n) for n in NUMBERED_LINE.findall(output)}  # a set of line numbers
        for chunk_id, (start, end) in needed.items():
            chunk_path = chunk_id.split("::")[0]
            if chunk_path != path:
                continue  # a chunk of another file
            chunk_lines = set(range(start, end + 1))
            covered = len(shown & chunk_lines)  # & = lines in both sets
            if covered * 2 >= len(chunk_lines):  # at least half
                found.add(chunk_id)

    return found & needed.keys()  # keep only the needed ones


def needed_seen(messages: list[Message], needed: dict[str, tuple[int, int]]) -> dict[str, int]:
    """Which needed chunks appeared in the agent's tool results, and the step it first saw each.

    needed:  chunk id ("path::qualname") -> (start_line, end_line), from the index (code BEFORE
             the PR), e.g. {"src/pkg/schema.py::Schema.__init__": (380, 455)}.
    Returns: {chunk id: step} for the needed chunks it saw; chunks it never saw are left out.

    Rules:
    - Step k = the tool results that answer the agent's k-th turn (an AssistantTurn); the first
      turn's results are step 1. If it saw a chunk several times, keep the first step.
    - Index tools (find_definition, find_usages, get_tests_for, search_code) show each chunk under
      a header line "--- {path} lines {a}-{b} ({qualname}) ---"; that chunk's id is
      "{path}::{qualname}". One result can hold several chunks.
    - read_file shows "--- {path} (PR version) ---" followed by numbered lines "   12 | code".
      It counts as seeing a needed chunk of that file if the lines shown cover at least half of
      the chunk's lines (start..end, inclusive). The PR may have shifted line numbers a little;
      the half rule is the tolerance. The path is as the agent typed it: "./src/x.py" means
      "src/x.py".
    - Results with is_error=True showed nothing.
    """
    seen: dict[str, int] = {}
    step = 0
    for message in messages:
        if isinstance(message, AssistantTurn):
            step += 1  # the agent's next turn: the results after it belong to this step
        elif isinstance(message, ToolResults):
            for result in message.results:
                if result.is_error:
                    continue  # an error showed no code
                for chunk_id in chunks_in(result.output, needed):
                    if chunk_id not in seen:  # keep the FIRST step it was seen
                        seen[chunk_id] = step
        # UserText (the PR, the wrap-up note) holds no tool output: nothing to do
    return seen
