"""The reviewer agent (M4): a LangGraph loop where the model looks things up with tools.

    START -> agent --should_continue--> tools --after_tools--> agent (loop)
                   +-> wrap_up -> END          +-> END       (review submitted)
                                               +-> wrap_up   (limit reached)

- agent:   one LLM step (call_with_tools): the model reads everything so far and replies with
           text and/or tool calls.
- tools:   our code runs the calls (app/tools/repo.py). submit_review is a tool too: its
           arguments are the final ReviewResult, so calling it ends the review.
- wrap_up: no tool calls left, or a limit hit, but no review yet: one last call where only
           submit_review is offered, with a note to submit what it has (option A).

LangGraph passes one `state` dict between the nodes. A node returns only the keys it changes;
for `messages` and `logs` it returns NEW items and LangGraph appends them (see ReviewState).
"""

import operator
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Annotated, Any, Literal, Protocol, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from app.llm import CallLog, call_with_tools
from app.reviewer.prompt import AGENT_SYSTEM_PROMPT
from app.schemas import (
    AssistantTurn,
    Message,
    ReviewResult,
    ToolCall,
    ToolResult,
    ToolResults,
    ToolSpec,
    UserText,
)

# Limits on every loop (CLAUDE.md). A "step" = one LLM call by the agent node.
MAX_STEPS = 8
MAX_TOKENS = 300_000  # all tokens of all steps: input (cached or not) + output
MAX_SECONDS = 180.0

WRAP_UP_NOTE = (
    "You have no steps left. Call submit_review now with what you have found so far; "
    "other tools will not run. Only report problems you are confident about."
)


def _name_tool(name: str, description: str) -> ToolSpec:
    """A tool whose only argument is one identifier."""
    return ToolSpec(
        name=name,
        description=description,
        input_schema={
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "One identifier, e.g. set_value"}
            },
            "required": ["name"],
        },
    )


# The descriptions are prompts: the model picks tools by reading them.
SUBMIT_REVIEW = ToolSpec(
    name="submit_review",
    description=(
        "Submit your final review: a short summary and your comments (an empty list if the PR "
        "is fine). Call it once, at the end. It ends the review."
    ),
    input_schema=ReviewResult.model_json_schema(),
)

TOOLS: list[ToolSpec] = [
    ToolSpec(
        name="read_file",
        description=(
            "Read a file of the repository as it is AFTER this PR (new line numbers). Give a "
            "repo-relative path; optionally a line range. Returns at most 200 numbered lines."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "e.g. src/pkg/fields.py"},
                "start": {"type": "integer", "description": "First line, 1-based (default 1)"},
                "end": {"type": "integer", "description": "Last line, inclusive (default: end)"},
            },
            "required": ["path"],
        },
    ),
    _name_tool(
        "find_definition",
        "Where a function, method or class is defined, with its code. Searches the repository "
        "as it was BEFORE this PR (old line numbers).",
    ),
    _name_tool(
        "find_usages",
        "Functions and methods whose code mentions the name: callers first, then tests. Searches "
        "the repository as it was BEFORE this PR. Matches the word, so same-named things also "
        "appear.",
    ),
    _name_tool(
        "get_tests_for",
        "Test functions that mention the name, as they were BEFORE this PR.",
    ),
    ToolSpec(
        name="search_code",
        description=(
            "Find code by meaning: describe what you look for in English, or paste a snippet. "
            "Searches the repository as it was BEFORE this PR. Use find_definition or "
            "find_usages instead when you know the exact name."
        ),
        input_schema={
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    ),
    SUBMIT_REVIEW,
]


class Tools(Protocol):
    """What the tools node needs: app/tools/repo.py's RepoTools, or a fake in tests.

    A Protocol describes a shape ("anything with these methods"), not a parent class.
    """

    def read_file(self, path: str, start: int = 1, end: int | None = None) -> str: ...
    def find_definition(self, name: str) -> str: ...
    def find_usages(self, name: str) -> str: ...
    def get_tests_for(self, name: str) -> str: ...
    def search_code(self, query: str) -> str: ...


