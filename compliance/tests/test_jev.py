"""Path B: fake Jev client, statuses unchanged, undetermined, no 503."""

from __future__ import annotations

from compliance.jev import JevDailyQuota, gemini_keys_from_text, run_workers
from compliance.models import ObligationStatus, ObligationFinding
from compliance.service import analyze_document
from compliance.jev_wire import jev
from policy_compare.service import default_law_paths
from document_pipeline.models.clause import Clause
from document_pipeline.models.context import ContextualClause
from document_pipeline.models.entity import EntityClause, EntityDocument
from document_pipeline.models.metadata import DocumentFormat, DocumentMetadata, Span
from document_pipeline.models.semantic import ClassifiedClause, StructuralRole
from pathlib import Path

from compliance.duty_rules import DutyRule

ROOT = Path(__file__).resolve().parents[2]
LAWS = default_law_paths(ROOT)


def _clause(text: str, clause_id: str = "S002_C001") -> Clause:
    return Clause(
        clause_id=clause_id,
        section_id="S002",
        section_title="Security",
        document_id="DOC_x",
        document_type=DocumentFormat.TXT,
        clause_text=text,
        span=Span(start=0, end=len(text)),
    )


def _document(*clauses: Clause) -> EntityDocument:
    entity_clauses = []
    for clause in clauses:
        classified = ClassifiedClause(
            clause=clause,
            role=StructuralRole.STATEMENT,
            confidence=1.0,
            classification_reason=[],
        )
        entity_clauses.append(
            EntityClause(
                contextual_clause=ContextualClause(classified_clause=classified),
                entities=[],
            )
        )
    return EntityDocument(
        metadata=DocumentMetadata(
            document_id="DOC_x",
            filename="policy.txt",
            format=DocumentFormat.TXT,
        ),
        entity_clauses=entity_clauses,
    )


class _FakeJevClient:
    """Deterministic payload callable. An out-of-set status is returned raw so
    the sidecar mapping in _jev_block can turn it into undetermined."""

    def __init__(self, status: str = "covered", clause_ids: list[str] | None = None):
        self.status = status
        self.clause_ids = clause_ids or []
        self.calls: list[dict[str, object]] = []

    def __call__(self, payload: dict[str, object]) -> dict[str, object]:
        self.calls.append(payload)
        if self.status not in ObligationStatus.__args__:
            return {"status": self.status, "clause_ids": [], "reason": "bad", "confidence": 0.0}
        return {
            "status": self.status,
            "clause_ids": list(self.clause_ids),
            "reason": f"Jev says {self.status}",
            "confidence": 0.8,
        }


def _rule() -> DutyRule:
    return DutyRule(
        roles_any=["ENTITY_DATA_FIDUCIARY"],
        document_types=["privacy_policy"],
        requirement_elements=[
            DutyRule.model_fields["requirement_elements"].default_factory[0](
                id="encryption", label="Encryption", keywords=["encrypt"]
            )
        ],
        contradiction_cues=["we do not encrypt"],
        generic_phrases=["applicable law"],
    )


def test_jev_status_is_sidecar_and_status_unchanged() -> None:
    client = _FakeJevClient(status="covered", clause_ids=["S002_C001"])
    original = jev._client
    try:
        jev._client = client
        result = analyze_document(_document(_clause("We encrypt.")), LAWS, search=lambda _: [])
    finally:
        jev._client = original

    row = next(r for r in result.obligations if r.obligation_id == "DPDP_SEC_8_SUB_5")
    assert row.status == "partial"
    assert row.jev_status == "covered"
    assert row.jev_clause_ids == ["S002_C001"]
    assert row.jev_confidence == 0.8


def test_jev_out_of_set_is_undetermined() -> None:
    client = _FakeJevClient(status="bogus")
    original = jev._client
    try:
        jev._client = client
        result = analyze_document(_document(_clause("We encrypt.")), LAWS, search=lambda _: [])
    finally:
        jev._client = original

    row = next(r for r in result.obligations if r.obligation_id == "DPDP_SEC_8_SUB_5")
    assert row.status == "partial"
    assert row.jev_status == "undetermined"
    assert row.jev_reason == "bad"


def test_jev_error_does_not_503() -> None:
    original = jev._client
    try:
        jev._client = None  # type: ignore[assignment]
        result = analyze_document(_document(_clause("We encrypt.")), LAWS, search=lambda _: [])
    finally:
        jev._client = original

    assert result.obligations, "Path A must stay usable when Jev fails"
    row = result.obligations[0]
    assert row.jev_status == ""


def test_jev_not_called_for_not_applicable() -> None:
    client = _FakeJevClient(status="violation")
    original = jev._client
    try:
        jev._client = client
        from compliance.applicability import default_entity_profile
        from compliance.service import analyze_document
        result = analyze_document(
            _document(_clause("We encrypt.")),
            LAWS,
            search=lambda _: [],
            profile=default_entity_profile(roles=()),
        )
    finally:
        jev._client = original

    row = next(r for r in result.obligations if r.obligation_id == "DPDP_SEC_8_SUB_5")
    assert row.status == "not_applicable"
    assert row.jev_status == ""


def test_gemini_keys_skip_openai_line() -> None:
    raw = "API key: sk-test\n\nlab 1 gemini-one\nlab 2 gemini-two\n"
    assert gemini_keys_from_text(raw) == ["gemini-one", "gemini-two"]
    assert jev.model_name == "gemini-4-hydrogen"


def test_retired_key_returns_duty_to_a_live_key() -> None:
    def run(slot: int, key: str, job: str) -> tuple[str, str]:
        if key == "spent":
            raise JevDailyQuota("daily")
        return key, job

    results, leftover = run_workers(["spent", "live"], ["duty-a"], run)
    assert leftover == []
    assert results == [("live", "duty-a")]
    assert jev.model_name == "gemini-4-hydrogen"
