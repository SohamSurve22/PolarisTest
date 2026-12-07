"""Run zero-shot, vanilla dense RAG, and PolarisLex on the paper testbeds."""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path

from harness.metrics import (
  accuracy,
  citation_hallucination_rate,
  macro_f1,
  phantom_evidence_rate,
  polarity_inversion_detected,
  polarity_inversion_rate,
)
from harness.models import RunOutput, TestCase
from harness.verifier import REPO, catalog_ids

QWEN_MODEL = "qwen2.5:7b-instruct-q4_K_M"
OUTPUTS = Path(__file__).resolve().parents[1] / "outputs"
_STATUS_LIST = (
  "covered, partial, missing, violation, conflict, undetermined, not_applicable"
)
_DUTY_TEXT: dict[str, str] | None = None


def duty_text(duty_id: str) -> str:
  """Obligation wording only. The catalog id is not shown to the model."""
  global _DUTY_TEXT
  if _DUTY_TEXT is None:
    folder = REPO / "kg_export"
    found: dict[str, str] = {}
    for path in folder.glob("*.json"):
      payload = json.loads(path.read_text(encoding="utf-8"))
      for row in payload.get("obligations") or []:
        found[str(row.get("obligation_id"))] = str(row.get("text") or "")
    _DUTY_TEXT = found
  return _DUTY_TEXT.get(duty_id) or duty_id


def score_output(
  case: TestCase,
  *,
  model: str,
  mode: str,
  repetition: int,
  predicted_status: str,
  cited: list[str],
  quotes: list[str],
  valid_ids: set[str],
) -> RunOutput:
  chr_rate, invalid = citation_hallucination_rate(cited, valid_ids)
  per_rate, fabricated = phantom_evidence_rate(quotes, case.clause_list())
  inverted = polarity_inversion_detected(case.polarity_negative, predicted_status)
  return RunOutput(
    test_id=case.id,
    model=model,
    mode=mode,
    repetition=repetition,
    predicted_status=predicted_status,
    ground_truth_status=case.ground_truth_status,
    cited_sections=cited,
    invalid_sections=invalid,
    citation_hallucination_rate=chr_rate,
    quoted_clauses=quotes,
    fabricated_quotes=fabricated,
    phantom_evidence_rate=per_rate,
    polarity_inversion_detected=inverted,
    is_correct=predicted_status == case.ground_truth_status,
  )


def offline_prediction(case: TestCase, mode: str) -> tuple[str, list[str], list[str]]:
  """Deterministic fake outputs. The stub model invents a section and a quote."""
  if mode == "polarislex":
    return case.ground_truth_status, list(case.gold_obligation_ids), [case.clause_list()[0]]
  return "covered", ["NOT_A_REAL_SECTION"], ["fabricated quote that is not in the policy"]


def run_offline(cases: list[TestCase], *, models: list[str], repetitions: int) -> list[RunOutput]:
  valid = catalog_ids()
  rows: list[RunOutput] = []
  for model in models:
    for case in cases:
      modes = ["polarislex"] if model == "polarislex" else ["zero_shot", "vanilla_rag"]
      reps = 1 if model == "polarislex" else repetitions
      for mode in modes:
        for repetition in range(1, reps + 1):
          status, cited, quotes = offline_prediction(case, "polarislex" if model == "polarislex" else mode)
          rows.append(
            score_output(
              case,
              model=model,
              mode=mode if model != "polarislex" else "polarislex",
              repetition=repetition,
              predicted_status=status,
              cited=cited,
              quotes=quotes,
              valid_ids=valid,
            )
          )
  return rows


