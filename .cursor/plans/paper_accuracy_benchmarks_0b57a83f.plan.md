---
name: Paper accuracy benchmarks
overview: Build the PolarisLex paper harness from README1.md and measure citation hallucination, phantom evidence, and polarity inversion for zero-shot Qwen, vanilla dense RAG, and the PolarisLex engine. GPT-4o runs only when an API key is present. The old 378-label and Recall@5 plans are out of this run. The name FaithfulLex is not used.
todos:
  - id: schema-metrics
    content: Add research/polarislex_eval schema, verifier, and CHR/PER/PIR/F1 metrics, proven by an offline stub run
    status: completed
  - id: tier1-traps
    content: Write 30 adversarial polarity-trap cases from the existing fail and contradiction clauses
    status: completed
  - id: tier2-policies
    content: Label 40 real policies from test_policy and the local Fortune scrape, only the duties named on each case
    status: completed
  - id: tier3-jurisdiction
    content: Write 15 not-applicable and repealed-statute trap cases
    status: completed
  - id: runner
    content: Run zero-shot Qwen, vanilla top-5 RAG, and PolarisLex; add GPT-4o only if OPENAI_API_KEY is set
    status: completed
  - id: paper-artifacts
    content: Write benchmark_results.csv, benchmark_summary.json, and paper_table.tex, then pytest the harness
    status: completed
isProject: false
---

# PolarisLex paper benchmark

Execute [README1.md](README1.md) under the name PolarisLex. Do not use the name FaithfulLex in the paper, the code, or the output tables. The directory is `research/polarislex_eval/`. The claim is that the PolarisLex checker hallucinates citations and flips negative clauses less often than an unconstrained model. The hypotheses in that file stay hypotheses until the table is produced.

## Decision log

- The earlier plan (378 human labels, keyword baseline, Recall@5, MRR, BM25, four ablations) is not this run. README1.md replaces it.
- Decision (1 Nov 2026): the project and the paper are PolarisLex. FaithfulLex is only a name in README1.md and is ignored.
- `research/polarislex_eval/` does not exist. This plan builds it.
- One test case has one ground-truth status, a closed list of valid obligation ids, and the clause text a quote must match. It is not a full labeling of all 63 duties. Tier 2 is 40 policies, and only the duties named on each case are scored. Unlabeled duties are ignored.
- The valid citation set is the obligation ids already in [duty_rules.json](compliance/src/compliance/data/duty_rules.json). A citation counts as a hallucination when it is outside that closed set, including a real section this catalog does not contain. The paper says that. There are no `dpdp_graph.json` files.
- PolarisLex is `analyze_document`. It is deterministic, so it runs once. LLM rows run 3 times. Do not change `duty_rules.json` while scoring.
- Local chat model is the installed `qwen2.5:7b-instruct-q4_K_M`. Do not pull Llama-3-70B. Claude runs only if `ANTHROPIC_API_KEY` is set. GPT-4o runs only if `OPENAI_API_KEY` is set. Offline mode uses a stub and does not call a model.
- `kg_export/` is a short curated slice. The paper calls the corpus that, not the full IT Act.
- Commands use this repo's `.venv` on macOS. The PowerShell block and `d:\Soham\...` path in README1.md are not this machine.
- H3 (`CHR` and `PER` under 2%) is not a result to aim the code at. If PolarisLex misses it, the table shows the miss.

## What gets compared

Same cases for every system. Each system returns a status, cited obligation ids, and quoted policy clauses.

- **Zero-shot Qwen.** Policy text only. No retrieval and no polarity rules.
- **Vanilla dense RAG.** Top-5 Qdrant hits from `kg_obligation`, then the same Qwen prompt. No element ratio and no denial check. This is the unconstrained RAG row.
- **PolarisLex.** Existing `analyze_document` (applicability, element ratio 0.60, denial polarity, contradiction cues). Status and cited clause ids come from that result. The engine can only emit catalog ids, so a CHR of zero is expected and is not the headline win. The headline comparison is PIR and status macro-F1. The verifier still records CHR.
- **GPT-4o zero-shot.** Same prompt as Qwen, only when the key is set. It is not required to finish the local table.

## Metrics

Implement the three formulas in README1.md.

- **CHR.** Cited ids that are not in the 63-id catalog, divided by the number of cited ids. Empty citations are CHR 0, not a free pass on accuracy.
- **PER.** Quoted clauses whose token-edit similarity to every real clause in that policy is below 0.75, divided by the number of quotes.
- **PIR.** Among tier-1 negative cases, the fraction predicted `covered` or `partial`.
- **Macro-F1 and accuracy.** Predicted status versus the case's one ground-truth status.

## Testbeds

- **Tier 1, 30 cases.** Built from the fail clauses already in [benchmark_cases.py](compliance/src/compliance/benchmark_cases.py) and `Fail_Policy.pdf`. Gold status is `violation` or `conflict`. `polarity_negative` is true.
- **Tier 2, 40 cases.** Source policies from [test_policy/](test_policy/) (7 files) and [data/fortune500_policies/pdfs/](data/fortune500_policies/pdfs/) (176 PDFs on disk). A person labels the duties that case asks about before any model runs. Do not auto-label with PolarisLex.
- **Tier 3, 15 cases.** CA / e-sign duties and superseded SPDI duties whose gold status is `not_applicable`, plus a few clauses that cite a non-Indian law as if it were DPDP.

`schema.json` validates every case. `verifier.py --validate-testbeds` fails the run if a case lacks a status or a gold id.

## Run order

1. Offline stub (`--mode offline --repetitions 1`) writes a CSV and a tex table from fake outputs. Unit tests lock CHR, PER, and PIR on known inputs.
2. Validate the three testbed files.
3. Live run: `--models qwen2.5:7b-instruct-q4_K_M,polarislex --repetitions 3`. Add `gpt-4o` only when the key is present.
4. Artifacts land in `research/polarislex_eval/outputs/`: `traces/`, `benchmark_results.csv`, `benchmark_summary.json`, `paper_table.tex`.
5. `pytest -q research/polarislex_eval/tests`.

## Fit for the paper

The metric set is the right one for this paper. Two limits have to be written in the paper, not fixed by more code.

- Citation hallucination is an unfair headline. Qwen can invent a section id. PolarisLex can only return ids from the catalog, so its CHR is near zero by construction. Publish CHR for the model rows. Publish PIR and macro-F1 as the comparison that includes PolarisLex.
- The gold labels are written by the authors, and the statute text is the short `kg_export/` slice. Say both. Do not call this a full-statute or independently double-labeled study.

## What stays out

- Recall@5, MRR, BM25, and the 12-question statute quiz.
- Cohen's kappa on six fully labeled policies.
- Turning rules off one at a time.
- Treating coverage percent as accuracy.
- Printing the poster 24/24 result, or claiming the graph retrieves better.
