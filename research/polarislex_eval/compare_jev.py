"""Score the matcher and Jev on the same gold duties.

Writes research/polarislex_eval/outputs/jev_vs_matcher.json.
Does not edit the paper table or the earlier benchmark outputs.
"""

from __future__ import annotations

import json
import sys
import threading
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVAL = Path(__file__).resolve().parent
for rel in (
    EVAL,
    ROOT / "compliance" / "src",
    ROOT / "document_pipeline" / "src",
    ROOT / "vectorization" / "src",
    ROOT / "policy_compare" / "src",
    ROOT / "graph_builder" / "src",
    ROOT / "rag" / "src",
):
    entry = str(rel)
    if entry not in sys.path:
        sys.path.insert(0, entry)

from compliance.applicability import default_entity_profile  # noqa: E402
from compliance.benchmark_cases import FAIL_TEXTS, PARTIAL_TEXTS, PASS_TEXTS  # noqa: E402
from compliance.jev import (  # noqa: E402
    JevDailyQuota,
    JevError,
    bind_gemini_key,
    load_gemini_api_keys,
    run_workers,
)
from compliance.jev_wire import jev  # noqa: E402
from compliance.service import AnalyzeError, analyze_document  # noqa: E402
from document_pipeline.models.clause import Clause  # noqa: E402
from document_pipeline.models.context import ContextualClause  # noqa: E402
from document_pipeline.models.entity import EntityClause, EntityDocument  # noqa: E402
from document_pipeline.models.metadata import DocumentFormat, DocumentMetadata, Span  # noqa: E402
from document_pipeline.models.semantic import ClassifiedClause, StructuralRole  # noqa: E402
from harness.metrics import (  # noqa: E402
    accuracy,
    macro_f1,
    polarity_inversion_detected,
    polarity_inversion_rate,
)
from harness.verifier import load_cases  # noqa: E402
from policy_compare.service import default_law_paths  # noqa: E402

OUT = EVAL / "outputs" / "jev_vs_matcher.json"
LAWS = default_law_paths(ROOT)
_tls = threading.local()
_real = jev._client
_use_empty_search = False
_fallback_used = False
_write_lock = threading.Lock()


def _labeled_only(payload: dict[str, object]) -> dict[str, object]:
    duty_id = str(payload.get("obligation_id") or "")
    wanted = getattr(_tls, "wanted", set())
    if duty_id not in wanted:
        raise JevError("unlabeled duty")
    called = getattr(_tls, "called", None)
    if called is None:
        _tls.called = called = []
    called.append(duty_id)
    return _real(payload)


def _document(texts: list[str], filename: str, document_id: str) -> EntityDocument:
    entity_clauses = []
    for index, text in enumerate(texts, start=1):
        clause = Clause(
            clause_id=f"S{index:03d}_C001",
            section_id=f"S{index:03d}",
            section_title=filename,
            document_id=document_id,
            document_type=DocumentFormat.TXT,
            clause_text=text,
            span=Span(start=0, end=len(text)),
        )
        classified = ClassifiedClause(
            clause=clause,
            role=StructuralRole.STATEMENT,
            confidence=1.0,
            classification_reason=[],
        )
        entity_clauses.append(
            EntityClause(contextual_clause=ContextualClause(classified_clause=classified), entities=[])
        )
    return EntityDocument(
        metadata=DocumentMetadata(
            document_id=document_id,
            filename=filename,
            format=DocumentFormat.TXT,
        ),
        entity_clauses=entity_clauses,
    )


def _analyze(document: EntityDocument, profile=None):
    global _fallback_used
    kwargs = {}
    if profile is not None:
        kwargs["profile"] = profile
    if _use_empty_search:
        return analyze_document(document, LAWS, search=lambda _: [], **kwargs)
    try:
        return analyze_document(document, LAWS, **kwargs)
    except AnalyzeError:
        try:
            return analyze_document(document, LAWS, **kwargs)
        except AnalyzeError:
            _fallback_used = True
            print("retrieval unavailable for one duty; empty search")
            return analyze_document(document, LAWS, search=lambda _: [], **kwargs)


def _row(row_id, source, duty_id, gold, allowed, polarity, finding, tier=""):
    jev_status = str(finding.jev_status or "") if finding is not None else ""
    matcher = finding.status if finding is not None else ""
    return {
        "id": row_id,
        "source": source,
        "tier": tier,
        "duty_id": duty_id,
        "gold": gold,
        "allowed": allowed,
        "single_label": len(allowed) == 1,
        "polarity_negative": polarity,
        "matcher": matcher,
        "jev": jev_status,
        "jev_called": duty_id in getattr(_tls, "called", []),
    }


