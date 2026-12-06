"""Pin the internal connected-read review digest without granting read authority."""
from uuid import UUID

import pytest
from pydantic import ValidationError

from services.coworker.task_brief_schemas import (
    TaskBrief,
    TaskBriefPreviewRequest,
    TaskBriefSnapshotTooLarge,
    canonical_brief_digest,
)

GRANT = str(UUID(int=1))
OTHER = str(UUID(int=2))
LEGACY_DIGEST = "33a946bd621ba2ddf1ff2891a539d964dfdde69206b7209b549cd58adec842a1"
MEMORY_DIGEST = "f5174f863955ede38b2277a29eef819cf792ca60bc98cff9d83584fa5e2153b2"
CONNECTOR_DIGEST = "afb6a9611fcf19183ba946c846db21af3c9161c9e1a83408661cd0b94d3ed5dd"


def pin(grant_id=GRANT, version="1"):
    return {"grant_id": grant_id, "expected_contract_version": version}


def brief(language="en"):
    return TaskBrief(objective="Create a private report" if language == "en" else "\u09ac\u09be\u0982\u09b2\u09be \u09aa\u09cd\u09b0\u09a4\u09bf\u09ac\u09c7\u09a6\u09a8 \u09a4\u09c8\u09b0\u09bf \u0995\u09b0\u09cb", deliverables=["Report"], output_language=language)


def digest(**kwargs):
    language = kwargs.pop("language", "en")
    project = kwargs.pop("project", {"project_id": "project-1", "revision": 2})
    return canonical_brief_digest(brief(language), [], project, owner_id="owner-1",
                                  conversation_id="conv-1", message_id="msg-1", sequence=7, **kwargs)


@pytest.mark.parametrize("memory,expected", [(None, LEGACY_DIGEST), ([], MEMORY_DIGEST)])
def test_no_connector_grants_preserve_exact_existing_digest(memory, expected):
    assert digest(memory_pins=memory) == expected
    assert digest(memory_pins=memory, connector_read_grant_pins=[]) == expected


def test_one_grant_binds_exact_versioned_canonical_payload():
    assert digest(memory_pins=[], connector_read_grant_pins=[pin()]) == CONNECTOR_DIGEST


@pytest.mark.parametrize("language", ["en", "bn"])
def test_grant_identity_version_order_and_project_change_review_digest(language):
    def bound(pins, project=None):
        values = {"language": language, "memory_pins": [], "connector_read_grant_pins": pins}
        if project is not None:
            values["project"] = project
        return digest(**values)

    original = bound([pin()])
    assert original == bound([pin()])
    assert len({original, bound([]), bound([pin(OTHER)]), bound([pin(version="2")]),
                bound([pin(), pin(OTHER)]), bound([pin(OTHER), pin()]),
                bound([pin()], {"project_id": "project-2", "revision": 2})}) == 7


def test_nonempty_grants_require_explicit_memory_selection():
    with pytest.raises(ValueError):
        digest(connector_read_grant_pins=[pin()])


@pytest.mark.parametrize("pins", [
    [pin(), pin(version="2")],
    [pin(str(UUID(int=index))) for index in range(1, 6)],
    [pin("not-a-uuid")],
    [pin(version=1)],
    [pin(version="")],
    [pin(version=" 1")],
    [pin(version="x" * 21)],
    [{**pin(), "provider_token": "synthetic-not-authority"}],
])
def test_invalid_or_ambiguous_grant_pins_are_rejected(pins):
    with pytest.raises(ValueError):
        digest(memory_pins=[], connector_read_grant_pins=pins)


def test_four_distinct_grants_fit_existing_run_limit():
    assert len(digest(memory_pins=[], connector_read_grant_pins=[pin(str(UUID(int=i))) for i in range(1, 5)])) == 64


def test_pin_bytes_count_towards_the_same_review_budget():
    assert digest(memory_pins=[], connector_read_grant_pins=[pin()], max_bytes=429) == CONNECTOR_DIGEST
    with pytest.raises(TaskBriefSnapshotTooLarge):
        digest(memory_pins=[], connector_read_grant_pins=[pin()], max_bytes=428)


def test_digest_primitive_does_not_open_model_or_preview_authority():
    with pytest.raises(ValidationError):
        TaskBrief.model_validate({**brief().model_dump(mode="json"), "connector_read_grant_pins": [pin()]})
    with pytest.raises(ValidationError):
        TaskBriefPreviewRequest.model_validate({"expected_sequence": 1, "brief": brief().model_dump(mode="json"),
                                                "memory_pins": [], "connector_read_grant_pins": [pin()]})
