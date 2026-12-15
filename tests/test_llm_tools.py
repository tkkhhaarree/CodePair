"""call_with_tools and its converters (M4 step 2). No real API calls: a fake client answers."""

import anthropic
import pytest

from app.llm import claude
from app.llm.claude import (
    LLMError,
    call_with_tools,
    to_api_messages,
    tool_results_to_api,
    turn_from_content,
)
from app.schemas import AssistantTurn, ToolCall, ToolResult, ToolResults, ToolSpec, UserText

MODEL = "claude-sonnet-5-5"
TOOLS = [
    ToolSpec(
        name="find_usages",
        description="Functions that mention a name.",
        input_schema={
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
        },
    )
]
THINKING = {"type": "thinking", "thinking": "", "signature": "sig-abc"}
TEXT = {"type": "text", "text": "Let me check the callers."}
TOOL_USE = {"type": "tool_use", "id": "toolu_1", "name": "find_usages", "input": {"name": "f"}}


def api_message(content: list[dict], stop_reason: str = "tool_use") -> anthropic.types.Message:
    """A response shaped exactly like the API's, built from plain dicts."""
    return anthropic.types.Message.model_validate(
        {
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "model": MODEL,
            "content": content,
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {
                "input_tokens": 1000,
                "output_tokens": 200,
                "cache_read_input_tokens": 3000,
                "cache_creation_input_tokens": 0,
            },
        }
    )


class FakeClient:
    """Stands in for anthropic.Anthropic: remembers the request, returns a canned response."""

    def __init__(self, response: anthropic.types.Message):
        self.response = response
        self.request: dict = {}
        self.messages = self  # so client.messages.create(...) works

    def create(self, **kwargs):
        self.request = kwargs
        return self.response


@pytest.fixture
def logged(monkeypatch) -> list[dict]:
    """Capture usage-log records instead of writing logs/llm_calls.jsonl."""
    records: list[dict] = []
    monkeypatch.setattr(claude.usage_log, "write", records.append)
    return records


def use_client(monkeypatch, response: anthropic.types.Message) -> FakeClient:
    client = FakeClient(response)
    monkeypatch.setattr(claude, "_get_client", lambda: client)
    return client


# --- tool_results_to_api (yours) ---


def test_tool_results_to_api():
    message = ToolResults(
        results=[
            ToolResult(call_id="toolu_1", output="--- a.py ---"),
            ToolResult(call_id="toolu_2", output="Not a valid name: 'x y'.", is_error=True),
        ]
    )
    assert tool_results_to_api(message) == {
        "role": "user",
        "content": [
            {
                "type": "tool_result",
                "tool_use_id": "toolu_1",
                "content": "--- a.py ---",
                "is_error": False,
            },
            {
                "type": "tool_result",
                "tool_use_id": "toolu_2",
                "content": "Not a valid name: 'x y'.",
                "is_error": True,
            },
        ],
    }


# --- converters ---


def test_turn_from_content_reads_text_calls_and_keeps_raw():
    turn = turn_from_content(api_message([THINKING, TEXT, TOOL_USE]).content)
    assert turn.text == "Let me check the callers."
    assert turn.tool_calls == [ToolCall(id="toolu_1", name="find_usages", args={"name": "f"})]
    assert turn.raw == [THINKING, TEXT, TOOL_USE]  # unchanged, thinking block included


def test_to_api_messages_whole_conversation():
    turn = AssistantTurn(text="x", tool_calls=[], raw=[THINKING, TEXT, TOOL_USE])
    results = ToolResults(results=[ToolResult(call_id="toolu_1", output="ok")])
    api = to_api_messages([UserText(text="Review this PR"), turn, results])
    assert [m["role"] for m in api] == ["user", "assistant", "user"]
    assert api[0]["content"] == "Review this PR"
    assert api[1]["content"] == [THINKING, TEXT, TOOL_USE]  # the raw blocks, not text/tool_calls
    assert api[2]["content"][0]["tool_use_id"] == "toolu_1"


# --- call_with_tools ---


def test_call_with_tools_returns_turn_and_logs(monkeypatch, logged):
    client = use_client(monkeypatch, api_message([TEXT, TOOL_USE]))
    turn, log = call_with_tools(
        agent="reviewer",
        system="You review PRs.",
        messages=[UserText(text="Review this PR")],
        tools=TOOLS,
        model=MODEL,
    )
    assert turn.tool_calls[0].name == "find_usages"
    assert log.ok and log.stop_reason == "tool_use"
    assert log.cache_read_tokens == 3000
    assert log.cost_usd == pytest.approx((1000 * 2 + 3000 * 0.10 + 200 * 10) / 1_000_000)
    assert logged == [logged[0]] and logged[0]["agent"] == "reviewer"

    sent = client.request
    assert sent["tools"][0]["name"] == "find_usages"
    assert sent["system"][0]["cache_control"] == {"type": "ephemeral"}  # tools + system cached
    assert sent["cache_control"] == {"type": "ephemeral"}  # growing conversation cached
    assert sent["messages"] == [{"role": "user", "content": "Review this PR"}]


def test_call_with_tools_final_turn_without_tools(monkeypatch, logged):
    use_client(monkeypatch, api_message([TEXT], stop_reason="end_turn"))
    turn, _ = call_with_tools(
        agent="reviewer", system="s", messages=[UserText(text="u")], tools=TOOLS, model=MODEL
    )
    assert turn.tool_calls == []
    assert turn.text == "Let me check the callers."


@pytest.mark.parametrize(
    ("stop_reason", "error"),
    [("max_tokens", "cut off"), ("refusal", "refused")],
)
def test_call_with_tools_raises_on_bad_stop(monkeypatch, logged, stop_reason, error):
    use_client(monkeypatch, api_message([TEXT], stop_reason=stop_reason))
    with pytest.raises(LLMError, match=error) as caught:
        call_with_tools(
            agent="reviewer", system="s", messages=[UserText(text="u")], tools=TOOLS, model=MODEL
        )
    assert caught.value.log.ok is False
    assert logged[0]["ok"] is False  # failed calls are logged too, with their cost
