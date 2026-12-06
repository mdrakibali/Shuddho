"""Explicit, versioned memory selection for reviewed conversation task briefs.

An omitted selection preserves pre-brief namespace retrieval. An explicit empty
selection opts into brief semantics and supplies no memories.
"""
from __future__ import annotations

import hashlib
import json
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from .goal_schemas import _safe_text


MEMORY_BOUND_BRIEF_VERSION = 2
CONNECTOR_BOUND_BRIEF_VERSION = 3
MAX_REVIEWED_CONNECTOR_GRANT_PINS = 4
MAX_TASK_MEMORY_PINS = 10
MAX_RELEVANT_MESSAGE_IDS = 12
MAX_REVIEWED_TASK_BRIEF_BYTES = 16_000


class TaskBriefSnapshotTooLarge(ValueError):
    """The canonical review payload exceeds its UTF-8 byte budget."""


class MemoryPin(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    fact_id: UUID
    expected_version: int = Field(ge=1, strict=True)


class ConnectorReadGrantPin(BaseModel):
    """Internal digest reference, not permission to access a connected account."""
    model_config = ConfigDict(extra="forbid", frozen=True)

    grant_id: UUID
    expected_contract_version: str = Field(
        strict=True, min_length=1, max_length=20, pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,19}$",
    )


def require_unique_memory_pins(pins: list[MemoryPin]) -> None:
    ids = [pin.fact_id for pin in pins]
    if len(ids) != len(set(ids)):
        raise ValueError("Select each memory fact only once")


class TaskBriefMemorySelection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    memory_pins: list[MemoryPin] = Field(default_factory=list, max_length=MAX_TASK_MEMORY_PINS)

    @model_validator(mode="after")
    def unique_memory_ids(self):
        require_unique_memory_pins(self.memory_pins)
        return self


# Day 4 reviewed task-brief contract. Kept alongside the Day 5 memory-pin
# contract above: both are consumed by independent admission and test flows.
class TaskBrief(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    objective: str = Field(min_length=3, max_length=4000)
    constraints: list[str] = Field(default_factory=list, max_length=12)
    deliverables: list[str] = Field(min_length=1, max_length=10)
    source_ids: list[UUID] = Field(default_factory=list, max_length=5)
    # Omission preserves the historical single-origin digest contract.
    relevant_message_ids: list[UUID] | None = Field(default=None, max_length=MAX_RELEVANT_MESSAGE_IDS)
    output_language: str = Field(default="auto", max_length=35, pattern=r"^(auto|[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*)$")

    @field_validator("objective")
    @classmethod
    def safe_objective(cls, value):
        return _safe_text(value)

    @field_validator("constraints", "deliverables")
    @classmethod
    def valid_items(cls, value):
        if len(set(value)) != len(value):
            raise ValueError("Duplicated brief items are not permitted")
        for item in value:
            if not isinstance(item, str) or not 1 <= len(item.strip()) <= 500 or item != item.strip():
                raise ValueError("Brief items must be trimmed strings of 1-500 characters")
            _safe_text(item)
        return value

    @field_validator("relevant_message_ids")
    @classmethod
    def unique_messages(cls, value):
        if value is not None and len(set(value)) != len(value):
            raise ValueError("Duplicated message selection")
        return value

    @field_validator("source_ids")
    @classmethod
    def unique_sources(cls, value):
        if len(set(value)) != len(value):
            raise ValueError("Duplicated source selection")
        return value

class TaskBriefSuggestion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    state: Literal["ready", "needs_input"]
    brief: TaskBrief | None = None
    question: str | None = Field(default=None, min_length=3, max_length=300)

    @model_validator(mode="after")
    def consistent(self):
        if self.state == "ready" and (self.brief is None or self.question is not None):
            raise ValueError("Ready suggestion requires a brief")
        if self.state == "needs_input" and (self.brief is not None or self.question is None):
            raise ValueError("Ambiguous suggestion requires a question")
        return self

class TaskBriefProposeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_sequence: int = Field(ge=1, strict=True)
    project_id: UUID | None = None

class TaskBriefPreviewRequest(TaskBriefProposeRequest, TaskBriefMemorySelection):
    brief: TaskBrief

def canonical_brief_data(brief: TaskBrief) -> dict:
    # Do not inject a new null field into historical serialized briefs.
    data = brief.model_dump(mode="json")
    if brief.relevant_message_ids is None:
        data.pop("relevant_message_ids", None)
    return data


def canonical_brief_digest(brief: TaskBrief, pins: list[dict], project: dict, *,
                           owner_id: str, conversation_id: str, message_id: str, sequence: int,
                           memory_pins: list[dict] | None = None,
                           max_bytes: int | None = None,
                           relevant_message_refs: list[dict] | None = None,
                           connector_read_grant_pins: list[dict] | None = None) -> str:
    bounded_pins = [{"resource_type": p["resource_type"], "resource_id": p["resource_id"],
                     "sha256": p["sha256"], "document_id": p.get("document_id"),
                     "version": p.get("version")} for p in pins]
    data = {"schema_version": 1, "brief": canonical_brief_data(brief), "source_pins": bounded_pins,
            "project_context": project or {}, "owner": owner_id, "conversation": conversation_id,
            "message": message_id, "sequence": sequence}
    if brief.relevant_message_ids is not None:
        if relevant_message_refs is None or [ref["message_id"] for ref in relevant_message_refs] != [
            str(identifier) for identifier in brief.relevant_message_ids
        ]:
            raise ValueError("Missing or mismatched resolved message references")
        data["relevant_message_refs"] = relevant_message_refs
    elif relevant_message_refs is not None:
        raise ValueError("Unexpected message references")
    if memory_pins is not None:
        data.update(schema_version=MEMORY_BOUND_BRIEF_VERSION, memory_pins=memory_pins)
    if connector_read_grant_pins is not None:
        if not isinstance(connector_read_grant_pins, list):
            raise ValueError("Connected read grant pins must be a list")
        if len(connector_read_grant_pins) > MAX_REVIEWED_CONNECTOR_GRANT_PINS:
            raise ValueError("Too many connected read grant pins")
        grant_pins = [ConnectorReadGrantPin.model_validate(pin) for pin in connector_read_grant_pins]
        if len({pin.grant_id for pin in grant_pins}) != len(grant_pins):
            raise ValueError("Select each connected read grant only once")
        if grant_pins:
            if memory_pins is None:
                raise ValueError("Connected read grants require explicit memory selection")
            # Historical no-grant digests remain byte-for-byte identical. This
            # digest binds identity only; the gateway must authorize actual use.
            data.update(schema_version=CONNECTOR_BOUND_BRIEF_VERSION,
                        connector_read_grant_pins=[pin.model_dump(mode="json") for pin in grant_pins])
    encoded = json.dumps(data, sort_keys=True, ensure_ascii=False,
                         separators=(",", ":")).encode("utf-8")
    if max_bytes is not None and len(encoded) > max_bytes:
        raise TaskBriefSnapshotTooLarge
    return hashlib.sha256(encoded).hexdigest()
