"""Optional Langfuse tracing (app/llm/tracing.py). No network: a fake client records what is sent."""

from contextlib import contextmanager

import pytest

from app.llm import tracing
from app.llm.claude import CallLog


class FakeObservation:
    def __init__(self, fields: dict):
        self.fields = fields  # what it was opened with: name, as_type, input ...
        self.updates: list[dict] = []
        self.closed = False

    def update(self, **fields):
        self.updates.append(fields)


class FakeClient:
    """Records every observation and which one was open when it started (its parent)."""

    def __init__(self):
        self.observations: list[FakeObservation] = []
        self.parents: list[FakeObservation | None] = []
        self._open: list[FakeObservation] = []

    @contextmanager
    def start_as_current_observation(self, **fields):
        obs = FakeObservation(fields)
        self.parents.append(self._open[-1] if self._open else None)
        self.observations.append(obs)
        self._open.append(obs)
        try:
            yield obs
        finally:
            self._open.pop()
            obs.closed = True


@pytest.fixture
def client(monkeypatch) -> FakeClient:
    fake = FakeClient()
    monkeypatch.setattr(tracing, "enabled", lambda: True)
    monkeypatch.setattr(tracing, "_client", lambda: fake)
    return fake


class Tools:
    @tracing.traced("tool")
    def find_usages(self, name: str) -> str:
        return f"usages of {name}"

    @tracing.traced("tool")
    def broken(self) -> str:
        raise ValueError("boom")


def log(**changes) -> CallLog:
    base = CallLog(timestamp="t", agent="reviewer-agent", model="m", effort="medium")
    for key, value in changes.items():
        setattr(base, key, value)
    return base


# --- off (the default in tests) ---


def test_off_traced_is_a_plain_call(monkeypatch):
    monkeypatch.setattr(tracing, "_client", lambda: pytest.fail("no client when tracing is off"))
    assert Tools().find_usages("f") == "usages of f"
    assert Tools.find_usages.__name__ == "find_usages"  # functools.wraps kept the name


def test_off_helpers_do_nothing(monkeypatch):
    monkeypatch.setattr(tracing, "_client", lambda: pytest.fail("no client when tracing is off"))
    with tracing.observation("review") as obs:
        assert obs is None
    with tracing.generation(log(), input="x") as out:
        out.value = "answer"
    tracing.flush()


# --- traced (yours) ---


def test_traced_records_name_kind_input_output(client):
    assert Tools().find_usages("set_value") == "usages of set_value"
    [obs] = client.observations
    assert obs.fields["name"] == "find_usages" and obs.fields["as_type"] == "tool"
    assert obs.fields["input"] == {"args": ["set_value"], "kwargs": {}}  # `self` left out
    assert obs.updates == [{"output": "usages of set_value"}]
    assert obs.closed


def test_traced_keyword_arguments(client):
    Tools().find_usages(name="x")
    assert client.observations[0].fields["input"] == {"args": [], "kwargs": {"name": "x"}}


def test_traced_error_still_closes_the_observation(client):
    with pytest.raises(ValueError):
        Tools().broken()
    assert client.observations[0].closed


def test_traced_nests_under_the_open_observation(client):
    with tracing.observation("review", "agent") as review:
        Tools().find_usages("f")
    assert client.parents == [None, review]


# --- generation ---


def test_generation_takes_tokens_and_cost_from_the_log(client):
    call = log()
    with tracing.generation(call, input={"user": "hi"}) as out:
        call.input_tokens, call.output_tokens, call.cache_read_tokens = 100, 20, 50
        call.cost_usd = 0.0123
        out.value = {"text": "hello"}
    [gen] = client.observations
    assert gen.fields["as_type"] == "generation" and gen.fields["model"] == "m"
    assert gen.fields["name"] == "reviewer-agent"
    [update] = gen.updates
    assert update["output"] == {"text": "hello"}
    assert update["usage_details"]["input"] == 100 and update["usage_details"]["output"] == 20
    assert update["usage_details"]["cache_read_input_tokens"] == 50
    assert update["cost_details"] == {"total": 0.0123}
    assert update["level"] == "DEFAULT"


def test_generation_marks_a_failed_call(client):
    call = log()
    with pytest.raises(RuntimeError), tracing.generation(call, input="x"):
        call.ok, call.error = False, "model refused"
        raise RuntimeError("raised by the wrapper")
    [update] = client.observations[0].updates
    assert update["level"] == "ERROR" and update["status_message"] == "model refused"


# --- call_input ---


def test_call_input_keeps_plain_data_only():
    assert tracing.call_input((object(), "a", None, [1, 2]), {"k": {"x": 1}}) == {
        "args": ["a", None, [1, 2]],
        "kwargs": {"k": {"x": 1}},
    }
