"""Core-level registry and lifecycle orchestration for participant adapters."""
from collections.abc import Mapping
from dataclasses import dataclass

from chatpair.adapters.protocol import (
    AdapterConnectionError,
    AdapterConnectionState,
    AdapterDeliveryError,
    AdapterHealth,
    AdapterLifecycle,
    MessageAdapter,
)
from chatpair.adapters.registry import (
    AdapterCapabilities,
    AdapterRegistry,
    AdapterRequirements,
)


@dataclass(frozen=True, slots=True)
class AdapterStatus:
    """Health view for one registered participant adapter.

    A missing health value means the adapter implements only the minimal send
    contract; Core does not infer transport health for legacy adapters.
    """

    participant_id: str
    lifecycle_supported: bool
    health: AdapterHealth | None


class AdapterManager:
    """Resolve adapters and safely prepare lifecycle-capable adapters for use.

    The manager owns no transport implementation and persists no credentials or
    connection state. The adapter instance remains the source of truth for its
    own lifecycle. Send-only adapters remain fully supported.
    """

    def __init__(self, adapters: Mapping[str, MessageAdapter] | AdapterRegistry):
        if isinstance(adapters, AdapterRegistry):
            self._registry = adapters
        else:
            self._registry = AdapterRegistry()
            for participant_id, adapter in adapters.items():
                self._registry.register(participant_id, adapter)

    def get(self, participant_id: str) -> MessageAdapter | None:
        return self._registry.get(participant_id)

    def capabilities(self, participant_id: str) -> AdapterCapabilities | None:
        registration = self._registry.registrations().get(participant_id)
        return registration.capabilities if registration else None

    def validate_requirements(
        self, participant_id: str, requirements: AdapterRequirements
    ) -> None:
        """Fail before dispatch when an endpoint lacks declared capabilities."""
        self._registry.validate(participant_id, requirements)

    def health_check(self, participant_id: str) -> AdapterHealth | None:
        adapter = self.get(participant_id)
        if adapter is None or not isinstance(adapter, AdapterLifecycle):
            return None
        try:
            health = adapter.health_check()
        except Exception as exc:
            raise AdapterConnectionError(
                f"adapter health check failed before submission: {exc}"
            ) from exc
        if not isinstance(health, AdapterHealth):
            raise AdapterConnectionError(
                "adapter health_check returned an invalid health snapshot"
            )
        return health

    def connect(self, participant_id: str) -> AdapterHealth | None:
        adapter = self.get(participant_id)
        if adapter is None or not isinstance(adapter, AdapterLifecycle):
            return None
        try:
            adapter.connect()
        except Exception as exc:
            raise AdapterConnectionError(
                f"adapter connection failed before submission: {exc}"
            ) from exc
        health = self.health_check(participant_id)
        if health is None or health.state != AdapterConnectionState.CONNECTED:
            raise AdapterConnectionError(
                "adapter did not report CONNECTED after connect()"
            )
        return health

    def disconnect(self, participant_id: str) -> AdapterHealth | None:
        adapter = self.get(participant_id)
        if adapter is None or not isinstance(adapter, AdapterLifecycle):
            return None
        try:
            adapter.disconnect()
        except Exception as exc:
            raise AdapterConnectionError(f"adapter disconnect failed: {exc}") from exc
        health = self.health_check(participant_id)
        if health is None or health.state != AdapterConnectionState.DISCONNECTED:
            raise AdapterConnectionError(
                "adapter did not report DISCONNECTED after disconnect()"
            )
        return health

    def prepare_for_use(self, participant_id: str) -> MessageAdapter | None:
        """Return a ready adapter, reconnecting only lifecycle-aware adapters."""
        adapter = self.get(participant_id)
        if adapter is None or not isinstance(adapter, AdapterLifecycle):
            return adapter
        health = self.health_check(participant_id)
        if health is None:
            return adapter
        if health.state == AdapterConnectionState.DISCONNECTED:
            self.connect(participant_id)
        else:
            # A connected state is not accepted unless it is a typed snapshot.
            if health.state != AdapterConnectionState.CONNECTED:
                raise AdapterConnectionError("adapter reported an unsupported connection state")
        verified = self.health_check(participant_id)
        if verified is None or not verified.is_healthy:
            raise AdapterConnectionError(
                "adapter is not healthy; message was not submitted"
            )
        return adapter

    def health_snapshot(self) -> dict[str, AdapterStatus]:
        """Return health for every registration without inventing legacy health."""
        result: dict[str, AdapterStatus] = {}
        for participant_id, registration in self._registry.registrations().items():
            adapter = registration.adapter
            lifecycle = isinstance(adapter, AdapterLifecycle)
            health = self.health_check(participant_id) if lifecycle else None
            result[participant_id] = AdapterStatus(
                participant_id=participant_id,
                lifecycle_supported=lifecycle,
                health=health,
            )
        return result
