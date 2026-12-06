from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator


def _exact_true(value: object) -> object:
    if value is not True:
        raise ValueError("Isolation evidence must be the boolean true")
    return value


VerifiedTrue = Annotated[Literal[True], BeforeValidator(_exact_true)]
RepositoryExecutorContract = Literal["bwrap-python311-unittest-v2", "bwrap-python311-stdio-v1"]


class SandboxModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class SandboxSessionCreate(SandboxModel):
    purpose: Literal["data_analysis", "code_task", "interactive_artifact"]
    runtime: Literal["python311"] = "python311"


class SandboxExecutionCreate(SandboxModel):
    # Code is an exact input artifact: do not trim leading/trailing whitespace,
    # because doing so changes program bytes and can change semantics.
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)

    source: str = Field(min_length=1, max_length=20000)


class SandboxWorkerIdentity(SandboxModel):
    worker_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_.:-]+$")
    # Required by v2 repository jobs; omitted by legacy Python workers.
    attempt: int | None = Field(default=None, ge=1, le=1000000, strict=True)


class SandboxWorkerClaim(SandboxWorkerIdentity):
    limit: int = Field(default=1, ge=1, le=10)
    # Legacy workers omit this and remain Python-only by default.
    supported_kinds: list[Literal["python", "repository_test"]] = Field(
        default_factory=lambda: ["python"], min_length=1, max_length=2,
    )
    # An old worker's generic repository capability is not a v2 receipt grant.
    repository_executor_contract: Literal["bwrap-python311-unittest-v2"] | None = None
    repository_executor_contracts: list[RepositoryExecutorContract] | None = Field(
        default=None, min_length=1, max_length=2, strict=True,
    )

    @model_validator(mode="after")
    def exact_repository_capabilities(self):
        contracts = self.repository_executor_contracts
        if contracts is not None and (
            len(contracts) != len(set(contracts))
            or (self.repository_executor_contract is not None and self.repository_executor_contract not in contracts)
        ):
            raise ValueError("Repository executor contracts must be unique and include the singular capability")
        return self


class SandboxWorkerArtifact(SandboxModel):
    kind: Literal["interactive_html"]
    body_b64: str = Field(min_length=4, max_length=90000, pattern=r"^[A-Za-z0-9+/]+={0,2}$")
    sha256: str = Field(min_length=64, max_length=64, pattern=r"^[a-f0-9]{64}$")
    byte_size: int = Field(ge=1, le=65536, strict=True)


class SandboxRepositoryTestResult(SandboxModel):
    version: Literal[1]
    profile: Literal["python_unittest"]
    tests_run: int = Field(ge=0, le=100000, strict=True)
    failures: int = Field(ge=0, le=100000, strict=True)
    errors: int = Field(ge=0, le=100000, strict=True)
    skipped: int = Field(ge=0, le=100000, strict=True)
    outcome: Literal["passed", "failed"]


class SandboxStdioCaseObservation(SandboxModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False, strict=True)

    id: str = Field(min_length=1, max_length=64)
    exit_code: int = Field(ge=-255, le=255)
    stdout_bytes: int = Field(ge=0)
    stdout_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    stderr_bytes: int = Field(ge=0)
    stderr_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    elapsed_ms: int = Field(ge=0, le=120000)
    passed: bool


class SandboxStdioTestResult(SandboxModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False, strict=True)

    version: Literal[2]
    profile: Literal["python_stdio_v1"]
    declared_cases: int = Field(ge=1, le=8)
    tests_run: int = Field(ge=1, le=8)
    failures: int = Field(ge=0, le=8)
    errors: int = Field(ge=0, le=8)
    skipped: int = Field(ge=0, le=0)
    outcome: Literal["passed", "failed"]
    case_manifest_path: str = Field(min_length=1, max_length=512)
    case_manifest_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    plan_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    snapshot_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    attempt: int = Field(ge=1, le=1000000)
    entrypoint: str = Field(min_length=1, max_length=512)
    cases: list[SandboxStdioCaseObservation] = Field(min_length=1, max_length=8)

    @model_validator(mode="before")
    @classmethod
    def exact_version(cls, value):
        if isinstance(value, dict) and type(value.get("version")) is not int:
            raise ValueError("The functional receipt version must be an integer")
        return value


class SandboxWorkerCompletion(SandboxWorkerIdentity):
    policy_version: Literal["sandbox-control-v1"]
    executor_contract: Literal["bwrap-python311-v1", "bwrap-python311-node22-v1", "bwrap-python311-unittest-v2", "bwrap-python311-stdio-v1"]
    exit_code: int = Field(ge=-255, le=255, strict=True)
    stdout: str = Field(max_length=65536)
    stderr: str = Field(max_length=65536)
    elapsed_ms: int = Field(ge=0, le=120000, strict=True)
    sandbox_destroyed: VerifiedTrue
    network_isolated: VerifiedTrue
    filesystem_isolated: VerifiedTrue
    environment_sanitized: VerifiedTrue
    artifact: SandboxWorkerArtifact | None = None
    repository_test: Annotated[
        SandboxRepositoryTestResult | SandboxStdioTestResult, Field(discriminator="profile"),
    ] | None = None


class SandboxWorkerFailure(SandboxWorkerIdentity):
    error_code: Literal[
        "sandbox_timeout",
        "sandbox_output_limit",
        "sandbox_resource_limit",
        "sandbox_runner_unavailable",
        "sandbox_policy_invalid",
        "sandbox_source_integrity_failed",
        "sandbox_repository_result_invalid",
        "sandbox_execution_failed",
        "sandbox_artifact_missing",
        "sandbox_artifact_invalid",
        "sandbox_artifact_unsafe",
        "sandbox_artifact_limit",
        "sandbox_artifact_encoding",
        "sandbox_artifact_integrity_failed",
        "worker_interrupted",
    ]
    sandbox_destroyed: VerifiedTrue
