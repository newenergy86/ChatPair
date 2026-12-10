"""Message transport adapters and provider-neutral contracts."""
from chatpair.adapters.protocol import (
    AdapterConnectionError,
    AdapterConnectionState,
    AdapterDeliveryError,
    AdapterHealth,
    AdapterLifecycle,
    AdapterReply,
    AdapterResult,
    AdapterTimeoutError,
    DeliveryOutcome,
    DeliveryUnknownError,
    MessageAdapter,
)

__all__ = [
    "AdapterConnectionError",
    "AdapterConnectionState",
    "AdapterDeliveryError",
    "AdapterHealth",
    "AdapterLifecycle",
    "AdapterReply",
    "AdapterResult",
    "AdapterTimeoutError",
    "DeliveryOutcome",
    "DeliveryUnknownError",
    "MessageAdapter",
]
