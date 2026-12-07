---
name: Finish Jev benchmark
overview: The matcher row is already scored. The remaining benchmark work is one free Gemini 4 Hydrogen run, then an update of the comparison canvas. The paper stays untouched.
todos:
  - id: gemini-client
    content: Point the Jev sidecar at Gemini's OpenAI-compatible endpoint and gemini-4-hydrogen, reading a Google AI Studio key. Keep the status, clause ids, reason, and confidence schema.
    status: pending
  - id: rerun-jev
    content: After the free Gemini key is in place, start Qdrant and Ollama, then rerun compare_jev.py so it retries empty jev rows with product retrieval and records gemini-4-hydrogen. Resume on later days if the free daily cap stops the run. If Hydrogen is refused on the free tier, rerun the whole column on gemini-3.5-flash-lite instead of mixing models.
    status: pending
  - id: refresh-canvas
    content: "Update the Jev versus matcher canvas with both rows: accuracy, per-status precision/recall/F1, macro-F1, polarity inversion, the disagreement count, and the model name. Do not edit the paper or paper_table.tex."
    status: pending
  - id: show-jev-reason
    content: When the graph is in Jev mode, show jev_reason on the node so the sentence matches the Jev status. Leave the PDF on the matcher reason.
    status: pending
isProject: false
---

# Finish the Jev benchmark

The dual-classifier work is in place. The matcher numbers are already on the canvas. Jev has no scores yet: every OpenAI call on 20 Nov 2026 returned `429 credit_balance_exhausted`, so `jev_status` is empty. This plan is that missing run and the canvas update. It does not edit the paper, `paper_table.tex`, or `README1.md`.

The comparison can use any model that returns one status and a short reason. Luna was only the cheapest paid model. The scorer is now Gemini 4 Hydrogen on the free tier.

## Scorer

Use `gemini-4-hydrogen`. On [Google's pricing page](https://ai.google.dev/gemini-api/docs/pricing) its free tier charges nothing for input or output. Gemini 4 Carbon, Argon, and Neon, and Gemini 3.1 Pro, are paid only. Paid Gemini Flash rates are higher per token than Luna (`gpt-6-luna` is $0.10 / $0.50 per million), so a paid Gemini key does not beat the $5 OpenAI purchase. The free tier is the cheaper path.

`gemini-3.5-flash-lite` is also free and is the model whose reported cap, about 500 requests a day, fits all 90 calls in one sitting. It is the smaller model. Use it only if Hydrogen is refused on the free tier, and then use it for every row so the column is one model.

Google does not publish Hydrogen's daily request cap. Reports for the free Flash models are about 20 requests a day. [compare_jev.py](research/polarislex_eval/compare_jev.py) already retries rows whose `jev_status` is empty, so a cap of 20 means the same script is run again on later days until the column is full. One model name is stored for the whole column.

Create the key in [Google AI Studio](https://aistudio.google.com/apikey) without linking a billing account. Put it in a gitignored file. Do not paste it into chat. Free-tier prompts may be used to improve Google's products, so this run sends the benchmark texts only.

## Already scored

[jev-vs-matcher.canvas.tsx](/Users/rushiltalakokula/.cursor/projects/Users-rushiltalakokula-Documents-Polarislex-Final-PolarisTest/canvases/jev-vs-matcher.canvas.tsx) and [jev_vs_matcher.json](research/polarislex_eval/outputs/jev_vs_matcher.json) hold the matcher side:

- Paper testbeds, 85 cases: accuracy 36.5% (31/85), macro-F1 25.1%, polarity inversion 46.7% (14 of 30 tier-1 traps).
- Frozen gold duties: 17 of 17 single-label duties match. Blending them with the testbeds is 47.1% (48/102). The testbed figure is the one that lines up with the saved PolarisLex accuracy of 0.365.
- Retrieval for that run was empty search, because Qdrant and Ollama were not both ready. Jev was sent 90 duties. Fourteen not-applicable duties were not sent.

## The run

[jev.py](compliance/src/compliance/jev.py) currently posts to `https://api.openai.com/v1/chat/completions`. Point that client at Gemini's OpenAI-compatible endpoint and `gemini-4-hydrogen`, and keep the same JSON schema: `status`, `clause_ids`, `reason`, `confidence`. The reason stays, because the Jev graph needs a sentence.

Start Qdrant and Ollama before the script, so this run uses product retrieval (`kg_obligation`). Rerun [compare_jev.py](research/polarislex_eval/compare_jev.py). It skips a row that has a Jev status and retries a row whose `jev_status` is empty. Not-applicable rows that were correctly left unsent stay as they are. The script records the model that actually answers.

```mermaid
flowchart LR
  key[Free Gemini key]
  client[jev.py calls gemini-4-hydrogen]
  services[Qdrant and Ollama up]
  script[compare_jev.py retries empty jev rows]
  json[jev_vs_matcher.json]
  canvas[Comparison canvas]
  key --> client
  client --> script
  services --> script
  script --> json
  json --> canvas
```

## Canvas

Update the same canvas after the run. Embed the new numbers. Show one row for the matcher and one row for Jev: accuracy, per-status precision/recall/F1, macro-F1, and polarity inversion on the tier-1 traps. Add the count of duties where the two statuses differ, and the model name `gemini-4-hydrogen` or `gemini-3.5-flash-lite` if that fallback was used. Keep the frozen gold duties in their own section so they stay separate from the 85 testbeds.

Leave [paper_table.tex](research/polarislex_eval/outputs/paper_table.tex) and [benchmark_summary.json](research/polarislex_eval/outputs/benchmark_summary.json) as they are. Those files are the earlier Qwen run. You copy the Jev numbers into the paper later.

## Node explanation

The Jev graph in [App.jsx](web/src/App.jsx) colors nodes from `jev_status`. The sentence in [NodeDetailPanel.jsx](web/src/NodeDetailPanel.jsx) and [Findings.jsx](web/src/Findings.jsx) is still `obligation.reason` from the matcher. On that Jev graph, show `jev_reason` so the user reads why that status was chosen. The PDF in [pdf.py](compliance/src/compliance/pdf.py) keeps the matcher sentence.

## Not a task

Fine-tuning Qwen 2.5 3B stays optional and last, only if you still want a third column after this canvas has both rows.

The saved Qwen table still comes from the run whose prompt included the gold duty id. A clean rerun of that table is separate from this plan. Do it only if you ask for it. Do not start it as part of the Jev retry.

Do not buy the $5 OpenAI credit for this run. Do not call TypeSafe Jev. Do not switch the PDF reason.
