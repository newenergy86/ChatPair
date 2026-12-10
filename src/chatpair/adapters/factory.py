"""Explicit adapter construction from persisted participant configuration.

Only the deterministic MockAdapter is registered in this phase. Adding a
provider requires a separate, reviewed factory registration and does not imply
that the provider is authorized for live ChatGPT integration.
"""
from collections.abc import Iterable, Mapping
from typing import Callable

from chatpair.adapters.config import validate_adapter_config
from chatpair.adapters.mock import MockAdapter, MockFault
from chatpair.adapters.protocol import AdapterReply, MessageAdapter
from chatpair.models.message import MessageType
from chatpair.adapters.registry import (
    AdapterCapabilityError,
    AdapterRegistrationError,
    AdapterRegistry,
    AdapterRequirements,
)
from chatpair.models.participant import Participant


class AdapterFactoryError(ValueError):
    """Persisted participant configuration cannot produce an adapter."""


AdapterBuilder = Callable[[dict], MessageAdapter]


def _build_mock(config: dict) -> MessageAdapter:
    allowed = {"fault", "delay_seconds", "pending_polls"}
    unknown = set(config) - allowed
    if unknown:
        raise AdapterFactoryError(
            "Unsupported mock adapter config field(s): " + ", ".join(sorted(unknown))
        )

    fault_value = config.get("fault", MockFault.NONE.value)
    try:
        fault = MockFault(fault_value)
    except (TypeError, ValueError) as exc:
        raise AdapterFactoryError("Invalid mock adapter fault") from exc

    delay = config.get("delay_seconds", 0)
    if isinstance(delay, bool) or not isinstance(delay, (int, float)) or delay < 0:
        raise AdapterFactoryError("mock delay_seconds must be a non-negative number")

    pending_polls = config.get("pending_polls", 1)
    if isinstance(pending_polls, bool) or not isinstance(pending_polls, int) or pending_polls < 0:
        raise AdapterFactoryError("mock pending_polls must be a non-negative integer")

    return MockAdapter(
        handler=lambda message: AdapterReply(
            MessageType.ANSWER, "Mock response: " + message.content
        ) if message.message_type != MessageType.ANSWER else None,
        fault=fault, delay_seconds=float(delay), pending_polls=pending_polls,
    )


class AdapterFactory:
    """Build participant-scoped adapters and validate them before a run starts."""

    def __init__(self) -> None:
        self._builders: dict[str, AdapterBuilder] = {"mock": _build_mock}

    def register_type(self, adapter_type: str, builder: AdapterBuilder) -> None:
        """Register an explicitly approved local builder; duplicate names fail closed."""
        if not isinstance(adapter_type, str) or not adapter_type.strip():
            raise AdapterFactoryError("adapter_type must be non-empty")
        if not callable(builder):
            raise AdapterFactoryError("adapter builder must be callable")
        key = adapter_type.strip()
        if key in self._builders:
            raise AdapterFactoryError(f"adapter type {key!r} is already registered")
        self._builders[key] = builder

    def create(self, participant: Participant) -> MessageAdapter:
        if not participant.enabled:
            raise AdapterFactoryError(
                f"participant {participant.id!r} is disabled"
            )
        builder = self._builders.get(participant.adapter_type)
        if builder is None:
            raise AdapterFactoryError(
                f"adapter type {participant.adapter_type!r} is not registered"
            )
        config = validate_adapter_config(participant.adapter_config)
        try:
            adapter = builder(config)
        except AdapterFactoryError:
            raise
        except Exception as exc:
            raise AdapterFactoryError(
                f"could not create {participant.adapter_type!r} adapter: {exc}"
            ) from exc
        return adapter

    def build_registry(
        self,
        participants: Iterable[Participant],
        requirements: Mapping[str, AdapterRequirements] | None = None,
    ) -> AdapterRegistry:
        """Construct all enabled participant adapters and validate before dispatch.

        No partially built registry is returned if any participant fails.
        Requirements are keyed by participant ID and default to send-only.
        """
        registry = AdapterRegistry()
        requirements = requirements or {}
        seen: set[str] = set()
        for participant in participants:
            if not participant.enabled:
                continue
            if participant.id in seen:
                raise AdapterFactoryError(
                    f"duplicate participant ID {participant.id!r}"
                )
            seen.add(participant.id)
            adapter = self.create(participant)
            try:
                registry.register(
                    participant.id, adapter, adapter_type=participant.adapter_type
                )
                registry.validate(
                    participant.id,
                    requirements.get(participant.id, AdapterRequirements()),
                )
            except (AdapterRegistrationError, AdapterCapabilityError) as exc:
                raise AdapterFactoryError(
                    f"adapter validation failed for participant {participant.id!r}: {exc}"
                ) from exc
        unknown_requirements = set(requirements) - seen
        if unknown_requirements:
            raise AdapterFactoryError(
                "requirements reference unknown or disabled participant(s): "
                + ", ".join(sorted(unknown_requirements))
            )
        return registry
