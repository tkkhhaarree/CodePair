"""needed_seen: which labelled chunks the agent saw, and when (M4 step 5)."""

from app.schemas import AssistantTurn, ToolCall, ToolResult, ToolResults, UserText
from evals.trace import needed_seen

INIT = "src/pkg/schema.py::Schema.__init__"
COPY = "src/pkg/fields.py::Field.__deepcopy__"
NEEDED = {INIT: (100, 119), COPY: (40, 43)}  # 20 lines, 4 lines


def call(id: str, name: str = "find_usages") -> ToolCall:
    return ToolCall(id=id, name=name, args={})


def asks(*ids: str) -> AssistantTurn:
    return AssistantTurn(tool_calls=[call(i) for i in ids])


def results(*outputs: str, error: bool = False) -> ToolResults:
    return ToolResults(
        results=[
            ToolResult(call_id=f"c{i}", output=out, is_error=error)
            for i, out in enumerate(outputs)
        ]
    )


def chunk_block(path: str, start: int, end: int, qualname: str) -> str:
    body = "\n".join(f"{n:>5} | code" for n in range(start, end + 1))
    return f"--- {path} lines {start}-{end} ({qualname}) ---\n{body}"


def file_block(path: str, start: int, end: int) -> str:
    body = "\n".join(f"{n:>5} | code" for n in range(start, end + 1))
    return f"--- {path} (PR version) ---\n{body}"


def test_nothing_fetched():
    assert needed_seen([UserText(text="PR")], NEEDED) == {}


def test_index_result_with_several_chunks():
    other = chunk_block("src/pkg/a.py", 1, 3, "helper")
    init = chunk_block("src/pkg/schema.py", 100, 119, "Schema.__init__")
    messages = [UserText(text="PR"), asks("c0"), results(other + "\n\n" + init)]
    assert needed_seen(messages, NEEDED) == {INIT: 1}


def test_steps_are_counted_by_agent_turns_and_first_sighting_wins():
    init = chunk_block("src/pkg/schema.py", 100, 119, "Schema.__init__")
    copy = chunk_block("src/pkg/fields.py", 40, 43, "Field.__deepcopy__")
    messages = [
        UserText(text="PR"),
        asks("c0"),
        results("No usages of 'x' found."),  # step 1: nothing
        asks("c0"),
        results(init),  # step 2
        asks("c0", "c1"),
        results(copy, init),  # step 3: init again (still step 2), copy is new
    ]
    assert needed_seen(messages, NEEDED) == {INIT: 2, COPY: 3}


def test_same_qualname_in_another_file_is_not_a_match():
    lookalike = chunk_block("src/pkg/other.py", 100, 119, "Schema.__init__")
    messages = [UserText(text="PR"), asks("c0"), results(lookalike)]
    assert needed_seen(messages, NEEDED) == {}


def test_read_file_covering_at_least_half_counts():
    messages = [
        UserText(text="PR"),
        asks("c0"),
        results(file_block("src/pkg/schema.py", 110, 160)),  # covers 110-119 = 10 of 20 lines
    ]
    assert needed_seen(messages, NEEDED) == {INIT: 1}


def test_read_file_covering_less_than_half_does_not_count():
    messages = [
        UserText(text="PR"),
        asks("c0"),
        results(file_block("src/pkg/schema.py", 111, 160)),  # 111-119 = 9 of 20 lines
    ]
    assert needed_seen(messages, NEEDED) == {}


def test_read_file_of_another_file_does_not_count():
    messages = [UserText(text="PR"), asks("c0"), results(file_block("src/pkg/other.py", 1, 200))]
    assert needed_seen(messages, NEEDED) == {}


def test_read_file_path_with_dot_slash():
    messages = [UserText(text="PR"), asks("c0"), results(file_block("./src/pkg/fields.py", 1, 60))]
    assert needed_seen(messages, NEEDED) == {COPY: 1}


def test_error_results_show_nothing():
    init = chunk_block("src/pkg/schema.py", 100, 119, "Schema.__init__")
    messages = [UserText(text="PR"), asks("c0"), results(init, error=True)]
    assert needed_seen(messages, NEEDED) == {}


def test_wrap_up_messages_do_not_break_counting():
    copy = chunk_block("src/pkg/fields.py", 40, 43, "Field.__deepcopy__")
    messages = [
        UserText(text="PR"),
        asks("c0"),
        results(copy),  # step 1
        asks("c0"),
        results("Not run: limit reached.", error=True),
        UserText(text="You have no steps left. Call submit_review now."),
        AssistantTurn(tool_calls=[call("c9", "submit_review")]),
    ]
    assert needed_seen(messages, NEEDED) == {COPY: 1}
