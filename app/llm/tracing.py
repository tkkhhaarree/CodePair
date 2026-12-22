"""Optional Langfuse tracing: one tree per run (review -> LLM calls + tool calls).

Our own call log (usage_log) stays the record of cost and is always on. Tracing is an extra layer
for looking at runs step by step in the Langfuse UI. It is ON only when LANGFUSE_PUBLIC_KEY and
LANGFUSE_SECRET_KEY are set (.env); otherwise every helper here does nothing and makes no network
call, so tests, CI and evals run exactly as before.

    observation(name, kind, ...)  context manager: one step in the tree (span, tool, agent...)
    generation(log, input)        context manager: one LLM call, filled from our CallLog
    traced(kind)                  decorator: wrap a whole function in an observation
    flush()                       send buffered traces before the process exits
"""

import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
from functools import cache, wraps
from typing import TYPE_CHECKING, Any

from dotenv import load_dotenv
from pydantic import BaseModel

if TYPE_CHECKING:  # only for type hints; avoids a circular import with claude.py
    from langfuse import Langfuse

    from app.llm.claude import CallLog


@cache  # read once per process
def enabled() -> bool:
    """True when both Langfuse keys are set."""
    load_dotenv()
    return bool(os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY"))


@cache
def _client() -> "Langfuse":
    """The Langfuse client, created on first use. Reads LANGFUSE_* from the environment."""
    from langfuse import Langfuse  # imported here: nothing loads it while tracing is off

    return Langfuse()


def observation(name: str, kind: str = "span", **fields: Any):
    """One step in the trace tree; nests under whatever step is open. Yields None when off.

    kind: "span" (plain work), "agent", "tool", "chain", "generation" (an LLM call) ...
    fields: input=, metadata=, model= ... (passed to Langfuse as they are).
    """
    if not enabled():
        return nullcontext(None)
    return _client().start_as_current_observation(name=name, as_type=kind, **fields)


def _jsonable(value: Any) -> Any:
    """Plain data Langfuse can show; anything else (like `self`) becomes None."""
    if isinstance(value, str | int | float | bool) or value is None:
        return value
    if isinstance(value, BaseModel):
        return value.model_dump()
    if isinstance(value, list | tuple):
        return [_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    return None


def call_input(args: tuple, kwargs: dict) -> dict[str, Any]:
    """A function call's arguments as plain data, for an observation's input.

    Objects that aren't plain data (like `self` on a method) are left out.
    """
    shown = [_jsonable(a) for a in args]
    return {
        "args": [a for a, raw in zip(shown, args, strict=True) if a is not None or raw is None],
        "kwargs": {k: _jsonable(v) for k, v in kwargs.items()},
    }


def traced(kind: str = "span") -> Callable[[Callable], Callable]:
    """Decorator: run the function inside an observation named after it.

        @traced("tool")
        def find_usages(self, name): ...

    Input = the call's arguments (call_input), output = the return value. Off -> plain call.
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not enabled():
                return func(*args, **kwargs)

            with observation(func.__name__, kind, input=call_input(args, kwargs)) as obs:
                result = func(*args, **kwargs)
                obs.update(output=_jsonable(result))
                return result

        return wrapper

    return decorator


@dataclass
class _Output:
    """Where the caller puts an LLM call's output, so generation() can record it on exit."""

    value: Any = None


@contextmanager
def generation(log: "CallLog", input: Any) -> Iterator[_Output]:
    """Record one LLM call as a Langfuse generation, using our CallLog for tokens and cost.

        with tracing.generation(log, input=...) as out:
            ... make the call, fill `log` ...
            out.value = what the model returned

    The log is read on exit, after the call filled it in (also when the call raised).
    """
    out = _Output()
    if not enabled():
        yield out
        return
    with _client().start_as_current_observation(
        name=log.agent,
        as_type="generation",
        model=log.model,
        model_parameters={"effort": log.effort},
        input=input,
    ) as gen:
        try:
            yield out
        finally:
            gen.update(
                output=out.value,
                usage_details={
                    "input": log.input_tokens,
                    "output": log.output_tokens,
                    "cache_read_input_tokens": log.cache_read_tokens,
                    "cache_creation_input_tokens": log.cache_write_tokens,
                },
                cost_details={"total": log.cost_usd} if log.cost_usd is not None else None,
                level="DEFAULT" if log.ok else "ERROR",
                status_message=log.error,
            )


def flush() -> None:
    """Send buffered traces now (call at the end of a CLI run)."""
    if enabled():
        _client().flush()
