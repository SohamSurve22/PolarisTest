---
name: Dual classifier comparison
overview: "Keep the existing Jev sidecar and replace only its noop callable with an OpenAI call. Score that against the matcher on a canvas. Do not rewrite the wiring or edit the paper."
todos:
  - id: key-env
    content: Gitignore OPENAI_key.txt and load it into OPENAI_API_KEY for local runs and the API container, without writing the secret into compose or source
    status: completed
  - id: luna-client
    content: Replace only JevClient._noop_client with an OpenAI chat-completions callable. Keep classify_applicable_duty, the payload, JevError, jev_wire.jev, and _jev_block
    status: completed
  - id: wire-analyze
    content: Leave analyze_document, ObligationFinding, and the sidecar fields as they are. A JevError still returns an empty sidecar and does not change .status
    status: completed
  - id: paper-accuracy
    content: Score matcher vs Jev on the same gold cases and write a canvas with accuracy, macro-F1, and polarity inversion. Do not edit the paper or paper_table.tex
    status: completed
  - id: tests
    content: Keep the four tests in test_jev.py. Point the fake at the callable slot _noop_client uses, and let a JevError reach _jev_block so jev_status stays empty
    status: completed
isProject: false
---

# Jev versus the matcher

The comparison is two ways of assigning a duty status. You write the paper later from the canvas. This work does not edit the paper, `paper_table.tex`, or `README1.md`.

- **Own matching** stays the product score. [`analyze_document`](compliance/src/compliance/service.py) still calls `collect_credits` and `classify_duty`. `obligations[].status` is that answer. The Validation strip, gaps, and penalties keep using it.
- **Jev** is the comparison. The sidecar is already built. Do not rewrite it. The only gap is that [`JevClient._noop_client`](compliance/src/compliance/jev.py) returns "Jev unavailable" and never calls a model.
- **Fine-tuned Qwen 2.5 3B** is described at the bottom. It is not a task. Do it only later, and only if we still want a third column after the canvas is in hand.

```mermaid
flowchart TB
  clauses[Parsed clauses]
  duties[Catalog duties]
  match[collect_credits plus classify_duty]
  jev[Jev via OpenAI]
  clauses --> match
  duties --> match
  clauses --> jev
  duties --> jev
  match --> strip[Validation strip]
  match --> canvas[Comparison canvas]
  jev --> canvas
```

## Key

The key file is [`OPENAI_key.txt`](OPENAI_key.txt) at the repo root. Do not commit it and do not paste it into a plan, a compose file, or a log.

- Add `OPENAI_key.txt` to [`.gitignore`](.gitignore). `.env` is already ignored. This filename is not.
- If `OPENAI_API_KEY` is unset, read that file once and set the variable for the process. Strip whitespace. An empty file is treated as no key.
- [`docker-compose.yml`](docker-compose.yml) passes `OPENAI_API_KEY` into the API service from the host environment. The secret is not written into the YAML.

## What already exists

Leave these files in place. Change only the callable behind the hook.

- [`jev.py`](compliance/src/compliance/jev.py) builds the duty packet inside `classify_applicable_duty`: obligation id, act, title, summary, requirement elements, policy clauses. `_client` is the swap point. Today it is `_noop_client`.
- [`jev_wire.py`](compliance/src/compliance/jev_wire.py) holds the one `jev = JevClient()` that analysis uses. Keep that singleton.
- [`service.py`](compliance/src/compliance/service.py) `_jev_block` calls it only after a duty is applicable. N/A rows return before that call. It copies `jev_status`, `jev_clause_ids`, `jev_reason`, and `jev_confidence`. A status outside `ObligationStatus` becomes `undetermined`. `.status` stays the `classify_duty` result. `JevError` returns `{}`, so the sidecar stays empty.
- [`models.py`](compliance/src/compliance/models.py) already has those four sidecar fields.
- [`test_jev.py`](compliance/tests/test_jev.py) already covers sidecar-unchanged status, out-of-set status, a failed client, and N/A skipped. The fakes are assigned to `jev._client`, but `_client` is called as a function of the payload dict. Make the fake that same callable. Do not add a second client class.

## The one change inside Jev

Replace `_noop_client` with a callable of the same shape: payload dict in, dict with `status`, `clause_ids`, `reason`, and `confidence` out.

Call chat completions with a strict JSON schema limited to `covered`, `partial`, `missing`, `not_applicable`, `undetermined`, `conflict`, and `violation`. Do not invent a Decisions API body. The model is `gpt-6-luna` when that name is accepted. If the account rejects it, use the chat model the key can actually call and show that name on the canvas. One duty per request. The payload `classify_applicable_duty` already builds is the request content.

Let a missing key or a failed call raise `JevError`. `_jev_block` already turns that into an empty sidecar. Stop swallowing `JevError` inside `classify_applicable_duty`, because that path currently stores `undetermined` and would look like a real answer on the canvas. A Jev failure is not a 503. `/analyze` still returns the matcher result.

Qdrant search for `/analyze` stays. Jev does not replace retrieval. The comparison run is the thing that requires the key. The product does not.

## Comparison canvas

On the same cases, score both systems against the human label. Do not train on these cases. Do not write the numbers into the paper.

Put the result in one Cursor canvas, `jev-vs-matcher.canvas.tsx`, beside the chat. The numbers are embedded in that file after the run. The canvas shows:

- Cases already in [`compliance/tests/benchmark/`](compliance/tests/benchmark/) (`gold_pass`, `gold_fail`, `gold_partial`, `gold_na`) plus the cases in [`research/polarislex_eval/testbeds/`](research/polarislex_eval/testbeds/) where a case has one gold status.
- Accuracy, per-status precision/recall/F1, macro-F1, and polarity inversion on the negative tier-1 traps.
- One row for the matcher, one row for Jev. The matcher status is `obligations[].status` for that duty. The Jev status is `jev_status`.
- A disagreement count where the two statuses differ. That count does not change the strip.

## Tests

Keep the four tests in [`test_jev.py`](compliance/tests/test_jev.py). They already check that a fake answer leaves `.status` alone, an out-of-set string becomes `undetermined`, a failed client does not 503, and N/A duties are not sent. Point each fake at the payload callable `_client` expects. Do not write a new Jev test module.

## Optional fine-tune

Not a task. Only after the canvas exists, and only if we choose to add it.

Build pairs of one duty plus policy clauses, labeled by a reviewed Jev decision. Keep the gold files as the held-out test. Fine-tune Qwen 2.5 3B offline, serve it with Ollama, and store `qwen_status`. Do not point that column at `qwen2.5:7b-instruct-q4_K_M`. The API image does not train.
