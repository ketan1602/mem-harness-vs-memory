"""Kernel `Provider` over a hosted chat-completions client: the direct model path.

Implements `harness_core.kernel.protocols.Provider`. Config comes from LLM_* variables only. The client class is chosen by
LLM_CLIENT as "module:Class" (default "openai:OpenAI"); it must expose `chat.completions.create(model, temperature, seed, messages, tools)`.
"""
from __future__ import annotations

import importlib
import json
import os
import time
from collections.abc import Mapping, Sequence
from typing import Any

import structlog
from harness_core.kernel.provider.wire import to_wire

from hvm.decider.client import LLMConfig, sdk_base

RETRIES, BACKOFF_SECONDS = 3, 2.0
log = structlog.get_logger(__name__)


def _calls(message: Any) -> list[dict[str, Any]]:
    out = []
    for tc in getattr(message, "tool_calls", None) or []:
        raw = getattr(tc.function, "arguments", "") or "{}"
        try:
            args = json.loads(raw)
        except json.JSONDecodeError:
            args = {"_unparsed": raw}  # the tool's strict schema rejects it, the model sees why
        out.append({"id": tc.id, "name": tc.function.name, "arguments": args})
    return out


def default_client(cfg: LLMConfig) -> Any:
    """Built from LLM_CLIENT ("module:Class"); imported here so tests and offline use need no client library."""
    module, _, name = os.environ.get("LLM_CLIENT", "openai:OpenAI").partition(":")
    base = sdk_base(cfg.base_url) if os.environ.get("LLM_STRIP_V1", "").lower() == "true" else cfg.base_url
    return getattr(importlib.import_module(module), name)(api_key=cfg.api_key, base_url=base)


class HostedModelProvider:
    def __init__(self, cfg: LLMConfig, *, seed_offset: int = 0, client: Any = None) -> None:
        if client is None:
            client = default_client(cfg)
        self._cfg, self._client, self._seed = cfg, client, cfg.seed + seed_offset
        self.latency_ms = 0.0

    def _create(self, wire: list[dict[str, Any]], extra: dict[str, Any]) -> Any:
        """One call, retried a capped number of times with backoff; the last error is re-raised."""
        for attempt in range(RETRIES + 1):
            try:
                return self._client.chat.completions.create(
                    model=self._cfg.model, temperature=self._cfg.temperature, seed=self._seed,
                    messages=wire, **extra)
            except Exception as exc:
                if attempt == RETRIES:
                    raise
                log.warning("llm_call_retry", attempt=attempt + 1, error=type(exc).__name__)
                time.sleep(BACKOFF_SECONDS * 2**attempt)

    def complete(self, messages: Sequence[Mapping[str, Any]],
                 tools: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        extra = {"tools": list(tools)} if tools else {}
        start = time.perf_counter()
        resp = self._create(to_wire(messages), extra)
        self.latency_ms += (time.perf_counter() - start) * 1000
        message, usage = resp.choices[0].message, getattr(resp, "usage", None)
        return {"content": message.content or "", "tool_calls": _calls(message),
                "usage": {"tokens_in": getattr(usage, "prompt_tokens", 0) or 0,
                          "tokens_out": getattr(usage, "completion_tokens", 0) or 0, "cost": 0.0}}