class ReviewState(TypedDict):
    """Everything the nodes share. `Annotated[list, operator.add]` tells LangGraph: when a node
    returns this key, ADD its items to the list instead of replacing it."""

    messages: Annotated[list[Message], operator.add]
    logs: Annotated[list[CallLog], operator.add]
    steps: int  # LLM calls so far
    tokens: int  # tokens used so far, all steps
    started: float  # time.monotonic() at the start
    review: ReviewResult | None  # set when submit_review succeeds


# An LLM step: same signature as app.llm.call_with_tools (tests pass a fake).
LLMStep = Callable[..., tuple[AssistantTurn, CallLog]]


def _tokens(log: CallLog) -> int:
    return log.input_tokens + log.cache_read_tokens + log.cache_write_tokens + log.output_tokens


def over_limit(state: ReviewState) -> bool:
    """True if any limit is reached: steps, tokens or time."""
    return (
        state["steps"] >= MAX_STEPS
        or state["tokens"] >= MAX_TOKENS
        or time.monotonic() - state["started"] > MAX_SECONDS
    )


def should_continue(state: ReviewState) -> Literal["tools", "wrap_up"]:
    """After the model's turn: run its tool calls, or wrap up (no calls, or a limit reached)."""
    if len(state["messages"][-1].tool_calls) == 0:
        return "wrap_up"
    tool_calls = state["messages"][-1].tool_calls
    for tool_call in tool_calls:
        if tool_call.name == "submit_review":
            return "tools"
    return "wrap_up" if over_limit(state) else "tools"


def after_tools(state: ReviewState) -> Literal["agent", "wrap_up", "end"]:
    """After running tools: stop if the review was submitted, else back to the model."""
    if state["review"] is not None:
        return "end"
    return "wrap_up" if over_limit(state) else "agent"


def submit(args: dict[str, Any]) -> tuple[ReviewResult | None, ToolResult]:
    """Check submit_review's arguments. Bad ones go back to the model as an error to fix."""
    try:
        review = ReviewResult.model_validate(args)
    except ValidationError as e:
        problems = "; ".join(
            f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors()
        )
        return None, ToolResult(call_id="", output=f"Invalid review: {problems}", is_error=True)
    return review, ToolResult(call_id="", output="Review submitted.")


def answer_wrap_up(turn: AssistantTurn) -> tuple[ReviewResult | None, list[ToolResult]]:
    """The wrap-up reply's calls -> (the review, if one is valid; one result per call).

    The wrap-up offers every tool (the model's thinking blocks are tied to the tool list, so
    it must not change), but only submit_review is acted on. Answering every call keeps the
    saved conversation complete: no call is left without a result.
    """
    review = None
    results: list[ToolResult] = []
    for call in turn.tool_calls:
        if call.name == "submit_review":
            found, result = submit(call.args)
            result.call_id = call.id
            if found is not None:  # a later invalid submit can't wipe out a valid one
                review = found
        else:
            result = ToolResult(
                call_id=call.id,
                output="Not run: wrap-up accepts only submit_review.",
                is_error=True,
            )
        results.append(result)
    return review, results


def run_tool(tools: Tools, call: ToolCall) -> ToolResult:
    """Run one tool call (not submit_review). Bad arguments come back as an error result."""
    functions: dict[str, Callable[..., str]] = {
        "read_file": tools.read_file,
        "find_definition": tools.find_definition,
        "find_usages": tools.find_usages,
        "get_tests_for": tools.get_tests_for,
        "search_code": tools.search_code,
    }
    if call.name not in functions:
        return ToolResult(call_id=call.id, output=f"Unknown tool: {call.name!r}.", is_error=True)
    try:
        output = functions[call.name](**call.args)  # ** = pass the dict as keyword arguments
    except TypeError as e:  # missing / unexpected / wrongly typed arguments
        return ToolResult(call_id=call.id, output=f"Bad arguments: {e}", is_error=True)
    return ToolResult(call_id=call.id, output=output)


