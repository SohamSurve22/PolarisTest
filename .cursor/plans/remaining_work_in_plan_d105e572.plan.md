---
name: Remaining work in plan
overview: Update root plan.md so the remaining work matches the code. Jev is still a noop sidecar. The rules engine, overlay UI, reports, and Q&A RAG are already built.
todos:
  - id: update-plan-md
    content: Rewrite plan.md Next/Not-built and add a Remaining section for Jev/OpenAI, Fail_Policy cues, Spec 4, cloud chat, and the existing later items
    status: completed
isProject: false
---

# Remaining work in plan.md

Edit [plan.md](plan.md) only. Do not retick historical files under [.cursor/plans/](.cursor/plans/). Several of those still say `pending` even though the code landed (Phase 4 analyze, policy-graph UI, Phase 6 RAG, report PDF, compliance-reasoning tasks).

## Fix a stale line

The "Not built" row still lists `applies_if` / `NOT_APPLICABLE`. That is done: [duty_rules.py](compliance/src/compliance/duty_rules.py) and [classify.py](compliance/src/compliance/classify.py) mark duties `not_applicable`, and N/A is excluded from the score. Remove it from "Not built". Later A already says this.

## Add a Remaining section

Unchecked items, in this order:

- **Jev on OpenAI, then a Qwen comparison column.** [jev.py](compliance/src/compliance/jev.py) never calls a model. `analyze_document` still sets `.status` with `collect_credits` and `classify_duty`. `jev_status` is only a sidecar and stays empty. The spec is [.cursor/plans/dual_classifier_comparison_56747b22.plan.md](.cursor/plans/dual_classifier_comparison_56747b22.plan.md), all six todos pending: `gpt-6-luna` via `OPENAI_API_KEY` becomes the strip; a fine-tuned Qwen 2.5 3B is the second column and does not move the strip; `/analyze` returns 503 if the key or Luna call fails. Queries keep Qdrant. Do not invent a Decisions API body; the plan already says to fall back to strict JSON chat if the preview is closed.
- **Fail_Policy contradiction cues.** Denial polarity and conflict vs violation already exist in `classify_duty`. Cue lists do not: 19 of 63 duties in [duty_rules.json](compliance/src/compliance/data/duty_rules.json) have cues, 44 are empty. Finish [.cursor/plans/fail_policy_evidence_grounding.plan.md](.cursor/plans/fail_policy_evidence_grounding.plan.md) (cues, gold, scoreboard). This stays on the rules engine until Jev replaces it.
- **Spec 4, parked.** Optional LLM `retrieval_text` rewrite. Already an open checkbox in Phase 2. Source: [.cursor/plans/vector_retrieval_text.plan.md](.cursor/plans/vector_retrieval_text.plan.md).
- **Cloud chat, optional and off.** Already the only open Later B checkbox. Local Qwen stays the default.
- **Still later, unchanged.** Neo4j Cypher at `/analyze`, ingest-on-analyze, pluggable jurisdictions, chat-with-PDF, lookup of a stored `DOC_*.json` by id. Login stays a 503 stub in [auth.py](policy_compare/src/policy_compare/auth.py) until a database is chosen. Do not add SQLite.

## Leave marked done

Phases 1–6, Later A matching, and Later B memo polish stay `[x]`. The product-gap checklist and the reasoning-engine body checkboxes are older than the code; do not copy them back in as open work.
