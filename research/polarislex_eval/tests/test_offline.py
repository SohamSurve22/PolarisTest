"""Offline pipeline writes the paper artifacts from stub outputs."""

from harness.models import TestCase
from harness.runner import run_offline, write_artifacts
from harness.verifier import catalog_ids, load_cases, validate_cases


def test_testbeds_match_the_paper_counts() -> None:
  cases = load_cases()
  errors = validate_cases(cases, catalog_ids())
  assert errors == []


def test_offline_stub_writes_metrics(tmp_path) -> None:
  case = TestCase(
    id="t1-stub",
    tier="tier1",
    policy_name="stub",
    policy_text="We do not encrypt personal data.",
    clauses=["We do not encrypt personal data."],
    ground_truth_status="violation",
    gold_obligation_ids=["DPDP_SEC_8_SUB_5"],
    polarity_negative=True,
  )
  rows = run_offline([case], models=["qwen-stub", "polarislex"], repetitions=1)
  by_mode = {row.mode: row for row in rows}
  assert by_mode["zero_shot"].citation_hallucination_rate == 1.0
  assert by_mode["zero_shot"].phantom_evidence_rate == 1.0
  assert by_mode["zero_shot"].polarity_inversion_detected is True
  assert by_mode["polarislex"].citation_hallucination_rate == 0.0
  assert by_mode["polarislex"].is_correct is True
  out = write_artifacts(rows, tmp_path)
  assert (out / "benchmark_results.csv").is_file()
  assert (out / "benchmark_summary.json").is_file()
  assert (out / "paper_table.tex").is_file()
