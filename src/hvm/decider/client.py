"""LLM configuration. Comes only from LLM_* environment variables; no defaults."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

_REQUIRED = ("LLM_MODEL", "LLM_BASE_URL", "LLM_API_KEY", "LLM_TEMPERATURE", "LLM_SEED")


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class LLMConfig:
    model: str
    base_url: str
    temperature: float
    seed: int
    api_key: str = field(repr=False)


def load_config(env: Mapping[str, str]) -> LLMConfig:
    missing = [k for k in _REQUIRED if not env.get(k, "").strip()]
    if missing:
        raise ConfigError(f"missing required environment variables: {', '.join(missing)} "
                          "(see .env.example)")
    try:
        return LLMConfig(env["LLM_MODEL"].strip(), env["LLM_BASE_URL"].strip(),
                         float(env["LLM_TEMPERATURE"]), int(env["LLM_SEED"]),
                         env["LLM_API_KEY"].strip())
    except ValueError as exc:
        raise ConfigError(f"LLM_TEMPERATURE must be a number and LLM_SEED an integer: {exc}") from exc


def sdk_base(url: str) -> str:
    """For a client that appends /v1 itself: a base URL already ending in /v1 would be doubled."""
    url = url.rstrip("/")
    return url.removesuffix("/v1")
