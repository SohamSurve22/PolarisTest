---
name: Engine metrics without Jev
overview: The metrics strip stays empty because analysis refuses to run without a Jev API key. Score the policy with the existing engine and return those statuses so the strip can load.
todos:
  - id: drop-jev-gate
    content: Remove the OPENAI_API_KEY 503 gate and stop labeling engine failures as a missing Jev key.
    status: completed
  - id: engine-status
    content: Score applicable duties with gather_evidence and classify_duty, skip Jev, and restore equivalent-duty reconcile.
    status: completed
  - id: jev-tests
    content: Update Jev tests so engine status is asserted and Jev is not required.
    status: completed
isProject: false
---

# Engine metrics without Jev

The strip in the screenshot is the error from `POST /analyze`, not a layout bug. [policy_compare/src/policy_compare/api.py](policy_compare/src/policy_compare/api.py) returns 503 before any score exists:

```python
if not os.environ.get("OPENAI_API_KEY"):
    raise HTTPException(
        status_code=503,
        detail="Analysis classifier unavailable (OPENAI_API_KEY is required for Jev).",
    )
```

[compliance/src/compliance/service.py](compliance/src/compliance/service.py) then uses Jev’s answer as `ObligationFinding.status` and turns a Jev failure into `AnalyzeError`, which the API reports as “OpenAI Jev is required.” [web/src/CoverageStrip.jsx](web/src/CoverageStrip.jsx) only draws the cards when `analysis` is set, so the page stays on “Version: engine pending.”

## What will change

- Remove that API-key check. A missing Jev key must not block validation.
- In `analyze_document`, set each applicable duty with the engine that is already in the repo: `collect_credits`, `gather_evidence`, and `classify_duty` from [compliance/src/compliance/classify.py](compliance/src/compliance/classify.py). Restore `_reconcile_equivalent_duties` from the pre-Jev service so equivalent duties still share one status.
- Do not call Jev. Leave `jev_status` and the other Jev fields empty. Qwen stays the existing no-op unless `POLARIS_QWEN_MODEL` is set, and it does not set the score.
- Change the `AnalyzeError` response so a search failure is not described as a missing Jev key.
- Update the two Jev tests that expect a sidecar call so they expect the engine status and an empty Jev field.

After the code change, rebuild the API container (`docker compose up -d --build api`) and run validation again. The strip should show the engine counts, and the header should say `Version: engine`.