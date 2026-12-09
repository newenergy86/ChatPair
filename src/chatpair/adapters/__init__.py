"""Message transport adapters and provider-neutral contract."""
from chatpair.adapters.protocol import (
    AdapterDeliveryError,
    AdapterReply,
    AdapterResult,
    AdapterTimeoutError,
    DeliveryOutcome,
    DeliveryUnknownError,
    MessageAdapter,
)

__all__ = [
    "AdapterDeliveryError",
    "AdapterReply",
    "AdapterResult",
    "AdapterTimeoutError",
    "DeliveryOutcome",
    "DeliveryUnknownError",
    "MessageAdapter",
]