def build_graph(tools: Tools, *, model: str, effort: str, llm: LLMStep = call_with_tools):
    """The compiled graph for one review. `llm` is swappable so tests need no API."""

    def step(state: ReviewState, offered: Sequence[ToolSpec]) -> tuple[AssistantTurn, CallLog]:
        return llm(
            agent="reviewer-agent",
            system=AGENT_SYSTEM_PROMPT,
            messages=state["messages"],
            tools=offered,
            model=model,
            effort=effort,
        )

    def agent(state: ReviewState) -> dict:
        turn, log = step(state, TOOLS)
        return {
            "messages": [turn],
            "logs": [log],
            "steps": state["steps"] + 1,
            "tokens": state["tokens"] + _tokens(log),
        }

    def run_tools(state: ReviewState) -> dict:
        turn = state["messages"][-1]
        review = None
        results: list[ToolResult] = []
        for call in turn.tool_calls:
            if call.name == "submit_review":
                review, result = submit(call.args)
                result.call_id = call.id
            else:
                result = run_tool(tools, call)
            results.append(result)
        return {"messages": [ToolResults(results=results)], "review": review}

    def wrap_up(state: ReviewState) -> dict:
        new: list[Message] = []
        last = state["messages"][-1]
        if isinstance(last, AssistantTurn) and last.tool_calls:
            # Every tool call must get a result before the next call, even ones we skip.
            skipped = [
                ToolResult(call_id=c.id, output="Not run: limit reached.", is_error=True)
                for c in last.tool_calls
            ]
            new.append(ToolResults(results=skipped))
        new.append(UserText(text=WRAP_UP_NOTE))
        # Same tool list as every other step: a changed list invalidates the thinking blocks.
        turn, log = step({**state, "messages": state["messages"] + new}, TOOLS)
        review, results = answer_wrap_up(turn)
        answered = [ToolResults(results=results)] if results else []
        return {
            "messages": [*new, turn, *answered],
            "logs": [log],
            "steps": state["steps"] + 1,
            "tokens": state["tokens"] + _tokens(log),
            "review": review,
        }

    graph = StateGraph(ReviewState)
    graph.add_node("agent", agent)
    graph.add_node("tools", run_tools)
    graph.add_node("wrap_up", wrap_up)
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", "wrap_up": "wrap_up"})
    graph.add_conditional_edges(
        "tools", after_tools, {"agent": "agent", "wrap_up": "wrap_up", "end": END}
    )
    graph.add_edge("wrap_up", END)
    return graph.compile()


@dataclass
class AgentResult:
    review: ReviewResult | None  # None: no valid review even after wrap-up
    messages: list[Message]  # the whole conversation (for the UI and debugging)
    logs: list[CallLog]  # one per LLM call
    steps: int
    wrapped_up: bool  # True: ended by the wrap-up call, not by the agent's own submit


def run_agent(
    tools: Tools, user_message: str, *, model: str, effort: str, llm: LLMStep = call_with_tools
) -> AgentResult:
    """Run the agent on one PR (user_message = the PR as built by prompt.build_user_message)."""
    graph = build_graph(tools, model=model, effort=effort, llm=llm)
    start: ReviewState = {
        "messages": [UserText(text=user_message)],
        "logs": [],
        "steps": 0,
        "tokens": 0,
        "started": time.monotonic(),
        "review": None,
    }
    # recursion_limit = LangGraph's own cap on node runs; ours (MAX_STEPS) is lower.
    final = graph.invoke(start, config={"recursion_limit": 4 * MAX_STEPS})
    wrapped = any(isinstance(m, UserText) and m.text == WRAP_UP_NOTE for m in final["messages"])
    return AgentResult(final["review"], final["messages"], final["logs"], final["steps"], wrapped)
