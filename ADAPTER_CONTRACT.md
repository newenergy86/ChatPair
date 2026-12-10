# Adapter Contract v1

## Purpose and boundary

The adapter is a transport boundary between ChatPair Core and one explicitly configured participant conversation. Core remains provider-neutral. The only implemented transport is the deterministic `MockAdapter`; this document does not authorize or implement a live provider connection.

## Implemented v1 interface

The router consumes the structural `MessageAdapter` protocol:

```python
send_message(message: MessageEnvelope, idempotency_key: str) -> AdapterResult
```

The key is the persisted queue item's idempotency key and is passed unchanged to the adapter. An adapter must treat repeated calls with the same key and same message as one logical submission. Reusing a key for a different message is a protocol error. The current MockAdapter keeps this deduplication ledger in memory for deterministic tests; this is not a claim of durable provider-side idempotency.

`AdapterResult` is typed and contains a `DeliveryOutcome`, optional `AdapterReply`, a `response_complete` flag, and optional error detail. Outcomes are:

- `DELIVERED`: submission is confirmed. A reply is forwarded only when `response_complete` is true.
- `FAILED`: the adapter can prove submission did not take place; the router records a definite failure.
- `DELIVERY_UNKNOWN`: submission may have taken place but cannot be confirmed; the router records uncertainty and does not retry.

`AdapterDeliveryError` means a provable pre-submission failure. `DeliveryUnknownError` and `AdapterTimeoutError` mean the outcome is ambiguous. Unexpected exceptions and invalid return values are treated conservatively as `DELIVERY_UNKNOWN`. Partial response content is not forwarded as a complete answer.

## Responsibilities

Adapter responsibilities:

- submit only the message supplied by Core to its configured destination;
- preserve the supplied idempotency key;
- distinguish confirmed delivery, definite pre-submission failure and ambiguous outcome;
- return only a complete typed reply as complete;
- never expose credentials, cookies, tokens or other secrets to Core.

Core responsibilities:

- create and persist message identity and idempotency keys;
- select the adapter by recipient;
- enforce permissions, run state, handoff limits and workflow;
- persist receipts and decide whether to pause, stop or permit a safe retry.

## Implemented lifecycle contract (C7.2.1)

The optional `AdapterLifecycle` protocol is separate from `MessageAdapter`, so existing router-only adapters remain compatible. It defines `connect()`, `disconnect()` and `health_check() -> AdapterHealth`. `AdapterHealth` reports a typed `CONNECTED` or `DISCONNECTED` state and optional diagnostic detail. `is_healthy` is derived from the state. Lifecycle methods are idempotent by contract. `MockAdapter` implements this protocol; it starts connected to preserve the existing deterministic dispatch behavior, supports repeated connect/disconnect calls, and rejects sends while disconnected as a definite pre-submission failure. The Router does not yet orchestrate lifecycle calls.

## Deferred response observation

`get_delivery_status`, `get_response`, `get_conversation_info` and completion observation are not implemented or consumed. They remain a separate C7.2.2 design task because response waiting may require a change to the current synchronous dispatch flow.

## Integration gate

A live adapter remains blocked until a specific method for the two ordinary Chat-mode chats is explicitly supported or authorized. Before that gate clears, do not implement browser automation, DOM or hidden-endpoint access, clipboard/accessibility/OCR extraction, screenshots as an extraction workaround, credential/session harvesting, or safeguard bypass. Do not substitute paid model APIs, local LLMs, Work chats or Enterprise migration.

Passing contract tests proves only the Core/mock boundary. It does not prove provider compatibility, account permission, or authorization to automate a provider UI.

## Contract test coverage

The test suite verifies protocol conformance, successful typed receipts, idempotent duplicate submission, key-reuse rejection, definite failure, timeout/ambiguous delivery, no blind retry, partial-response suppression, invalid adapter results and router state gating.
