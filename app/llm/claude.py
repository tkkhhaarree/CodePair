"""Claude implementation of call_structured and call_with_tools.

The only file that imports `anthropic`.

To switch provider, write another module with the same call_structured() and
call_with_tools() signatures and change the import in app/llm/__init__.py.
"""

import time
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any, Literal

import anthropic
from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError

from app.llm import tracing, usage_log
from app.llm.pricing import cost_usd
from app.schemas import (
    AssistantTurn,
    Message,
    ToolCall,
    ToolResults,
    ToolSpec,
    UserText,
)

Effort = Literal["low", "medium", "high", "xhigh", "max"]


@dataclass
class CallLog:
    """What we record about every call, successful or not."""

    timestamp: str
    agent: str
    model: str
    effort: str
    input_tokens: int = 0
    output_tokens: int = 0  # includes the model's thinking tokens
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    cost_usd: float | None = 0.0
    latency_s: float = 0.0
    stop_reason: str | None = None
    ok: bool = True
    error: str | None = None


class LLMError(Exception):
    """The call did not produce a valid object. `.log` says what it cost and why."""

    def __init__(self, message: str, log: CallLog):
        super().__init__(message)
        self.log = log


_client: anthropic.Anthropic | None = None


def _get_client() -> anthropic.Anthropic:
    """Create the client once, on first use (reads ANTHROPIC_API_KEY from .env)."""
    global _client
    if _client is None:
        load_dotenv()
        # The SDK retries 429/5xx errors twice by itself.
        # open_telemetry=False: the SDK's own spans would show every call twice in Langfuse
        # (next to our tracing.generation) and count its cost twice.
        _client = anthropic.Anthropic(open_telemetry=False)
    return _client


def _record_usage(log: CallLog, response: anthropic.types.Message, start: float) -> None:
    """Copy tokens, cost, latency and stop reason from a response into the log."""
    log.latency_s = round(time.perf_counter() - start, 2)
    usage = response.usage
    log.input_tokens = usage.input_tokens
    log.output_tokens = usage.output_tokens
    log.cache_read_tokens = usage.cache_read_input_tokens or 0
    log.cache_write_tokens = usage.cache_creation_input_tokens or 0
    log.cost_usd = cost_usd(
        log.model,
        log.input_tokens,
        log.output_tokens,
        log.cache_write_tokens,
        log.cache_read_tokens,
    )
    log.stop_reason = response.stop_reason


# [T: BaseModel] makes this a generic function (TypeScript: <T extends BaseModel>).
# T = whatever Pydantic class the caller passes: pass ReviewResult, get a ReviewResult back.
def call_structured[T: BaseModel](
    *,
    agent: str,
    system: str,
    user: str,
    output_type: type[T],
    model: str,
    max_tokens: int = 16000,
    effort: Effort = "medium",
) -> tuple[T, CallLog]:
    """Ask the model for an answer shaped like `output_type`. Every call is logged.

    Returns (parsed object, log). Raises LLMError if the call fails, is cut off,
    is refused, or does not validate - after logging it.
    """
    log = CallLog(
        timestamp=datetime.now(UTC).isoformat(timespec="seconds"),
        agent=agent,
        model=model,
        effort=effort,
    )
    # Same conversion messages.parse() does internally: Pydantic class -> the
    # JSON Schema dialect the API accepts. The API then constrains decoding to it.
    schema = anthropic.transform_schema(output_type.model_json_schema())

    with tracing.generation(log, input={"system": system, "user": user}) as out:
        start = time.perf_counter()
        try:
            response = _get_client().messages.create(
                model=model,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
                output_config={
                    "effort": effort,
                    "format": {"type": "json_schema", "schema": schema},
                },
            )
        except anthropic.APIError as e:  # network, auth, rate limit, bad request...
            log.latency_s = round(time.perf_counter() - start, 2)
            log.ok, log.error = False, f"{type(e).__name__}: {e}"
            usage_log.write(asdict(log))
            raise LLMError(f"API call failed: {log.error}", log) from e

        # 1. Record usage and cost first, so even failed calls are logged.
        _record_usage(log, response, start)

        # 2. Then check why it stopped, then validate.
        parsed: T | None = None
        if response.stop_reason == "max_tokens":
            log.error = f"output cut off at max_tokens={max_tokens}"
        elif response.stop_reason == "refusal":
            log.error = "model refused"
        else:
            # content holds thinking blocks and the text block; the JSON is in the text.
            text = "".join(block.text for block in response.content if block.type == "text")
            try:
                parsed = output_type.model_validate_json(text)
            except ValidationError as e:
                log.error = f"output failed validation ({e.error_count()} errors)"

        log.ok = parsed is not None
        out.value = parsed.model_dump() if parsed is not None else None
        usage_log.write(asdict(log))
        if parsed is None:
            raise LLMError(log.error or "no output", log)
        return parsed, log


