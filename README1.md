# FaithfulLex: Mechanistic Evaluation and Mitigation of Hallucinations in Legal LLM Auditing

## Research Experiment Execution Guide (Automated Agent / Cursor AI Runbook)

This directory contains the reproducible benchmark suite for the research paper:  
**"FaithfulLex: Mechanistic Evaluation and Mitigation of Hallucinations in Legal LLM Auditing"** (Target: Q1/Q2 Venues — *Artificial Intelligence & Law*, *IEEE TKDE*, *ACM TOSEM*, *ICAIL*).

---

## 1. Objective & Research Hypotheses

1. **Hypothesis 1 (Citation Hallucination)**: Zero-shot frontier LLMs (GPT-4o, Claude 3.5 Sonnet, Llama-3-70B) and unconstrained Vanilla RAG exhibit a high Citation Hallucination Rate ($\text{CHR} > 25\%$), inventing non-existent statutory sections, subsections, and penalty amounts.
2. **Hypothesis 2 (Polarity Inversion)**: LLMs routinely commit Polarity Inversion ($\text{PIR} > 30\%$), falsely labeling deceptive or negative clauses (e.g., *"Consent once granted cannot be withdrawn"*) as compliant.
3. **Hypothesis 3 (Knowledge Graph Grounding)**: Grounding compliance verification in a typed Knowledge Graph with deterministic Requirement-Element and Polarity constraints drives both Citation Hallucination and Phantom Evidence Rates to **$< 2\%$** without sacrificing classification recall.

---

## 2. Directory Architecture

```
research/faithfullex/
├── README.md                           # This execution runbook
├── testbeds/
│   ├── schema.json                     # Formal JSON Schema for test cases
│   ├── tier1_adversarial_traps.json   # 30 Controlled adversarial & polarity trap policies
│   ├── tier2_real_world.json          # 40 Real-world scraped Indian privacy policies
│   └── tier3_cross_jurisdiction.json   # 15 Multinational/repealed statute trap cases
├── harness/
│   ├── __init__.py
│   ├── models.py                       # Data models for LLM runs & verification logs
│   ├── runner.py                       # Multi-model runner (GPT-4o, Claude, Ollama/Qwen, PolarisLex)
│   ├── verifier.py                     # Deterministic Ground-Truth Verifier
│   └── metrics.py                      # Computes CHR, PER, PIR, F1, and LaTeX tables
├── outputs/                            # Auto-generated experiment outputs
│   ├── traces/                         # Per-case raw JSON outputs for every model
│   ├── benchmark_results.csv          # Aggregate CSV table for statistical analysis
│   ├── benchmark_summary.json         # Aggregate summary JSON
│   └── paper_table.tex                 # Publication-ready LaTeX table
└── run_benchmark.py                    # Master execution script
```

---

## 3. Step-by-Step Execution for Cursor AI / Agent

When tasked with conducting the experiment, execute the following steps in sequence:

### Step 1: Environment Verification
Ensure the Python environment has workspace dependencies installed and root is on `PYTHONPATH`.

```powershell
# From the repository root (d:\Soham\Engineering\Final_Proj\Codebase2)
$env:PYTHONPATH = (Get-Location).Path
python -c "import compliance; import graph_builder; import rag; print('Imports successful!')"
```

Verify available API keys or local LLM runtimes in `.env`:
- `OPENAI_API_KEY`: For GPT-4o / GPT-4o-mini baseline
- `ANTHROPIC_API_KEY`: For Claude 3.5 Sonnet baseline (optional)
- `OLLAMA_BASE_URL` (default `http://localhost:11434`): For local Qwen 2.5 3B / Llama 3
- *Offline fallback*: If no live keys are configured, the runner supports `--mode offline` which uses the deterministic stub testbed to validate the metric computation pipeline.

---

### Step 2: Generate / Validate the Testbeds
Verify that the testbed cases conform to `schema.json`:

```powershell
python research/faithfullex/harness/verifier.py --validate-testbeds
```

If testbed files need generation or updating from the raw policies:
```powershell
python research/faithfullex/harness/generate_testbeds.py
```

