from dataclasses import replace

import pytest

from chatpair.adapters.factory import AdapterFactory, AdapterFactoryError
from chatpair.adapters.mock import MockAdapter, MockFault
from chatpair.adapters.protocol import AdapterResult, DeliveryOutcome
from chatpair.adapters.registry import AdapterRequirements
from chatpair.models.participant import Participant


def participant(**overrides):
    base = Participant(
        id="participant-1",
        project_id="project-1",
        participant_key="engineer",
        display_name="Engineer",
        role_key="engineer",
        instructions="",
        adapter_type="mock",
        enabled=True,
        created_at="2026-01-01T00:00:00Z",
        updated_at="2026-01-01T00:00:00Z",
        adapter_config={},
    )
    return replace(base, **overrides)


def test_factory_builds_mock_adapter_from_persisted_config():
    factory = AdapterFactory()
    adapter = factory.create(participant(adapter_config={
        "fault": "PENDING_RESPONSE",
        "delay_seconds": 0.25,
        "pending_polls": 3,
    }))

    assert isinstance(adapter, MockAdapter)
    assert adapter._fault == MockFault.PENDING_RESPONSE
    assert adapter._delay_seconds == 0.25
    assert adapter._pending_polls == 3


def test_factory_builds_participant_scoped_registry():
    factory = AdapterFactory()
    engineer = participant()
    customer = participant(id="participant-2", participant_key="customer")

    registry = factory.build_registry([engineer, customer])

    assert registry.get(engineer.id) is not registry.get(customer.id)
    assert registry.registrations()[engineer.id].adapter_type == "mock"


@pytest.mark.parametrize("config", [
    {"unknown_option": True},
    {"fault": "NOT_A_FAULT"},
    {"delay_seconds": -1},
    {"delay_seconds": True},
    {"pending_polls": -1},
    {"pending_polls": 1.5},
])
def test_factory_rejects_invalid_mock_configuration(config):
    with pytest.raises(AdapterFactoryError):
        AdapterFactory().create(participant(adapter_config=config))


def test_factory_rejects_disabled_or_unknown_adapter_type():
    factory = AdapterFactory()
    with pytest.raises(AdapterFactoryError, match="disabled"):
        factory.create(participant(enabled=False))
    with pytest.raises(AdapterFactoryError, match="not registered"):
        factory.create(participant(adapter_type="unavailable"))


def test_factory_validates_capabilities_before_returning_registry():
    class SendOnlyAdapter:
        def send_message(self, message, idempotency_key):
            return AdapterResult(outcome=DeliveryOutcome.DELIVERED)

    factory = AdapterFactory()
    factory.register_type("send-only-test", lambda config: SendOnlyAdapter())
    endpoint = participant(adapter_type="send-only-test")

    with pytest.raises(AdapterFactoryError, match="response_observation"):
        factory.build_registry(
            [endpoint],
            {endpoint.id: AdapterRequirements(response_observation=True)},
        )


def test_factory_rejects_requirements_for_unknown_participants():
    with pytest.raises(AdapterFactoryError, match="unknown or disabled"):
        AdapterFactory().build_registry(
            [participant()],
            {"missing": AdapterRequirements()},
        )


def test_factory_skips_disabled_participants_without_registering_them():
    disabled = participant(enabled=False)
    registry = AdapterFactory().build_registry([disabled])
    assert registry.get(disabled.id) is None