def _score_document(texts, filename, document_id, duties, source, profile=None, tier=""):
    _tls.called = []
    _tls.wanted = set(duties)
    result = _analyze(_document(texts, filename, document_id), profile=profile)
    by_id = {item.obligation_id: item for item in result.obligations}
    rows = []
    for duty_id, allowed in duties.items():
        gold = allowed[0] if len(allowed) == 1 else ""
        rows.append(
            _row(
                f"{source}:{duty_id}",
                source,
                duty_id,
                gold,
                allowed,
                False,
                by_id.get(duty_id),
                tier,
            )
        )
    return rows


def _per_status(golds: list[str], preds: list[str]) -> list[dict[str, object]]:
    labels = sorted(set(golds) | set(preds))
    table = []
    for label in labels:
        tp = sum(gold == label and pred == label for gold, pred in zip(golds, preds))
        fp = sum(gold != label and pred == label for gold, pred in zip(golds, preds))
        fn = sum(gold == label and pred != label for gold, pred in zip(golds, preds))
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 0.0 if precision + recall == 0 else 2 * precision * recall / (precision + recall)
        table.append(
            {
                "status": label,
                "precision": precision,
                "recall": recall,
                "f1": f1,
                "support": sum(gold == label for gold in golds),
            }
        )
    return table


def _system_metrics(rows: list[dict], field: str) -> dict[str, object]:
    usable = []
    for row in rows:
        if not row["single_label"]:
            continue
        predicted = row[field]
        if field == "jev" and (not row["jev_called"] or not predicted):
            continue
        if not predicted:
            continue
        usable.append(row)
    golds = [row["gold"] for row in usable]
    preds = [row[field] for row in usable]
    pir_rows = [row for row in usable if row["polarity_negative"]]
    flags = [polarity_inversion_detected(True, row[field]) for row in pir_rows]
    return {
        "n": len(usable),
        "accuracy": accuracy(golds, preds),
        "macro_f1": macro_f1(golds, preds),
        "polarity_inversion": polarity_inversion_rate(flags),
        "polarity_n": len(pir_rows),
        "per_status": _per_status(golds, preds),
    }


def _retrieval_label() -> str:
    if _use_empty_search:
        return "empty search"
    if _fallback_used:
        return "qdrant kg_obligation, some empty search"
    return "qdrant kg_obligation"


def _retrieval_ready() -> bool:
    import httpx

    try:
        qdrant = httpx.get("http://localhost:6333/readyz", timeout=2.0)
        ollama = httpx.get("http://localhost:11434/api/tags", timeout=2.0)
    except httpx.HTTPError:
        return False
    return qdrant.status_code == 200 and ollama.status_code == 200


def _safe(exc: BaseException) -> str:
    text = str(exc)
    if "Bearer " in text or "sk-" in text or any(len(part) > 40 for part in text.split()):
        return type(exc).__name__
    return f"{type(exc).__name__}: {text[:180]}"


def _replace(rows: list[dict], produced: list[dict]) -> list[dict]:
    fresh = {row["id"] for row in produced}
    return [row for row in rows if row["id"] not in fresh] + produced


