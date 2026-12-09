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

## Conceptual lifecycle operations not implemented in v1

The broader `CORE_SPEC.md` lists `connect`, `disconnect`, `get_delivery_status`, `get_response`, `get_conversation_info` and `health_check` as conceptual adapter capabilities. They are **not implemented or consumed by the current router**. They belong to a future Adapter Manager/session-observation increment and must receive typed return values and explicit error semantics before any live adapter is considered. The current mock returns a completed result synchronously and therefore does not need polling or session lifecycle operations.

## Integration gate

A live adapter remains blocked until a specific method for the two ordinary Chat-mode chats is explicitly supported or authorized. Before that gate clears, do not implement browser automation, DOM or hidden-endpoint access, clipboard/accessibility/OCR extraction, screenshots as an extraction workaround, credential/session harvesting, or safeguard bypass. Do not substitute paid model APIs, local LLMs, Work chats or Enterprise migration.

Passing contract tests proves only the Core/mock boundary. It does not prove provider compatibility, account permission, or authorization to automate a provider UI.

## Contract test coverage

The test suite verifies protocol conformance, successful typed receipts, idempotent duplicate submission, key-reuse rejection, definite failure, timeout/ambiguous delivery, no blind retry, partial-response suppression, invalid adapter results and router state gating.
