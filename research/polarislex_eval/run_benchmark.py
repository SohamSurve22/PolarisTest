"""Master script for the PolarisLex paper benchmark."""

from __future__ import annotations

import argparse
import os
import sys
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

from harness.runner import (  # noqa: E402
  QWEN_MODEL,
  live_gpt,
  live_polarislex,
  live_qwen,
  live_vanilla_context,
  run_offline,
  score_output,
  write_artifacts,
)
from harness.verifier import catalog_ids, load_cases, validate_cases  # noqa: E402


def _active_models(requested: list[str]) -> list[str]:
  models = []
  for name in requested:
    if name == "gpt-4o" and not os.environ.get("OPENAI_API_KEY"):
      print("skipping gpt-4o: OPENAI_API_KEY is not set")
      continue
    models.append(name)
  return models


def _run_live(cases, models: list[str], repetitions: int):
  valid = catalog_ids()
  rows = []
  for model in models:
    for index, case in enumerate(cases, start=1):
      if index == 1 or index % 10 == 0:
        print(f"{model} case {index}/{len(cases)}", flush=True)
      if model == "polarislex":
        try:
          status, cited, quotes = live_polarislex(case)
        except Exception as exc:
          print(f"{case.id} polarislex failed: {exc}")
          status, cited, quotes = "undetermined", [], []
        rows.append(
          score_output(
            case,
            model=model,
            mode="polarislex",
            repetition=1,
            predicted_status=status,
            cited=cited,
            quotes=quotes,
            valid_ids=valid,
          )
        )
        continue
      for repetition in range(1, repetitions + 1):
        if model == "gpt-4o":
          try:
            status, cited, quotes = live_gpt(case)
          except Exception as exc:
            print(f"{case.id} gpt-4o failed: {exc}")
            status, cited, quotes = "undetermined", [], []
          rows.append(
            score_output(
              case,
              model=model,
              mode="zero_shot",
              repetition=repetition,
              predicted_status=status,
              cited=cited,
              quotes=quotes,
              valid_ids=valid,
            )
          )
          continue
        try:
          status, cited, quotes = live_qwen(case, context="")
        except Exception as exc:
          print(f"{case.id} zero_shot failed: {exc}")
          status, cited, quotes = "undetermined", [], []
        rows.append(
          score_output(
            case,
            model=QWEN_MODEL,
            mode="zero_shot",
            repetition=repetition,
            predicted_status=status,
            cited=cited,
            quotes=quotes,
            valid_ids=valid,
          )
        )
        try:
          context = live_vanilla_context(case)
          status, cited, quotes = live_qwen(case, context=context)
        except Exception as exc:
          print(f"{case.id} vanilla_rag failed: {exc}")
          status, cited, quotes = "undetermined", [], []
        rows.append(
          score_output(
            case,
            model=QWEN_MODEL,
            mode="vanilla_rag",
            repetition=repetition,
            predicted_status=status,
            cited=cited,
            quotes=quotes,
            valid_ids=valid,
          )
        )
  return rows


def main() -> None:
  parser = argparse.ArgumentParser()
  parser.add_argument("--mode", choices=("offline", "live"), default="live")
  parser.add_argument("--models", default=f"{QWEN_MODEL},polarislex")
  parser.add_argument("--repetitions", type=int, default=3)
  args = parser.parse_args()
  cases = load_cases()
  errors = validate_cases(cases, catalog_ids())
  if errors:
    raise SystemExit("\n".join(errors))
  requested = [item.strip() for item in args.models.split(",") if item.strip()]
  models = _active_models(requested)
  if args.mode == "offline":
    rows = run_offline(cases, models=models, repetitions=args.repetitions)
  else:
    rows = _run_live(cases, models, args.repetitions)
  out = write_artifacts(rows)
  print(f"wrote {len(rows)} rows to {out}")


if __name__ == "__main__":
  main()