def _write(rows: list[dict]) -> None:
    single = [row for row in rows if row["single_label"]]
    both = [row for row in single if row["matcher"] and row["jev"]]
    disagree = sum(1 for row in both if row["matcher"] != row["jev"])
    allowed_rows = [row for row in rows if not row["single_label"]]
    payload = {
        "model": jev.model_name,
        "scored_on": date.today().isoformat(),
        "retrieval": _retrieval_label(),
        "matcher": _system_metrics(rows, "matcher"),
        "jev": _system_metrics(rows, "jev"),
        "disagreements": disagree,
        "compared_pairs": len(both),
        "jev_not_called": sum(1 for row in single if not row["jev_called"]),
        "allowed_checks": [
            {
                "id": row["id"],
                "duty_id": row["duty_id"],
                "allowed": row["allowed"],
                "matcher": row["matcher"],
                "jev": row["jev"],
                "matcher_in_allowed": row["matcher"] in row["allowed"],
                "jev_in_allowed": bool(row["jev"]) and row["jev"] in row["allowed"],
            }
            for row in allowed_rows
        ],
        "rows": rows,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _jobs(done: set[str]) -> list[dict]:
    jobs: list[dict] = []
    for case in load_cases(EVAL / "testbeds"):
        if case.id in done:
            continue
        duty_id = case.gold_obligation_ids[0]
        jobs.append(
            {
                "texts": case.clause_list(),
                "filename": case.policy_name,
                "document_id": case.id,
                "duties": {duty_id: [case.ground_truth_status]},
                "source": "testbed",
                "profile": None,
                "tier": case.tier,
                "force_id": case.id,
                "polarity": case.polarity_negative,
            }
        )
    gold_pass = json.loads((ROOT / "compliance/tests/benchmark/gold_pass.json").read_text())
    gold_fail = json.loads((ROOT / "compliance/tests/benchmark/gold_fail.json").read_text())
    gold_partial = json.loads((ROOT / "compliance/tests/benchmark/gold_partial.json").read_text())
    gold_na = json.loads((ROOT / "compliance/tests/benchmark/gold_na.json").read_text())
    catalog = [
        ("gold_pass", PASS_TEXTS, "privacy_policy_1.txt", gold_pass["must_status"], None),
        ("gold_fail", FAIL_TEXTS, "Fail_Policy.txt", {duty_id: ["violation"] for duty_id in gold_fail["violation_ids"]}, None),
        ("gold_partial", PARTIAL_TEXTS, "Partial_Policy.txt", {"CERTIN_DIR_2": gold_partial["certin_dir_2"]}, None),
        ("gold_na", PASS_TEXTS, "na.txt", {duty_id: ["not_applicable"] for duty_id in gold_na["dpdp_fiduciary_ids"]}, default_entity_profile(roles=gold_na["roles"])),
    ]
    for source, texts, filename, duties, profile in catalog:
        for duty_id, allowed in duties.items():
            row_id = f"{source}:{duty_id}"
            if row_id in done:
                continue
            jobs.append(
                {
                    "texts": texts,
                    "filename": filename,
                    "document_id": source,
                    "duties": {duty_id: allowed},
                    "source": source,
                    "profile": profile,
                    "tier": "",
                    "force_id": "",
                    "polarity": False,
                }
            )
    return jobs


def _run_job(slot: int, key: str, job: dict) -> list[dict]:
    bind_gemini_key(key)
    jev.clear_quota()
    produced = _score_document(
        job["texts"],
        job["filename"],
        job["document_id"],
        job["duties"],
        job["source"],
        profile=job["profile"],
        tier=job["tier"],
    )
    if jev.quota_hit():
        jev.clear_quota()
        raise JevDailyQuota("daily")
    if job["force_id"]:
        produced[0]["id"] = job["force_id"]
        produced[0]["polarity_negative"] = job["polarity"]
    label = produced[0]["id"]
    print(f"slot {slot + 1} model={jev.model_name} {label}")
    return produced


def main() -> None:
    keys = load_gemini_api_keys()
    if not keys:
        print("Gemini keys are empty; comparison not scored")
        return
    print(f"gemini keys {len(keys)} model={jev.model_name}")
    global _use_empty_search
    if not _retrieval_ready():
        _use_empty_search = True
        print("retrieval unavailable; scoring with empty search")
    jev._client = _labeled_only
    done: set[str] = set()
    rows: list[dict] = []
    if OUT.is_file():
        previous = json.loads(OUT.read_text(encoding="utf-8"))
        rows = list(previous.get("rows") or [])
        done = {
            row["id"]
            for row in rows
            if row.get("jev") or (not row.get("jev_called") and row.get("matcher") == "not_applicable")
        }
        print(f"resuming {len(done)} scored rows")
    jobs = _jobs(done)
    state = {"rows": rows}

    def run(slot: int, key: str, job: dict) -> list[dict]:
        try:
            produced = _run_job(slot, key, job)
        except JevDailyQuota:
            print(f"slot {slot + 1} daily quota")
            raise
        except Exception as exc:
            print(f"slot {slot + 1} failed: {_safe(exc)}")
            raise
        with _write_lock:
            state["rows"] = _replace(state["rows"], produced)
            _write(state["rows"])
        return produced

    try:
        run_workers(keys, jobs, run)
    finally:
        jev._client = _real
    if state["rows"]:
        _write(state["rows"])
        print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
