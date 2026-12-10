"""Typed, provider-neutral adapter registration and capability validation.

The registry contains runtime adapter instances only. It does not persist
credentials, sessions or connection state and does not create live providers.
"""
from collections.abc import Mapping
from dataclasses import dataclass

from chatpair.adapters.protocol import AdapterLifecycle, MessageAdapter, ResponseObserver


class AdapterRegistrationError(ValueError):
    """An adapter cannot be registered under the supplied identity."""


class AdapterCapabilityError(ValueError):
    """An adapter does not satisfy the endpoint's declared requirements."""


@dataclass(frozen=True, slots=True)
class AdapterCapabilities:
    send: bool
    lifecycle: bool
    response_observation: bool


@dataclass(frozen=True, slots=True)
class AdapterRequirements:
    send: bool = True
    lifecycle: bool = False
    response_observation: bool = False


@dataclass(frozen=True, slots=True)
class AdapterRegistration:
    participant_id: str
    adapter_type: str
    adapter: MessageAdapter
    capabilities: AdapterCapabilities


def describe_capabilities(adapter: object) -> AdapterCapabilities:
    """Describe only capabilities proven by structural protocol conformance."""
    return AdapterCapabilities(
        send=isinstance(adapter, MessageAdapter),
        lifecycle=isinstance(adapter, AdapterLifecycle),
        response_observation=isinstance(adapter, ResponseObserver),
    )


class AdapterRegistry:
    """In-memory registry for adapters assigned to participant endpoints."""

    def __init__(self) -> None:
        self._registrations: dict[str, AdapterRegistration] = {}

    def register(
        self, participant_id: str, adapter: MessageAdapter, *, adapter_type: str = "mock"
    ) -> AdapterRegistration:
        participant_id = participant_id.strip() if isinstance(participant_id, str) else ""
        adapter_type = adapter_type.strip() if isinstance(adapter_type, str) else ""
        if not participant_id:
            raise AdapterRegistrationError("participant_id must be non-empty")
        if not adapter_type:
            raise AdapterRegistrationError("adapter_type must be non-empty")
        capabilities = describe_capabilities(adapter)
        if not capabilities.send:
            raise AdapterRegistrationError(
                "adapter must implement the MessageAdapter send contract"
            )
        registration = AdapterRegistration(
            participant_id=participant_id,
            adapter_type=adapter_type,
            adapter=adapter,
            capabilities=capabilities,
        )
        self._registrations[participant_id] = registration
        return registration

    def unregister(self, participant_id: str) -> bool:
        return self._registrations.pop(participant_id, None) is not None

    def get(self, participant_id: str) -> MessageAdapter | None:
        registration = self._registrations.get(participant_id)
        return registration.adapter if registration else None

    def registrations(self) -> Mapping[str, AdapterRegistration]:
        return dict(self._registrations)

    def validate(
        self, participant_id: str, requirements: AdapterRequirements
    ) -> AdapterRegistration:
        registration = self._registrations.get(participant_id)
        if registration is None:
            raise AdapterRegistrationError(
                f"no adapter registered for participant {participant_id!r}"
            )
        capabilities = registration.capabilities
        missing = [
            name
            for name, required, available in (
                ("send", requirements.send, capabilities.send),
                ("lifecycle", requirements.lifecycle, capabilities.lifecycle),
                ("response_observation", requirements.response_observation,
                 capabilities.response_observation),
            )
            if required and not available
        ]
        if missing:
            raise AdapterCapabilityError(
                f"adapter for participant {participant_id!r} lacks required capabilities: "
                + ", ".join(missing)
            )
        return registration
