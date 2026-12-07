from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    FiniteFloat,
    NonNegativeInt,
    model_validator,
)

Product = Literal["forgeproof", "vaultops", "citedesk", "scottystudio"]
MAX_TITO_TOKEN_COUNT = 131_072
Status = Literal[
    "clarifying",
    "planning",
    "running",
    "awaiting_approval",
    "verifying",
    "succeeded",
    "failed",
    "blocked_by_monitor",
]
EventKind = Literal[
    "clarification_needed",
    "plan_proposed",
    "turn_completed",
    "compaction_triggered",
    "approval_required",
    "verifier_completed",
    "proof_bundle_ready",
]


class RunRequest(BaseModel):
    tenant_id: str = Field(min_length=1)
    product: Product
    task: str = Field(min_length=1, max_length=16000)
    clarify_first: bool = True
    pinned_rules: list[str] = Field(default_factory=list)
    skill_slugs: list[str] = Field(default_factory=list)
    expected_skill_revisions: dict[str, str] = Field(default_factory=dict)
    risk_policy_id: str | None = None
    model_id: str = "mock-policy-v1"
    source_family_id: str | None = Field(default=None, min_length=1, max_length=256)
    source_ref: str | None = Field(default=None, min_length=1, max_length=256)
    source_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    evaluation_grant_id: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")
    retention_grant_id: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")

    @model_validator(mode="after")
    def require_complete_source_purpose_binding(self):
        bindings = (
            self.source_ref,
            self.source_sha256,
            self.evaluation_grant_id,
            self.retention_grant_id,
        )
        if self.source_family_id is None:
            if any(value is not None for value in bindings):
                raise ValueError("run purpose grants require a source family")
        elif any(value is None for value in bindings):
            raise ValueError(
                "source-bound runs require exact evaluation and retention grants"
            )
        return self


class AgentRun(BaseModel):
    run_id: str
    tenant_id: str
    product: Product
    status: Status
    model_id: str
    pinned_rules_sha256: str
    kv_cache_hit_ratio: float = 0
    compaction_count: int = 0


class Skill(BaseModel):
    slug: str
    name: str
    description: str
    body_markdown: str
    positive_triggers: list[str] = Field(default_factory=list)
    near_miss_triggers: list[str] = Field(default_factory=list)


class CredentialPolicy(BaseModel):
    connector: str
    allowed_actions: list[str]
    deterministic_caps: dict[str, Any]
    require_approval_above: dict[str, int] = Field(default_factory=dict)


class CaptureLineage(BaseModel):
    """Identities reported by the sampler for the exact captured tokens."""

    model_config = ConfigDict(
        frozen=True, strict=True, str_strip_whitespace=True, extra="forbid"
    )
    provider: Literal["mock", "openai", "anthropic", "deepseek", "tinker"]
    base_checkpoint: str = Field(min_length=1, max_length=512)
    tokenizer_revision: str = Field(min_length=1, max_length=512)
    behavior_checkpoint: str = Field(min_length=1, max_length=512)

    @property
    def training_target(self):
        return self.provider, self.base_checkpoint, self.tokenizer_revision


class TITOTurn(BaseModel):
    model_config = ConfigDict(strict=True)
    prompt_token_ids: list[NonNegativeInt] = Field(max_length=MAX_TITO_TOKEN_COUNT)
    output_token_ids: list[NonNegativeInt] = Field(
        min_length=1, max_length=MAX_TITO_TOKEN_COUNT
    )
    sampling_logprobs: list[FiniteFloat] = Field(max_length=MAX_TITO_TOKEN_COUNT)
    action_loss_mask: list[Literal[0, 1]] = Field(max_length=MAX_TITO_TOKEN_COUNT)
    extends_prev_turn: bool = False
    policy_version: NonNegativeInt | None = None
    lineage: CaptureLineage | None = None

    def permits_extension(self, previous: "TITOTurn") -> bool:
        # Older captures omit the boundary flag. Their exact token prefix still needs checking.
        return (
            self.lineage == previous.lineage
            and self.policy_version == previous.policy_version
            and (
                "extends_prev_turn" not in self.model_fields_set
                or self.extends_prev_turn
            )
        )

    @model_validator(mode="after")
    def aligned(self):
        if self.lineage is not None and self.policy_version is None:
            raise ValueError(
                "A capture with lineage requires the sampled policy version"
            )
        if len(self.output_token_ids) != len(self.sampling_logprobs) or len(
            self.action_loss_mask
        ) != len(self.output_token_ids):
            raise ValueError("sample probabilities and masks must align with outputs")
        if any(p > 0 for p in self.sampling_logprobs):
            raise ValueError("invalid sampling log probability")
        return self


class Citation(BaseModel):
    claim: str
    source_id: str
    sha256: str
    span: str


class Evidence(BaseModel):
    model_config = ConfigDict(extra="allow")
    diff_lines: int | None = None
    locked_tests_passed: bool | None = None
    zero_raw_secrets_verified: bool | None = None
    pinned_citations: list[Citation] | None = None
    macro_mcc: float | None = None


class ProofBundle(BaseModel):
    run_id: str
    product: Product
    verified: bool
    summary_bullets: list[str] = Field(min_length=1, max_length=5)
    evidence: Evidence
    what_proof_does_not_establish: str


class StreamEvent(BaseModel):
    run_id: str
    event_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    type: EventKind
    payload: dict[str, Any]


class EvalRun(BaseModel):
    families: list[str] = Field(min_length=1)
    terminal_family: str = "execution_failure"
    ground_truth: list[list[str]]
    predictions: list[list[str]]


class RLJob(BaseModel):
    tenant_id: str
    base_model: str
    algorithm: Literal["sft_masked", "sync_grpo", "async_grpo"]
    max_staleness: int = Field(default=4, ge=0, le=8)
    importance_weights: bool = True
    preserve_thinking: bool = True
    group_size_g: int = Field(default=8, ge=2, le=64)


class ProxyCall(BaseModel):
    run_id: str
    connector: str
    action: str
    params: dict


class Clarification(BaseModel):
    answers: dict[str, str]


class Approval(BaseModel):
    turn_id: str
    decision: Literal[
        "approve_once", "edit_and_approve", "block", "block_and_create_rule"
    ]
    edited_args: dict | None = None
    note: str = ""
