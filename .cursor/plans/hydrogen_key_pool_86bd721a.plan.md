---
name: Hydrogen key pool
overview: Finish the Jev benchmark on Gemini 4 Hydrogen with five parallel workers, one free key each, then update the comparison canvas. The paper stays untouched.
todos:
  - id: gemini-pool
    content: Load the five Gemini keys from OPENAI_key.txt, skip the sk- line, and run five workers at once against gemini-4-hydrogen. Each worker owns one key and stays near 5 requests a minute. Retire a key only on daily quota. Do not fall back to another model.
    status: completed
  - id: rerun-benchmark
    content: Start Qdrant and Ollama, then rerun compare_jev.py so empty jev rows are retried with product retrieval. Record gemini-4-hydrogen.
    status: completed
  - id: refresh-canvas
    content: Update the comparison canvas with matcher and Hydrogen scores, disagreement count, and the model name. Do not edit the paper or paper_table.tex.
    status: completed
  - id: show-jev-reason
    content: On the Jev graph, show jev_reason on the node. Leave the PDF on the matcher reason.
    status: completed
isProject: false
---

# Hydrogen key pool for the Jev benchmark

The matcher row is already scored. Jev is still empty because the OpenAI calls on 20 Nov 2026 returned `429 credit_balance_exhausted`. The comparison now uses Gemini 4 Hydrogen only. Five free keys from five accounts are already in [OPENAI_key.txt](OPENAI_key.txt): one labeled OpenAI line, then five Gemini lines. Each Gemini token is 53 characters and does not start with `sk-`. The file stays gitignored. The plan never prints a key.

This replaces the single-key scorer in [finish_jev_benchmark_e530783c.plan.md](.cursor/plans/finish_jev_benchmark_e530783c.plan.md). It still does not edit the paper, [paper_table.tex](research/polarislex_eval/outputs/paper_table.tex), or [benchmark_summary.json](research/polarislex_eval/outputs/benchmark_summary.json).

## Five workers

Each free Hydrogen project is about 5 requests a minute and 20 requests a day. Five projects are about 100 calls a day. The benchmark sends about 90, so each worker takes about 18 duties and keeps two calls spare for a retry.

[compare_jev.py](research/polarislex_eval/compare_jev.py) runs five threads. Each thread owns one key and pulls duties from a shared queue. A thread waits out a per-minute 429 and retries the same duty on the same key. A daily-quota 429 retires that key and puts the duty back on the queue for a worker that still has quota. If every key is retired, the remaining rows stay empty and the same command resumes them after midnight Pacific time.

The per-minute cap is the speed limit. Five workers top out near 25 calls a minute, so a fast reply still takes about 4 minutes for 90 calls. The gain shows up when Hydrogen takes 15–30 seconds: one key would take 25–45 minutes, and five workers bring that down to about 5–9 minutes. Bursting past 5 calls a minute on one key only produces 429s.

A second key in the same project would not add quota. These five are separate accounts. Nothing in this run creates a new key or opens billing.

## Client

[jev.py](compliance/src/compliance/jev.py) currently reads the whole file through `_credential()`, keeps only the last token, and posts to `https://api.openai.com/v1/chat/completions` with `_PREFERRED_MODEL` of `gpt-6-luna`. On a model rejection it can fall back to `gpt-4o`. That path must not run for this benchmark.

- Read [OPENAI_key.txt](OPENAI_key.txt) line by line. The last token of each non-empty line is a key. Skip any token that starts with `sk-`. The remaining five are the pool.
- Each worker posts with its own key to `https://generativelanguage.googleapis.com/v1beta/openai/chat/completions`, `Authorization: Bearer`, and `"model": "gemini-4-hydrogen"`.
- Keep the existing JSON schema: `status`, `clause_ids`, `reason`, `confidence`. A 400 that mentions `response_format` still retries once with `json_object`.
- Do not call `_fallback_model`. A Hydrogen rejection is a failure, not a switch to Flash or Luna.
- Writes to the output JSON take a lock. Logs may print the slot, `1` through `5`, and the model name. They must not print the key, the Authorization header, or a token from the file.
- Pytest still must not read the file. A unit test can pass a fake pool and show that a retired key returns its duty to the queue while the model stays `gemini-4-hydrogen`.

`main()` currently stops when `load_openai_api_key()` is empty. Gate it on the Gemini pool instead. The labeled-duty wrapper stays, so only the scored duty is sent. Not-applicable duties stay unsent. Rows with an empty `jev_status` are retried. Rows that already have a status are kept.

## The run

Start Qdrant and Ollama first so this pass uses product retrieval (`kg_obligation`). Then run `.venv/bin/python research/polarislex_eval/compare_jev.py`. Five searches may be in flight together. If Qdrant or Ollama fails under that load, that worker retries the search once and then scores that duty with empty search, leaving the other workers on product retrieval. Progress prints `gemini-4-hydrogen` and the key slot. The JSON records that model name.

```mermaid
flowchart LR
  file[OPENAI_key.txt five Gemini keys]
  workers[Five workers one key each]
  hydrogen[gemini-4-hydrogen]
  script[compare_jev.py]
  json[jev_vs_matcher.json]
  canvas[Comparison canvas]
  file --> workers
  workers --> hydrogen
  hydrogen --> script
  script --> json
  json --> canvas
```

## After the scores

Update [jev-vs-matcher.canvas.tsx](/Users/rushiltalakokula/.cursor/projects/Users-rushiltalakokula-Documents-Polarislex-Final-PolarisTest/canvases/jev-vs-matcher.canvas.tsx) with matcher and Hydrogen: accuracy, per-status precision, recall, and F1, macro-F1, polarity inversion, the disagreement count, and the model name. Leave a zero Hydrogen score off the chart. Keep the frozen gold duties in their own section.

When the graph is in Jev mode, [NodeDetailPanel.jsx](web/src/NodeDetailPanel.jsx) and [Findings.jsx](web/src/Findings.jsx) show `jev_reason` so the sentence matches `jev_status`. [pdf.py](compliance/src/compliance/pdf.py) keeps the matcher sentence.

## Not a task

Do not buy OpenAI credits. Do not call Flash, Flash-Lite, or Luna for this column. Do not fine-tune Qwen. Do not rerun the leaked-id Qwen table. Do not commit [OPENAI_key.txt](OPENAI_key.txt).
