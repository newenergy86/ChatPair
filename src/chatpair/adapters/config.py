"""Validation and serialization for non-secret adapter configuration."""

import json
import math
import re
from typing import Any

_FORBIDDEN_KEY_PARTS = (
    "password", "passwd", "secret", "token", "cookie", "session",
    "credential", "authorization", "api_key", "apikey", "private_key",
)
_KEY_NORMALIZER = re.compile(r"[^a-z0-9]+")


def validate_adapter_config(config: dict[str, Any] | None) -> dict[str, Any]:
    """Return a JSON-safe config object and reject fields likely to hold secrets."""
    if config is None:
        return {}
    if not isinstance(config, dict):
        raise ValueError("Adapter config must be a JSON object")

    def validate(value: Any, path: str) -> None:
        if isinstance(value, dict):
            for key, child in value.items():
                if not isinstance(key, str) or not key.strip():
                    raise ValueError(f"Invalid adapter config key at {path}")
                normalized = _KEY_NORMALIZER.sub("", key.lower())
                if any(part in normalized for part in _FORBIDDEN_KEY_PARTS):
                    raise ValueError(f"Sensitive field is not allowed in adapter config: {path}.{key}")
                validate(child, f"{path}.{key}")
        elif isinstance(value, list):
            for index, child in enumerate(value):
                validate(child, f"{path}[{index}]")
        elif value is None or isinstance(value, (str, bool, int)):
            return
        elif isinstance(value, float) and math.isfinite(value):
            return
        else:
            raise ValueError(f"Adapter config contains a non-JSON value at {path}")

    validate(config, "adapter_config")
    try:
        # Round-trip normalizes tuples and ensures the value is serializable.
        return json.loads(json.dumps(config, ensure_ascii=False, allow_nan=False))
    except (TypeError, ValueError) as exc:
        raise ValueError("Adapter config must contain only finite JSON values") from exc


def serialize_adapter_config(config: dict[str, Any] | None) -> str:
    return json.dumps(
        validate_adapter_config(config),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