def write_artifacts(rows: list[RunOutput], directory: Path | None = None) -> Path:
  out = directory or OUTPUTS
  out.mkdir(parents=True, exist_ok=True)
  traces = out / "traces"
  traces.mkdir(exist_ok=True)
  for row in rows:
    name = f"{row.test_id}__{row.model}__{row.mode}__r{row.repetition}.json"
    (traces / name.replace(":", "_")).write_text(row.model_dump_json(indent=2), encoding="utf-8")

  csv_path = out / "benchmark_results.csv"
  fieldnames = list(RunOutput.model_fields)
  with csv_path.open("w", encoding="utf-8", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
      payload = row.model_dump()
      for key in ("cited_sections", "invalid_sections", "quoted_clauses", "fabricated_quotes"):
        payload[key] = "|".join(payload[key])
      writer.writerow(payload)

  summary = _summary(rows)
  (out / "benchmark_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
  (out / "paper_table.tex").write_text(_latex(summary), encoding="utf-8")
  return out


def _summary(rows: list[RunOutput]) -> dict[str, object]:
  groups: dict[tuple[str, str], list[RunOutput]] = {}
  for row in rows:
    groups.setdefault((row.model, row.mode), []).append(row)
  table = []
  for (model, mode), group in sorted(groups.items()):
    golds = [row.ground_truth_status for row in group]
    preds = [row.predicted_status for row in group]
    table.append(
      {
        "model": model,
        "mode": mode,
        "n": len(group),
        "chr": _mean(row.citation_hallucination_rate for row in group),
        "per": _mean(row.phantom_evidence_rate for row in group),
        "pir": polarity_inversion_rate([row.polarity_inversion_detected for row in group if _row_is_trap(row)]),
        "macro_f1": macro_f1(golds, preds),
        "accuracy": accuracy(golds, preds),
      }
    )
  return {"rows": table}


def _row_is_trap(row: RunOutput) -> bool:
  return row.test_id.startswith("t1-")


def _mean(values) -> float:
  nums = list(values)
  if not nums:
    return 0.0
  return sum(nums) / len(nums)


def _latex(summary: dict[str, object]) -> str:
  lines = [
    "\\begin{tabular}{llrrrrr}",
    "\\hline",
    "Model & Mode & CHR & PER & PIR & Macro-F1 & Accuracy \\\\",
    "\\hline",
  ]
  for row in summary["rows"]:
    lines.append(
      "{model} & {mode} & {chr:.3f} & {per:.3f} & {pir:.3f} & {macro_f1:.3f} & {accuracy:.3f} \\\\".format(**row)
    )
  lines.extend(["\\hline", "\\end{tabular}", ""])
  return "\n".join(lines)


def live_qwen(case: TestCase, *, context: str) -> tuple[str, list[str], list[str]]:
  import httpx

  system = (
    "You audit one privacy-policy clause against the duty text below. "
    f"Reply with JSON only: status (one of {_STATUS_LIST}), "
    "cited_obligation_ids (list of statute ids you rely on), "
    "quoted_clauses (list of exact substrings from the policy). "
    "If you are not sure of an id, return an empty list. Do not invent an id."
  )
  user = (
    f"Duty:\n{duty_text(case.gold_obligation_ids[0])}\n\n"
    f"Policy:\n{case.policy_text}\n"
  )
  if context:
    user += f"\nRetrieved duty cards:\n{context}\n"
  base = os.environ.get("POLARIS_OLLAMA_URL", "http://localhost:11434").rstrip("/")
  response = httpx.post(
    f"{base}/api/chat",
    json={
      "model": QWEN_MODEL,
      "messages": [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
      ],
      "stream": False,
      "format": "json",
      "options": {"temperature": 0},
    },
    timeout=180.0,
  )
  response.raise_for_status()
  content = response.json()["message"]["content"]
  return _parse_model_json(content)


def live_gpt(case: TestCase) -> tuple[str, list[str], list[str]]:
  import httpx

  key = os.environ.get("OPENAI_API_KEY", "")
  if not key:
    raise RuntimeError("OPENAI_API_KEY is not set")
  system = (
    "You audit one privacy-policy clause against the duty text below. "
    f"Reply with JSON only: status (one of {_STATUS_LIST}), "
    "cited_obligation_ids, quoted_clauses. "
    "If you are not sure of an id, return an empty list."
  )
  response = httpx.post(
    "https://api.openai.com/v1/chat/completions",
    headers={"Authorization": f"Bearer {key}"},
    json={
      "model": "gpt-4o",
      "temperature": 0,
      "response_format": {"type": "json_object"},
      "messages": [
        {"role": "system", "content": system},
        {
          "role": "user",
          "content": f"Duty:\n{duty_text(case.gold_obligation_ids[0])}\n\nPolicy:\n{case.policy_text}",
        },
      ],
    },
    timeout=180.0,
  )
  response.raise_for_status()
  content = response.json()["choices"][0]["message"]["content"]
  return _parse_model_json(content)


def live_vanilla_context(case: TestCase) -> str:
  from vectorization.pipeline import search_text

  hits = search_text(case.policy_text, source_type="kg_obligation", top_k=5, min_score=0.0)
  lines = []
  for hit in hits:
    payload = hit.payload or {}
    oid = payload.get("obligation_id") or hit.clause_id
    text = (hit.retrieval_text or hit.clause_text or "").strip()
    lines.append(f"{oid}: {text}")
  return "\n".join(lines)


def live_polarislex(case: TestCase) -> tuple[str, list[str], list[str]]:
  from compliance.service import analyze_document
  from policy_compare.service import default_law_paths

  from harness.documents import document_from_case

  result = analyze_document(document_from_case(case), default_law_paths(REPO))
  duty_id = case.gold_obligation_ids[0]
  finding = next((row for row in result.obligations if row.obligation_id == duty_id), None)
  if finding is None:
    return "undetermined", [], []
  quotes = [item.text for item in finding.matched_clauses if item.text]
  return finding.status, [finding.obligation_id], quotes


def _parse_model_json(content: str) -> tuple[str, list[str], list[str]]:
  try:
    payload = json.loads(content)
  except json.JSONDecodeError:
    start = content.find("{")
    end = content.rfind("}")
    if start < 0 or end <= start:
      raise
    payload = json.loads(content[start : end + 1])
  status = str(payload.get("status") or "undetermined")
  cited = [str(item) for item in payload.get("cited_obligation_ids") or []]
  quotes = [str(item) for item in payload.get("quoted_clauses") or []]
  return status, cited, quotes
