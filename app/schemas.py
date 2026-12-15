"""Data shapes shared by the agents.

The reviewer must answer in exactly these shapes (structured output), so the
rest of the code never has to parse free text.
"""

from typing import Any, Literal

from pydantic import BaseModel, Field

# A Literal type allows only these exact strings (like a TypeScript union type).
Severity = Literal["critical", "major", "minor", "nit"]

Category = Literal[
    "logic-bug",
    "edge-case",
    "error-handling",
    "breaking-change",
    "security",
    "performance",
    "design",
    "tests",
    "other",
]


class ReviewComment(BaseModel):
    """One comment the reviewer leaves on one line of the diff."""

    file: str = Field(description="File path exactly as in the diff header, e.g. src/pkg/mod.py")
    line: int = Field(description="Line number in the NEW version of the file. Must be a line shown in the diff.")
    severity: Severity = Field(description="critical = wrong results or crash; nit = style only")
    category: Category
    message: str = Field(description="What is wrong, and a concrete input or case where it fails.")
    suggested_fix: str | None = Field(description="Short code or description of the fix, or null.")


class JudgeVerdict(BaseModel):
    """The eval judge's answer to one yes/no question.

    `reason` comes BEFORE `yes` on purpose: the model writes fields in order, so it
    reasons first and decides second (instead of deciding, then justifying).
    """

    reason: str = Field(description="One or two sentences explaining the decision.")
    yes: bool = Field(description="The answer to the question asked.")


class ReviewResult(BaseModel):
    """Everything the reviewer returns for one PR."""

    summary: str = Field(description="One or two sentences on the PR overall.")
    comments: list[ReviewComment]


ChunkKind = Literal["module", "class", "function", "method", "window"]


class CodeChunk(BaseModel):
    """One searchable piece of a repo: a function, a method, a class outline or a file outline.

    `window` = a plain block of lines, used for files in a language we have no parser entry for.
    """

    id: str  # unique: "<path>::<qualname>", e.g. "src/pkg/fields.py::String._deserialize"
    path: str  # repo-relative, forward slashes
    language: str  # "python", or "text" for the line-window fallback
    kind: ChunkKind
    qualname: str  # "String._deserialize", "register", "<module>", "lines 1-60"
    start_line: int  # 1-based, inclusive, in the original file
    end_line: int
    text: str  # what gets embedded, searched and shown to the LLM


class SearchHit(BaseModel):
    """One search result: a chunk and how well it matched (higher = better; scale depends on
    the search method, so scores from different methods can't be compared directly)."""

    chunk: CodeChunk
    score: float


# --- Agent conversation (M4) ---
# Our own message types, so the agents, the graph and the UI never see a provider's format.
# app/llm/ converts them to the API's format just before each call.


class ToolSpec(BaseModel):
    """A tool the model may call: its name, what it does (the model reads this) and its args."""

    name: str
    description: str
    input_schema: dict[str, Any]  # JSON Schema of the arguments


class ToolCall(BaseModel):
    """One tool call the model asked for."""

    id: str  # given by the API; the matching ToolResult must repeat it
    name: str
    args: dict[str, Any]


class ToolResult(BaseModel):
    """Our answer to one ToolCall."""

    call_id: str  # = ToolCall.id
    output: str
    is_error: bool = False  # True: the call failed (bad args, unknown tool), output says why


class UserText(BaseModel):
    """Plain text from our side, e.g. the PR to review."""

    kind: Literal["user_text"] = "user_text"
    text: str


class AssistantTurn(BaseModel):
    """One reply from the model: what it said, and the tools it wants run (maybe none)."""

    kind: Literal["assistant"] = "assistant"
    text: str = ""
    tool_calls: list[ToolCall] = []
    # The API's content blocks exactly as returned (thinking blocks included). Only app/llm/
    # reads it: it is sent back unchanged on the next call.
    raw: list[dict[str, Any]] = []


class ToolResults(BaseModel):
    """The results of all the tool calls in the previous AssistantTurn, in one message."""

    kind: Literal["tool_results"] = "tool_results"
    results: list[ToolResult]


# `|` between classes = "one of these" (a union type).
Message = UserText | AssistantTurn | ToolResults
