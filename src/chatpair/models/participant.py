"""Participant persistence model."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Participant:
    id: str
    project_id: str
    participant_key: str
    display_name: str
    role_key: str
    instructions: str
    adapter_type: str
    enabled: bool
    created_at: str
    updated_at: str
