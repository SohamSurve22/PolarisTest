---
name: Interview prep PDF
overview: "Write a multi-page interview PDF from the real PolarisLex architecture: stack, every parse stage, matching and statuses, and deep Q&A including DevOps and scaling. Numbers and “not built” claims stay limited to what the repo actually does."
todos:
  - id: write-interview-pdf
    content: Generate PolarisLex_Interview_Guide.pdf from ARCHITECTURE.md and the real pipeline, with deep project and DevOps Q&A
    status: completed
isProject: false
---

# PolarisLex interview PDF

Write [PolarisLex_Interview_Guide.pdf](PolarisLex_Interview_Guide.pdf) at the repo root with ReportLab (already used by the memo PDF). Source of truth is [ARCHITECTURE.md](ARCHITECTURE.md), [document_pipeline/src/document_pipeline/pipeline/orchestrator.py](document_pipeline/src/document_pipeline/pipeline/orchestrator.py), [compliance/src/compliance/classify.py](compliance/src/compliance/classify.py), and [docker-compose.yml](docker-compose.yml). Do not invent metrics, a second database, or a live OpenAI classifier.

## What the PDF covers

- **What it is.** Upload a privacy policy (PDF, DOCX, HTML, text). Parse it into clauses. Score it against 63 duties from the DPDP Act, IT Act, SPDI Rules, and CERT-In directions. Statuses are rules, not the chat model. A memo PDF is separate from statute Q&A.
- **Stack.** Python packages (`document_pipeline`, `vectorization`, `graph_builder`, `semantic_graph`, `compliance`, `policy_compare`, `rag`), FastAPI, React/Vite behind nginx, Qdrant, optional Neo4j 5, host Ollama (`nomic-embed-text`, `qwen2.5:7b-instruct-q4_K_M`). No app database. Login is a 503 stub.
- **Parse, in order.** Loader, cleaner, section extractor, block extractor, clause builder, clause extractor, document understanding, context builder, entity extractor (dictionary/regex), `DefaultLLMPreparer` (builds semantic input, does not call a model). Output is `DOC_*.json`.
- **Vectors.** Same Qdrant collection, four `source_type`s: `document_clause`, `kg_obligation`, `kg_section`, `rag_section`. Skip under 5 tokens, split over 512 with 50-token overlap. Analyze searches `kg_obligation` at 0.30. CLI search drops below 0.55.
- **Analyze.** Applicability first (roles, document type, law version; CA duties are N/A and skip search). Multi-credit match, element keywords only on credited clauses, denial polarity, contradiction cues. Then `classify_duty`: covered needs 60% elements and HIGH evidence; contradiction is violation, or conflict if a supportive clause also exists; missing is not a violation. Penalties walk `PENALIZES` after status and never attach to covered or N/A. Neo4j is not queried.
- **Report vs RAG.** `/report` and `/report.pdf` consume `AnalysisResult`. Local Qwen may add sentences; it does not set status. `/rag` is statute Q&A only (dense vs GraphRAG). Benchmark you can defend: dense hit 24/24, gold labels 26/26, median 13.2 ms; GraphRAG 17/24, 19/26, 3.9 ms. Those times are warm in-memory retrieval, not live API latency. Graph expansion recovered none of the misses.
- **Honest gaps.** Jev is a noop sidecar. Cloud chat is not in the plan. 44 of 63 duties still have empty contradiction cues.

## Interview sections

Each question gets a short answer, then the mechanism, then what you would say if pushed.

- Project: why rules and retrieval are separate; coverage vs weighted; violation vs conflict vs missing; why N/A is out of the denominator; why `/analyze` is not RAG; what the ideal graph is versus the scoreboard.
- Parsing: what each of the ten stages emits; why entities are not an LLM; what breaks on a bad PDF heading.
- Matching: why top-1 was dropped; what 0.30 vs 0.55 means; how a denial sentence can contain the keyword and still not count as covered.
- DevOps and scaling: Compose layout (Qdrant, API on 8000, web on 8080, Ollama on the host at 11434, Neo4j unused by analyze); why the GPU model is the bottleneck; stateless API replicas; Qdrant as the shared index; what you would add (healthchecks, a real secret, queue embeddings, shard or replicate Qdrant, keep Neo4j off the request path); cold start vs `keep_alive`; what you would not do (put Ollama inside every API replica).

## Layout

Title page, then numbered sections, then a one-page “say this in 60 seconds” close. Body text only, no poster artwork. Save the PDF only; do not change application code.