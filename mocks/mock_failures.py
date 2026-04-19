"""Compatibility module name for hackathon spec."""

from mocks.failure_simulator import (  # noqa: F401
    MalformedResponseError,
    PartialDataError,
    ToolTimeoutError,
    simulate_refund_check_failure,
)
