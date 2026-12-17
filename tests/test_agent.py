"""Reviewer agent graph (M4 step 3). No API, no database: a fake LLM plays a scripted conversation."""

import time

import pytest

from app.llm import CallLog
from app.reviewer import agent
from app.reviewer.agent import (
    MAX_SECONDS,
    MAX_STEPS,
    MAX_TOKENS,
    WRAP_UP_NOTE,
    answer_wrap_up,
    over_limit,
    run_agent,
    run_tool,
    should_continue,
    submit,
)
from app.schemas import AssistantTurn, ToolCall, ToolResults, UserText

REVIEW = {
    "summary": "One bug.",
    "comments": [
        {
            "file": "pkg/a.py",
            "line": 3,
            "severity": "major",
            "category": "logic-bug",
            "message": "Off by one.",
            "suggested_fix": None,
        }
    ],
}


class FakeTools:
    def read_file(self, path, start=1, end=None):
        return f"--- {path} (PR version) ---"

    def find_definition(self, name):
        return f"definition of {name}"

    def find_usages(self, name):
        return f"usages of {name}"

    def get_tests_for(self, name):
        return f"tests of {name}"

    def search_code(self, query):
        return f"code like {query}"


def call(name: str, args: dict, id: str = "t1") -> ToolCall:
    return ToolCall(id=id, name=name, args=args)


def turn(*calls: ToolCall, text: str = "") -> AssistantTurn:
    return AssistantTurn(text=text, tool_calls=list(calls))


class FakeLLM:
    """Replies with the scripted turns in order; remembers what each call was offered."""

    def __init__(self, *turns: AssistantTurn):
        self.turns = list(turns)
        self.calls: list[dict] = []

    def __call__(self, **kwargs):
        self.calls.append(kwargs)
        reply = self.turns.pop(0)
        log = CallLog(
            timestamp="t", agent="a", model="m", effort="medium", input_tokens=100, output_tokens=10
        )
        return reply, log


def state(**changes) -> dict:
    base = {
        "messages": [UserText(text="PR"), turn(call("find_usages", {"name": "f"}))],
        "logs": [],
        "steps": 1,
        "tokens": 0,
        "started": time.monotonic(),
        "review": None,
    }
    return base | changes  # | merges two dicts; the right one wins


def run(llm: FakeLLM):
    return run_agent(FakeTools(), "PR", model="m", effort="medium", llm=llm)


# --- over_limit (yours) ---


def test_over_limit_false_at_start():
    assert over_limit(state()) is False


@pytest.mark.parametrize(
    "changes",
    [
        {"steps": MAX_STEPS},
        {"tokens": MAX_TOKENS},
        {"started": time.monotonic() - MAX_SECONDS - 1},
    ],
)
def test_over_limit_true(changes):
    assert over_limit(state(**changes)) is True


# --- should_continue (yours) ---


def test_should_continue_runs_tools():
    assert should_continue(state()) == "tools"


def test_should_continue_wraps_up_without_tool_calls():
    assert should_continue(state(messages=[UserText(text="PR"), turn(text="Looks fine.")])) == (
        "wrap_up"
    )


def test_should_continue_wraps_up_at_limit():
    assert should_continue(state(steps=MAX_STEPS)) == "wrap_up"


def test_should_continue_lets_it_submit_at_limit():
    last = turn(call("submit_review", REVIEW))
    assert should_continue(state(steps=MAX_STEPS, messages=[UserText(text="PR"), last])) == (
        "tools"
    )


# --- tools node helpers ---


def test_run_tool_dispatches():
    result = run_tool(FakeTools(), call("find_definition", {"name": "register"}, id="x"))
    assert result.call_id == "x"
    assert result.output == "definition of register"
    assert result.is_error is False


def test_run_tool_unknown_tool():
    result = run_tool(FakeTools(), call("delete_repo", {}))
    assert result.is_error and "Unknown tool" in result.output


def test_run_tool_bad_arguments():
    result = run_tool(FakeTools(), call("find_usages", {"nam": "f"}))
    assert result.is_error and "Bad arguments" in result.output


def test_submit_valid_and_invalid():
    review, result = submit(REVIEW)
    assert review is not None and review.comments[0].line == 3
    assert not result.is_error

    review, result = submit({"summary": "x"})  # comments missing
    assert review is None
    assert result.is_error and "comments" in result.output


# --- whole graph ---


