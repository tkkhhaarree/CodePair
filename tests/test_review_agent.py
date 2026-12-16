"""Agent mode of review_diff (M4 step 4): adding up the logs of several calls. No API."""

from app.llm import CallLog
from app.reviewer.review import total_log


def log(**counts) -> CallLog:
    return CallLog(timestamp="t", agent="reviewer-agent", model="m", effort="medium", **counts)


def test_total_log_adds_up_every_call():
    logs = [
        log(
            input_tokens=1000,
            output_tokens=100,
            cache_write_tokens=900,
            cost_usd=0.01,
            latency_s=2.0,
        ),
        log(
            input_tokens=200,
            output_tokens=50,
            cache_read_tokens=1900,
            cost_usd=0.003,
            latency_s=1.5,
        ),
        log(
            input_tokens=300,
            output_tokens=80,
            cache_read_tokens=2400,
            cost_usd=0.004,
            latency_s=1.0,
        ),
    ]
    total = total_log(logs)
    assert total.input_tokens == 1500
    assert total.output_tokens == 230
    assert total.cache_read_tokens == 4300
    assert total.cache_write_tokens == 900
    assert abs(total.cost_usd - 0.017) < 1e-9
    assert total.latency_s == 4.5
    assert total.model == "m" and total.agent == "reviewer-agent"


def test_total_log_does_not_change_the_first_log():
    first = log(input_tokens=10, cost_usd=0.001)
    total_log([first, log(input_tokens=5, cost_usd=0.002)])
    assert first.input_tokens == 10 and first.cost_usd == 0.001  # a copy was changed, not it


def test_total_log_of_one_call_is_that_call():
    only = log(input_tokens=7, output_tokens=3, cost_usd=0.5, latency_s=0.2)
    assert total_log([only]) == only