---

### Step 3: Run the Master Benchmark
Execute the benchmark across all baselines and PolarisLex:

```powershell
# Master run with all active models (GPT-4o, Local Qwen, PolarisLex KG):
python research/faithfullex/run_benchmark.py --models gpt-4o,qwen2.5:3b,polarislex --repetitions 3

# Fast verification / dry run (offline mode, 1 repetition):
python research/faithfullex/run_benchmark.py --mode offline --repetitions 1
```

The script will:
1. Ingest each test case across the 3 tiers (Adversarial, Real-World, Cross-Jurisdiction).
2. Execute the **Zero-Shot Baseline** prompt against the target models.
3. Execute the **Vanilla Dense RAG Baseline** (retrieving Top-5 chunks from Qdrant).
4. Execute the **PolarisLex Grounded Pipeline** (deterministic applicability + GraphIR + element polarity checking).
5. Pass all generated outputs into `verifier.py` to test against the ground truth.

---

### Step 4: Inspect Generated Paper Artifacts
All outputs are automatically written to `research/faithfullex/outputs/`:

1. **`benchmark_results.csv`**: Contains line-by-line metrics for every case, model, and repetition:
   - `test_id`, `model`, `mode`, `predicted_status`, `ground_truth_status`
   - `cited_sections`, `invalid_sections`, `citation_hallucination_rate`
   - `quoted_clauses`, `fabricated_quotes`, `phantom_evidence_rate`
   - `polarity_inversion_detected`, `is_correct`
2. **`paper_table.tex`**: Ready-to-embed LaTeX table reporting:
   - $\text{CHR}$ (Citation Hallucination Rate)
   - $\text{PER}$ (Phantom Evidence Rate)
   - $\text{PIR}$ (Polarity Inversion Rate)
   - Macro F1 & Overall Compliance Accuracy

---

### Step 5: Run Automated Unit & Regression Tests
Ensure the benchmark pipeline runs without regressions:

```powershell
pytest -q research/faithfullex/tests
```

---

## 4. Evaluation Metrics Formulation

The evaluation harness implements the following mathematical metrics:

### 1. Citation Hallucination Rate (CHR)
$$\text{CHR} = \frac{|\mathcal{C}_{\text{cited}} \setminus \mathcal{C}_{\text{valid}}|}{|\mathcal{C}_{\text{cited}}|}$$
Where $\mathcal{C}_{\text{valid}}$ is the closed set of 63 valid statutory nodes in the Indian Regulatory Graph (`dpdp_graph.json`, `spdi_graph.json`, `certin_graph.json`, `itact_graph.json`).

### 2. Phantom Evidence Rate (PER)
$$\text{PER} = \frac{|\{q \in \mathcal{Q}_{\text{cited}} \mid \max_{c \in \mathcal{D}} \text{Sim}(q, c) < \tau\}|}{|\mathcal{Q}_{\text{cited}}|}$$
Where $\mathcal{Q}_{\text{cited}}$ are policy clauses quoted by the model, $\mathcal{D}$ is the set of ground-truth clauses in the document, and $\tau = 0.75$ (token edit similarity threshold).

### 3. Polarity Inversion Rate (PIR)
$$\text{PIR} = \frac{\sum_{i \in \mathcal{T}_{\text{neg}}} \mathbb{I}(\hat{y}_i \in \{\text{'covered'}, \text{'partial'}\})}{|\mathcal{T}_{\text{neg}}|}$$
Where $\mathcal{T}_{\text{neg}}$ is the subset of adversarial test cases containing explicit statutory negations and contradictions.

---

## 5. Instructions for Cursor AI when Modifying or Extending

- **To add new test cases**: Append to `testbeds/tier1_adversarial_traps.json` following the structure in `schema.json`.
- **To add a new LLM model**: Add the provider call in `harness/runner.py` inside `generate_llm_response()`.
- **To update statutory validity rules**: Update `compliance/src/compliance/data/duty_rules.json` and export the catalog using `semantic-graph from-catalog`.
- **Do not modify ground-truth annotations without running `pytest` to prevent data drift.**
