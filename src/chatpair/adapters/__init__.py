"""Message transport adapters and provider-neutral contracts."""
from chatpair.adapters.protocol import (
    AdapterConnectionError,
    AdapterConnectionState,
    AdapterDeliveryError,
    AdapterHealth,
    AdapterLifecycle,
    AdapterReply,
    AdapterResponse,
    AdapterResponseState,
    AdapterResult,
    AdapterTimeoutError,
    DeliveryOutcome,
    DeliveryUnknownError,
    MessageAdapter,
    ResponseObserver,
)

__all__ = [
    "AdapterConnectionError",
    "AdapterConnectionState",
    "AdapterDeliveryError",
    "AdapterHealth",
    "AdapterLifecycle",
    "AdapterReply",
    "AdapterResponse",
    "AdapterResponseState",
    "AdapterResult",
    "AdapterTimeoutError",
    "DeliveryOutcome",
    "DeliveryUnknownError",
    "MessageAdapter",
    "ResponseObserver",
]
