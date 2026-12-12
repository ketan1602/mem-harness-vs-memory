"""Structured JSON logging with trace_id and span_id on every line, plus run counters."""
from __future__ import annotations

import logging
import sys
import uuid
from collections import Counter

import structlog


def configure_logging(level: str = "INFO") -> None:
    logging.basicConfig(stream=sys.stdout, level=level, format="%(message)s")
    structlog.configure(processors=[
        structlog.processors.add_log_level, structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer()])


def span() -> str:
    return uuid.uuid4().hex[:16]


def logger(trace_id: str) -> structlog.BoundLogger:
    return structlog.get_logger().bind(trace_id=trace_id, span_id=span())


COUNTERS: Counter[str] = Counter()  # steps_started, steps_completed, steps_failed, llm_calls
