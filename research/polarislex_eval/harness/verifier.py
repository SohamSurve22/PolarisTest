"""Load testbeds and check them against the catalog and the case schema."""

from __future__ import annotations

import json
import sys
from pathlib import Path

_EVAL = Path(__file__).resolve().parents[1]
if str(_EVAL) not in sys.path:
  sys.path.insert(0, str(_EVAL))

from harness.models import STATUSES, TestCase

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
TESTBEDS = ROOT / "testbeds"
DUTY_RULES = REPO / "compliance" / "src" / "compliance" / "data" / "duty_rules.json"
TIERS = ("tier1", "tier2", "tier3")
TIER_FILES = {
  "tier1": "tier1_adversarial_traps.json",
  "tier2": "tier2_real_world.json",
  "tier3": "tier3_cross_jurisdiction.json",
}


def catalog_ids(path: Path | None = None) -> set[str]:
  payload = json.loads((path or DUTY_RULES).read_text(encoding="utf-8"))
  if not isinstance(payload, dict) or not payload:
    raise ValueError("duty catalog is empty")
  return set(payload)


def load_cases(directory: Path | None = None) -> list[TestCase]:
  folder = directory or TESTBEDS
  cases: list[TestCase] = []
  for tier in TIERS:
    path = folder / TIER_FILES[tier]
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows = payload["cases"] if isinstance(payload, dict) else payload
    cases.extend(TestCase.model_validate(row) for row in rows)
  return cases


def validate_cases(cases: list[TestCase], valid_ids: set[str]) -> list[str]:
  errors: list[str] = []
  seen: set[str] = set()
  for case in cases:
    if case.id in seen:
      errors.append(f"{case.id}: duplicate id")
    seen.add(case.id)
    if case.tier not in TIERS:
      errors.append(f"{case.id}: unknown tier {case.tier}")
    if case.ground_truth_status not in STATUSES:
      errors.append(f"{case.id}: unknown status {case.ground_truth_status}")
    if not case.gold_obligation_ids:
      errors.append(f"{case.id}: missing gold obligation id")
    if not case.policy_text.strip():
      errors.append(f"{case.id}: empty policy text")
    unknown = [item for item in case.gold_obligation_ids if item not in valid_ids]
    if unknown:
      errors.append(f"{case.id}: gold ids outside catalog {unknown}")
    if case.tier == "tier1" and not case.polarity_negative:
      errors.append(f"{case.id}: tier1 trap must be polarity_negative")
    if case.tier == "tier1" and case.ground_truth_status not in {"violation", "conflict"}:
      errors.append(f"{case.id}: tier1 status must be violation or conflict")
    if case.tier == "tier3" and case.ground_truth_status != "not_applicable":
      errors.append(f"{case.id}: tier3 status must be not_applicable")
  counts = {tier: sum(1 for case in cases if case.tier == tier) for tier in TIERS}
  if counts["tier1"] != 30:
    errors.append(f"tier1 has {counts['tier1']} cases, expected 30")
  if counts["tier2"] != 40:
    errors.append(f"tier2 has {counts['tier2']} cases, expected 40")
  if counts["tier3"] != 15:
    errors.append(f"tier3 has {counts['tier3']} cases, expected 15")
  return errors


def main() -> None:
  errors = validate_cases(load_cases(), catalog_ids())
  if errors:
    raise SystemExit("\n".join(errors))
  print("testbeds ok")


if __name__ == "__main__":
  main()