# --- Tool use (M4): one call of an agent loop. The loop itself lives in the agent's graph. ---


def tool_results_to_api(message: ToolResults) -> dict[str, Any]:
    """Our ToolResults -> one API "user" message holding one tool_result block per result."""
    out_dict = {}
    out_dict["role"] = "user"
    out_dict["content"] = []
    tool_results = message.results
    for tool_result in tool_results:
        out_dict["content"].append(
            {
                "type": "tool_result",
                "tool_use_id": tool_result.call_id,
                "content": tool_result.output,
                "is_error": tool_result.is_error,
            }
        )

    return out_dict


def to_api_messages(messages: Sequence[Message]) -> list[dict[str, Any]]:
    """Our conversation -> the API's `messages` list."""
    api: list[dict[str, Any]] = []
    for message in messages:
        if isinstance(message, UserText):
            api.append({"role": "user", "content": message.text})
        elif isinstance(message, AssistantTurn):
            # Sent back exactly as the API returned it (thinking blocks must not change).
            api.append({"role": "assistant", "content": message.raw})
        else:
            api.append(tool_results_to_api(message))
    return api


def to_api_tools(tools: Sequence[ToolSpec]) -> list[dict[str, Any]]:
    return [
        {"name": t.name, "description": t.description, "input_schema": t.input_schema}
        for t in tools
    ]


def turn_from_content(content: Sequence[Any]) -> AssistantTurn:
    """The API's content blocks -> our AssistantTurn (readable fields + the raw blocks)."""
    text = "".join(block.text for block in content if block.type == "text")
    calls = [
        ToolCall(id=block.id, name=block.name, args=block.input)
        for block in content
        if block.type == "tool_use"
    ]
    raw = [block.to_dict(exclude_none=True) for block in content]
    return AssistantTurn(text=text, tool_calls=calls, raw=raw)


def call_with_tools(
    *,
    agent: str,
    system: str,
    messages: Sequence[Message],
    tools: Sequence[ToolSpec],
    model: str,
    max_tokens: int = 16000,
    effort: Effort = "medium",
) -> tuple[AssistantTurn, CallLog]:
    """One step of an agent: send the conversation so far + the tools, get the model's next turn.

    Does NOT run tools or loop: the caller runs the tool calls and calls again with the results.
    Raises LLMError if the call fails, is cut off or is refused (after logging it).
    """
    log = CallLog(
        timestamp=datetime.now(UTC).isoformat(timespec="seconds"),
        agent=agent,
        model=model,
        effort=effort,
    )
    api_messages = to_api_messages(messages)
    # Tool names only: the full specs are the same on every step.
    trace_input = {
        "system": system,
        "messages": api_messages,
        "tools": [t.name for t in tools],
    }
    with tracing.generation(log, input=trace_input) as out:
        start = time.perf_counter()
        try:
            response = _get_client().messages.create(
                model=model,
                max_tokens=max_tokens,
                tools=to_api_tools(tools),
                # Prompt caching. The prompt is read in the order tools -> system -> messages, and a
                # cache hit needs the same bytes from the start. The marker on the system prompt caches
                # tools + system (identical on every step); the top-level one caches the growing
                # conversation, so each step pays full price only for what is new.
                system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                cache_control={"type": "ephemeral"},
                messages=api_messages,
                output_config={"effort": effort},
            )
        except anthropic.APIError as e:
            log.latency_s = round(time.perf_counter() - start, 2)
            log.ok, log.error = False, f"{type(e).__name__}: {e}"
            usage_log.write(asdict(log))
            raise LLMError(f"API call failed: {log.error}", log) from e

        _record_usage(log, response, start)
        if response.stop_reason == "max_tokens":
            log.error = f"output cut off at max_tokens={max_tokens}"
        elif response.stop_reason == "refusal":
            log.error = "model refused"
        log.ok = log.error is None
        usage_log.write(asdict(log))
        if not log.ok:
            raise LLMError(log.error or "no output", log)
        turn = turn_from_content(response.content)
        out.value = {"text": turn.text, "tool_calls": [c.model_dump() for c in turn.tool_calls]}
        return turn, log
