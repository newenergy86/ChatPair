import pytest

from chatpair.adapters.mock import MockAdapter
from chatpair.adapters.protocol import AdapterResult, DeliveryOutcome
from chatpair.adapters.registry import (
    AdapterCapabilityError,
    AdapterRegistrationError,
    AdapterRegistry,
    AdapterRequirements,
    describe_capabilities,
)


def test_registry_keeps_two_participant_adapters_independent():
    registry = AdapterRegistry()
    engineer_adapter = MockAdapter()
    customer_adapter = MockAdapter()

    engineer = registry.register("engineer-id", engineer_adapter)
    customer = registry.register("customer-id", customer_adapter)

    assert engineer.adapter is engineer_adapter
    assert customer.adapter is customer_adapter
    assert registry.get("engineer-id") is engineer_adapter
    assert registry.get("customer-id") is customer_adapter
    assert engineer.adapter is not customer.adapter


def test_registry_describes_optional_capabilities_structurally():
    class SendOnlyAdapter:
        def send_message(self, message, idempotency_key):
            return AdapterResult(outcome=DeliveryOutcome.DELIVERED)

    capabilities = describe_capabilities(SendOnlyAdapter())

    assert capabilities.send is True
    assert capabilities.lifecycle is False
    assert capabilities.response_observation is False


def test_registry_rejects_adapter_without_send_contract():
    registry = AdapterRegistry()

    with pytest.raises(AdapterRegistrationError, match="MessageAdapter"):
        registry.register("participant", object())


def test_registry_validates_declared_endpoint_requirements():
    registry = AdapterRegistry()
    registry.register("participant", MockAdapter())

    registration = registry.validate(
        "participant",
        AdapterRequirements(send=True, lifecycle=True, response_observation=True),
    )

    assert registration.capabilities.send is True
    assert registration.capabilities.lifecycle is True
    assert registration.capabilities.response_observation is True


def test_registry_fails_closed_when_required_capability_is_missing():
    class SendOnlyAdapter:
        def send_message(self, message, idempotency_key):
            return AdapterResult(outcome=DeliveryOutcome.DELIVERED)

    registry = AdapterRegistry()
    registry.register("participant", SendOnlyAdapter())

    with pytest.raises(AdapterCapabilityError, match="response_observation"):
        registry.validate(
            "participant", AdapterRequirements(response_observation=True)
        )


def test_registry_rejects_missing_participant_and_supports_unregister():
    registry = AdapterRegistry()

    with pytest.raises(AdapterRegistrationError, match="no adapter registered"):
        registry.validate("missing", AdapterRequirements())

    registry.register("participant", MockAdapter())
    assert registry.unregister("participant") is True
    assert registry.unregister("participant") is False
    assert registry.get("participant") is None