def test_agent_looks_up_then_submits():
    llm = FakeLLM(
        turn(call("find_usages", {"name": "set_value"}), text="Check callers."),
        turn(call("submit_review", REVIEW, id="t2")),
    )
    result = run(llm)
    assert result.review is not None and result.review.summary == "One bug."
    assert result.steps == 2 and result.wrapped_up is False
    kinds = [m.kind for m in result.messages]
    assert kinds == ["user_text", "assistant", "tool_results", "assistant", "tool_results"]
    assert result.messages[2].results[0].output == "usages of set_value"
    # the 2nd call saw the tool result: the conversation grows step by step
    assert len(llm.calls[1]["messages"]) == 3
    assert len(result.logs) == 2


def test_agent_without_submit_is_wrapped_up():
    llm = FakeLLM(turn(text="Looks fine to me."), turn(call("submit_review", REVIEW)))
    result = run(llm)
    assert result.review is not None and result.wrapped_up is True
    # the wrap-up offers the same tools as every step (thinking blocks are tied to the list)
    assert llm.calls[1]["tools"] == llm.calls[0]["tools"] == agent.TOOLS
    assert llm.calls[1]["messages"][-1] == UserText(text=WRAP_UP_NOTE)


def test_agent_hits_step_limit():
    lookups = [turn(call("find_usages", {"name": "f"}))] * MAX_STEPS  # never submits by itself
    llm = FakeLLM(*lookups, turn(call("submit_review", REVIEW)))  # the last one = wrap-up reply
    result = run(llm)
    assert len(llm.calls) == MAX_STEPS + 1  # MAX_STEPS agent steps + 1 wrap-up
    assert result.wrapped_up is True and result.review is not None
    # the last agent turn's tool call was answered ("not run") before the wrap-up note
    sent = llm.calls[-1]["messages"]
    assert isinstance(sent[-2], ToolResults) and sent[-2].results[0].is_error


def test_invalid_submit_gets_a_second_chance():
    llm = FakeLLM(
        turn(call("submit_review", {"summary": "x"})),
        turn(call("submit_review", REVIEW, id="t2")),
    )
    result = run(llm)
    assert result.review is not None and result.steps == 2
    assert result.messages[2].results[0].is_error  # the model was told what was wrong


def test_wrap_up_without_submit_gives_no_review():
    llm = FakeLLM(turn(text="Fine."), turn(text="Still fine."))
    result = run(llm)
    assert result.review is None and result.wrapped_up is True


def test_wrap_up_answers_every_call_and_runs_only_submit():
    llm = FakeLLM(
        turn(text="Fine."),
        turn(call("read_file", {"path": "pkg/a.py"}), call("submit_review", REVIEW, id="t2")),
    )
    result = run(llm)
    assert result.review is not None and result.wrapped_up is True
    answered = result.messages[-1]
    assert isinstance(answered, ToolResults)
    assert [r.call_id for r in answered.results] == ["t1", "t2"]
    assert answered.results[0].is_error and answered.results[0].output.startswith("Not run")
    assert not answered.results[1].is_error


def test_wrap_up_with_another_tool_only_gives_no_review():
    llm = FakeLLM(turn(text="Fine."), turn(call("find_usages", {"name": "f"})))
    result = run(llm)
    assert result.review is None and result.wrapped_up is True
    assert result.messages[-1].results[0].is_error  # answered, not run


# --- answer_wrap_up (yours) ---


def test_answer_wrap_up_valid_submit():
    review, results = answer_wrap_up(turn(call("submit_review", REVIEW, id="s")))
    assert review is not None and review.summary == "One bug."
    assert len(results) == 1 and results[0].call_id == "s" and not results[0].is_error


def test_answer_wrap_up_invalid_submit():
    review, results = answer_wrap_up(turn(call("submit_review", {"summary": "x"}, id="s")))
    assert review is None
    assert results[0].call_id == "s" and results[0].is_error


def test_answer_wrap_up_other_tool_is_not_run():
    review, results = answer_wrap_up(turn(call("read_file", {"path": "a.py"}, id="r")))
    assert review is None
    assert results[0].call_id == "r" and results[0].is_error
    assert results[0].output.startswith("Not run")


def test_answer_wrap_up_no_calls():
    assert answer_wrap_up(turn(text="Fine.")) == (None, [])


def test_tool_list_is_what_the_graph_offers():
    llm = FakeLLM(turn(call("submit_review", REVIEW)))
    run(llm)
    assert llm.calls[0]["tools"] == agent.TOOLS
