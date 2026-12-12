# LocalMind — Private, Offline AI Academic Assistant & LLM Benchmarking Platform

> **Project Status:** Phases 1, 2, 3 and 4 Completed
> **Current Stage:** Phase 5 — Local AI Assistant Development (Upcoming)
> **Platform:** Windows · Python · Ollama · Local LLMs
> **Primary Objective:** Build a privacy-focused, fully local AI academic assistant supported by a reproducible multi-model evaluation and benchmarking system.

---

## 1. Project Overview

LocalMind is a locally running AI platform designed to evaluate, compare and eventually deploy local Large Language Models (LLMs) for academic assistance and offline knowledge retrieval.

The project has two major objectives:

1. **Local AI Assistant:** Develop an AI assistant that can answer academic questions, explain concepts, assist with programming and support learning without depending on cloud-based AI APIs.
2. **LLM Benchmarking Platform:** Build a reproducible evaluation system to compare local models based on accuracy, academic understanding, logical reasoning, inference speed, latency, consistency and hardware resource consumption.

The platform prioritizes:

- Privacy and local data processing.
- Offline model inference.
- Reproducible benchmarking.
- Quantitative and qualitative model evaluation.
- Efficient utilization of available hardware.
- Transparent evaluation methodology.

## 2. Project Vision

The final goal is to develop a complete local AI ecosystem where users can:

- Ask academic and technical questions.
- Receive explanations and programming assistance.
- Run local LLMs without cloud API dependencies.
- Compare AI models using standardized benchmarks.
- Understand model accuracy, strengths and limitations.
- Monitor inference performance and hardware utilization.
- Search and retrieve information from local documents.
- Select the most appropriate model for a particular task.

LocalMind aims to combine a practical offline AI assistant with a research-oriented model evaluation framework.

## 3. Hardware and Development Environment

### Development hardware

| Component | Configuration |
|---|---|
| Processor | Intel Core i9-13900HX |
| GPU | NVIDIA RTX 4060 Laptop GPU |
| GPU VRAM | 8 GB |
| System RAM | 32 GB |
| Operating System | Windows |
| Python | 3.11.9 |
| Node.js | v24.19.0 |
| Local model runtime | Ollama |
| GPU monitoring | NVML |

### Primary technologies

| Technology | Purpose |
|---|---|
| Python | Core development and evaluation |
| Ollama | Local LLM inference |
| NumPy / Pandas | Data processing and analysis |
| psutil | Process and system resource monitoring |
| NVML | GPU monitoring |
| JSON / JSONL | Dataset and benchmark storage |
| CSV | Evaluation reports and human-review records |
| Git | Version control |
| PowerShell | Development and automation |

## 4. Local Language Models

Three quantized local models were included in the benchmark.

| Model | Parameters | Quantization | Context |
|---|---:|---|---:|
| Gemma 2 9B | 9.2B | Q4_0 | 8,192 |
| Phi-3 Mini | 3.8B | Q4_0 | 131,072 |
| Mistral 7B | 7.2B | Q4_K_M | 32,768 |

The models were evaluated under comparable generation settings.

Phase 3 hardware measurements used:

```python
temperature = 0.2
num_ctx = 4096
num_predict = 256
```

The same generation prompt and output limit were used across all three models during the hardware experiment.

## 5. Benchmark Methodology

### Dataset and inference experiment

The academic benchmark contains 50 questions across five evaluation categories.

Each model answers all 50 questions three times.

| Metric | Value |
|---|---:|
| Models | 3 |
| Questions | 50 |
| Repetitions per model | 3 |
| Responses per model | 150 |
| Total responses | 450 |
| Failed responses | 0 |

### Evaluation categories

| Category | Responses | Evaluation approach |
|---|---:|---|
| Numeric | 108 | Expected numerical answer |
| Exact | 108 | Exact-answer verification |
| Code output | 90 | Programming output verification |
| Academic rubric | 90 | Criterion-based evaluation |
| Logical reasoning | 54 | Reasoning rubric |
| **Total** | **450** | |

### Evaluation system

LocalMind uses Evaluator V3.1 as its frozen evaluation engine.

It uses:

- Academic benchmark dataset V2.
- Academic rubrics V2.
- Reasoning rubrics V2.
- Answer extraction and verification.
- Numeric and code-output evaluation.
- Criterion-based scoring.
- Manual-review flags for ambiguous or uncertain evaluations.

The original evaluation outputs have been preserved. Human-review and reconciliation results are maintained separately.

---

## 6. Phase 1 — Multi-Model Benchmarking and Evaluation

**Status: Completed**

The initial benchmark generated 450 successful responses across three models, 50 questions and three repetitions.

The benchmark was evaluated using Evaluator V3.1.

### 6.1 Evaluation coverage

| Evaluation category | Responses |
|---|---:|
| Numeric | 108 |
| Exact | 108 |
| Code output | 90 |
| Academic rubric | 90 |
| Logical reasoning | 54 |
| **Total** | **450** |

### 6.2 Implemented functionality

- Multi-model inference benchmark.
- Repeated question execution.
- JSONL response storage.
- Automated objective evaluation.
- Academic rubric scoring.
- Logical reasoning rubric scoring.
- Manual-review identification.
- Evaluation summaries in JSON and CSV.

### 6.3 Phase 1 deliverables

- Complete 450-response benchmark dataset.
- Frozen Evaluator V3.1.
- Evaluation JSON and CSV outputs.
- Academic and reasoning review records.
- Objective evaluation reconciliation artifacts.

---

## 7. Phase 2 — Statistical Validation and Human Review

**Status: Completed**

Phase 2 focused on evaluating model consistency, validating automated evaluation results and assessing statistical uncertainty.

### 7.1 Objective evaluation reconciliation

The objective evaluation contains 306 decisions:

- 34 objective questions per model.
- Three repetitions per question.
- Three models.

The reconciled results are:

| Model | Correct | Total | Hybrid accuracy |
|---|---:|---:|---:|
| Gemma 2 9B | 98 | 102 | **96.08%** |
| Phi-3 Mini | 94 | 102 | **92.16%** |
| Mistral 7B | 88 | 102 | **86.27%** |
| **Combined** | **280** | **306** | **91.50%** |

These are hybrid reconciled results, not fully human-verified accuracy scores.

### 7.2 Objective audit coverage

The final reconciliation contains:

| Review source | Records |
|---|---:|
| Previously human-verified | 87 |
| Additional human sample audit | 45 |
| **Total human-reviewed** | **132** |
| Remaining automated decisions | 174 |
| **Total** | **306** |

The 45 additional records were selected through stratified sampling across three models and three objective evaluation categories.

All 45 sampled responses were verified as correct.

This audit provides additional evidence about automated evaluation reliability, but it does not establish that all 174 remaining automated decisions are correct.

### 7.3 Objective category-wise results

| Category | Correct | Total | Accuracy |
|---|---:|---:|---:|
| Exact | 108 | 108 | 100.00% |
| Numeric | 97 | 108 | 89.81% |
| Code output | 75 | 90 | 83.33% |

### 7.4 Academic understanding

All 90 academic responses were manually reviewed.

**Overall academic score: 94.86/100**

| Model | Human-reviewed academic score |
|---|---:|
| Gemma 2 9B | 95.60/100 |
| Mistral 7B | **98.90/100** |
| Phi-3 Mini | 90.07/100 |

### 7.5 Logical reasoning

All 54 reasoning responses were manually reviewed.

**Overall reasoning score: 84.54/100**

| Model | Human-reviewed reasoning score |
|---|---:|
| Gemma 2 9B | **91.94/100** |
| Phi-3 Mini | 90.56/100 |
| Mistral 7B | 71.11/100 |

These scores are based on the current reasoning rubrics and human verification.

### 7.6 Repetition consistency

Three repetitions were used to examine consistency across the objective questions.

| Model | Objective accuracy | Repetition standard deviation |
|---|---:|---:|
| Gemma 2 9B | 96.08% | 1.70 percentage points |
| Phi-3 Mini | 92.16% | 1.70 percentage points |
| Mistral 7B | 86.27% | 1.70 percentage points |

Question-cluster bootstrap confidence intervals were calculated using 10,000 iterations.

| Model | 95% bootstrap confidence interval |
|---|---:|
| Gemma 2 9B | 89.22–100.00% |
| Phi-3 Mini | 82.35–100.00% |
| Mistral 7B | 74.51–97.06% |

The intervals are broad because the evaluation contains only 34 objective question clusters per model.

### 7.7 Paired model comparison

A paired question-cluster bootstrap comparison used 20,000 iterations.

| Comparison | Accuracy difference | 95% CI |
|---|---:|---:|
| Gemma vs Mistral | +9.80 pp | +0.98 to +20.59 pp |
| Gemma vs Phi | +3.92 pp | -1.96 to +11.76 pp |
| Phi vs Mistral | +5.88 pp | -3.92 to +17.65 pp |

The Gemma–Mistral interval excludes zero in this exploratory comparison. The other two intervals include zero.

The comparisons are unadjusted for multiple testing and should not be treated as universal model superiority claims.

### 7.8 Phase 2 deliverables

- Objective reconciliation V1 and V2.
- Human-reviewed objective decisions.
- Additional unflagged response audit.
- Academic human-review results.
- Reasoning human-review results.
- Repetition consistency analysis.
- Question-cluster bootstrap confidence intervals.
- Paired model comparison analysis.

---

## 8. Phase 3 — Hardware and Resource Benchmarking

**Status: Completed and Validated**

Phase 3 evaluated the hardware performance of all three models on the LocalMind development workstation.

Both cold-start and warm-inference conditions were measured.

### 8.1 Benchmark methodology

The hardware monitoring system used:

- Ollama streaming generation API.
- psutil for inference-runner RAM and CPU monitoring.
- NVML for GPU VRAM and utilization monitoring.
- Approximately 200 ms monitoring intervals.
- The same generation prompt and inference settings across models.

Each model was measured once under cold and warm conditions.

### 8.2 Inference performance

| Model | Condition | TTFT | Wall time | Throughput |
|---|---|---:|---:|---:|
| Gemma 2 9B | Cold | 6,305 ms | 15.724 s | 27.19 tok/s |
| Gemma 2 9B | Warm | 505 ms | 9.522 s | 28.41 tok/s |
| Mistral 7B | Cold | 6,146 ms | 11.833 s | 44.98 tok/s |
| Mistral 7B | Warm | 396 ms | 5.364 s | 51.57 tok/s |
| Phi-3 Mini | Cold | 4,951 ms | 7.984 s | 84.48 tok/s |
| Phi-3 Mini | Warm | 384 ms | 3.293 s | 88.15 tok/s |

TTFT means time to first token.

### 8.3 Warm inference leaderboard

| Rank | Model | Throughput |
|---|---|---:|
| 1 | Phi-3 Mini | **88.15 tokens/sec** |
| 2 | Mistral 7B | **51.57 tokens/sec** |
| 3 | Gemma 2 9B | **28.41 tokens/sec** |

Phi-3 Mini delivered the highest measured generation throughput.

### 8.4 Resource utilization

| Model | Peak runner RAM | Peak system-wide GPU VRAM |
|---|---:|---:|
| Gemma 2 9B | 1,992.47 MB | 6,338.62 MB |
| Mistral 7B | 546.20 MB | 5,066.62 MB |
| Phi-3 Mini | 583.76 MB | 3,966.62 MB |

**Monitoring interpretation:**

- Runner RAM refers to the monitored `llama-server.exe` inference process.
- GPU VRAM and utilization are system-wide measurements, not process-specific model measurements.
- CPU utilization may exceed 100% because psutil reports utilization summed across CPU cores.
- Peak runner RAM is more reliable than cold-start average RAM when the inference process is starting or being replaced.

### 8.5 Phase 3 observations

- Phi-3 Mini demonstrated the fastest cold and warm inference.
- Mistral 7B provided intermediate generation throughput.
- Gemma 2 9B showed the highest monitored inference-runner RAM peak.
- Model loading contributed significantly to cold-start latency.
- Warm inference substantially reduced time to first token.

These measurements are descriptive and preliminary because only one cold and one warm run were performed per model.

### 8.6 Phase 3 deliverables

Location:

```text
results/
└── phase3_hardware/
    └── consolidated/
        ├── phase3_hardware_consolidated.json
        ├── phase3_hardware_comparison.csv
        └── PHASE3_REPORT.md
```

Six selected benchmark records were successfully consolidated:

- Three models.
- Two conditions per model.
- Six validated benchmark records.

All JSON, CSV and Markdown deliverables passed validation.

---

## 9. Phase 4 — Final Benchmark Analysis and Model Selection

**Status: Completed and Validated**

Phase 4 combines the quality evaluation from Phases 1 and 2 with the hardware measurements from Phase 3.

The objective was to identify the most suitable local model for LocalMind rather than simply selecting the fastest model.

### 9.1 Phase 4.1 — Objective Audit Validation

**Status: Completed**

The objective audit coverage was independently checked against the final reconciliation CSV.

| Validation | Result |
|---|---:|
| Total objective decisions | 306 |
| Human-reviewed decisions | 132 |
| Automated decisions retained | 174 |
| Correct decisions | 280 |
| Incorrect decisions | 26 |
| Hybrid accuracy | 91.50% |

The final model-wise results were also verified.

### 9.2 Phase 4.2 — Human-Reviewed Quality Consolidation

**Status: Completed**

A total of 144 responses were consolidated from 16 human-review files.

| Model | Academic | Reasoning | Equal-domain average | Response-weighted average |
|---|---:|---:|---:|---:|
| Gemma 2 9B | 95.60 | 91.94 | **93.77** | 94.23 |
| Mistral 7B | **98.90** | 71.11 | 85.01 | 88.48 |
| Phi-3 Mini | 90.07 | 90.56 | 90.31 | 90.25 |

Equal-domain and response-weighted averages are descriptive aggregates, not official benchmark scores.

### 9.3 Phase 4.3 — Unified Model Comparison

**Status: Completed**

Objective accuracy, academic quality, reasoning quality, inference performance and resource measurements were consolidated into a unified comparison.

| Metric | Gemma 2 9B | Phi-3 Mini | Mistral 7B |
|---|---:|---:|---:|
| Hybrid objective accuracy | **96.08%** | 92.16% | 86.27% |
| Academic score | 95.60 | 90.07 | **98.90** |
| Reasoning score | **91.94** | 90.56 | 71.11 |
| Equal-domain average | **93.77** | 90.31 | 85.01 |
| Warm throughput | 28.41 tok/s | **88.15 tok/s** | 51.57 tok/s |
| Cold throughput | 27.19 tok/s | **84.48 tok/s** | 44.98 tok/s |
| Warm TTFT | 505 ms | **384 ms** | 396 ms |
| Cold TTFT | 6,305 ms | **4,951 ms** | 6,146 ms |

The comparison demonstrates different strengths across the models rather than a single model leading every category.

### 9.4 Phase 4.4 — Model Selection

**Status: Completed — Provisional Selection**

The selection criterion was balanced performance across response quality, inference speed and hardware utilization.

<ins>Primary model: Phi-3 Mini (`phi3:mini`)</ins>

Reasons:

- Highest measured warm throughput: 88.15 tokens/sec.
- Highest measured cold throughput: 84.48 tokens/sec.
- Competitive academic and reasoning performance.
- Lower system-wide GPU VRAM peak in the recorded tests.
- Suitable candidate for a responsive local assistant on the available hardware.

<ins>Fallback model: Gemma 2 9B (`gemma2:9b`)</ins>

Reasons:

- Highest hybrid objective accuracy: 96.08%.
- Strongest human-reviewed reasoning score: 91.94/100.
- Strong academic performance: 95.60/100.
- Useful alternative for tasks where response quality takes priority over generation speed.

Mistral 7B remains part of the benchmark but was not selected as the default model.

**Selection caveat:** This is a provisional model selection based on the current benchmark. It is not yet a confirmed winner for document retrieval or RAG workloads.

### 9.5 Phase 4.5 — Final Report and Closure

**Status: Completed and Validated**

The final report and closure summary were generated and validated.

Final artifacts:

```text
backend/
└── results/
    └── phase4_analysis/
        ├── phase4_human_review_quality.json
        ├── phase4_human_review_quality.csv
        ├── phase4_human_review_records.csv
        ├── phase4_unified_model_comparison.json
        ├── phase4_unified_model_comparison.csv
        ├── PHASE4_REPORT.md
        ├── phase4_model_selection.json
        ├── PHASE4_MODEL_SELECTION.md
        ├── PHASE4_FINAL_REPORT.md
        └── phase4_closure_summary.json
```

Final validation confirmed:

- Objective audit coverage.
- Human-review coverage.
- Hardware benchmark coverage.
- Primary and fallback model selection.
- Documented limitations.
- Phase 5 development direction.

---

## 10. Current Model Comparison and Selection

The consolidated results are:

| Metric | Gemma 2 9B | Phi-3 Mini | Mistral 7B |
|---|---:|---:|---:|
| Objective accuracy | **96.08%** | 92.16% | 86.27% |
| Academic score | 95.60 | 90.07 | **98.90** |
| Reasoning score | **91.94** | 90.56 | 71.11 |
| Equal-domain average | **93.77** | 90.31 | 85.01 |
| Warm throughput | 28.41 tok/s | **88.15 tok/s** | 51.57 tok/s |
| Cold throughput | 27.19 tok/s | **84.48 tok/s** | 44.98 tok/s |
| Peak runner RAM | 1,992.47 MB | 583.76 MB | 546.20 MB |
| Peak system-wide GPU VRAM | 6,338.62 MB | **3,966.62 MB** | 5,066.62 MB |

**Current selection:**

- Primary: `phi3:mini`
- Fallback: `gemma2:9b`

The selection prioritizes a practical balance of response quality, inference speed and resource usage.

The next phase will evaluate whether this selection remains suitable when models are used with real local documents and retrieval-augmented generation.

---

## 11. Research Integrity and Limitations

The current benchmark has several limitations:

1. The benchmark contains 50 questions and should not be treated as a universal measure of LLM capability.
2. The 174 remaining objective decisions retain automated scores and have not all been manually verified.
3. The 45-record sample audit does not prove that all remaining automated decisions are correct.
4. Automated answer extraction can produce false negatives or ambiguous matches.
5. Statistical confidence intervals are based on only 34 objective question clusters per model.
6. Paired comparison intervals are exploratory and unadjusted for multiple testing.
7. Phase 3 cold and warm hardware measurements are single-run observations.
8. System-wide GPU measurements are not equivalent to process-specific model memory consumption.
9. Generation throughput does not measure document retrieval performance.
10. The current benchmark does not establish which model performs best on a complete retrieval-augmented generation (RAG) workload.

The project will maintain separate accuracy, reasoning, speed, stability and resource metrics rather than prematurely combining them into an arbitrary weighted score.

---

## 12. Phase 5 — Local AI Assistant Development

**Status: Upcoming**

Phase 5 will transform the benchmarking platform into a practical, fully local academic assistant.

The focus will shift from standalone model benchmarking to evaluating models as components of an end-to-end offline knowledge retrieval system.

### Planned architecture

```text
             LOCAL DOCUMENTS
                    |
                    v
          Document Ingestion
                    |
                    v
          Text Extraction
                    |
                    v
           Chunking Pipeline
                    |
                    v
          Local Embedding Model
                    |
                    v
          Vector Database / Index
                    |
                    v
             Semantic Search
                    |
                    v
          Optional Reranking
                    |
                    v
          Selected Local LLM
                    |
                    v
          Grounded Answer
                    |
                    v
          Source Citations
```

### Planned capabilities

- Local PDF and document ingestion.
- Text extraction and preprocessing.
- Document chunking and metadata management.
- Local embedding model evaluation.
- Vector search and semantic retrieval.
- Optional reranking.
- Retrieval-augmented generation (RAG).
- Source-grounded answers with citations.
- Local conversation interface.
- Configurable model selection.
- Offline operation without cloud AI APIs.

### Phase 5 evaluation priorities

The assistant will require separate evaluation of:

- Embedding model quality.
- Retrieval precision and recall.
- Chunking strategies.
- Retrieval latency.
- Reranking effectiveness.
- Answer correctness and relevance.
- Groundedness and hallucination resistance.
- Citation correctness.
- End-to-end response latency.
- RAM and VRAM utilization.

The primary objective is to determine which model and retrieval configuration performs best on LocalMind's actual offline search workload.

---

## 13. Phase 6 — Integration and Optimization

**Status: Planned**

Phase 6 will focus on completing and optimizing the application.

Planned work:

- Integrate the selected local models.
- Build a complete assistant interface.
- Integrate document retrieval and RAG.
- Optimize inference and retrieval latency.
- Improve memory and GPU utilization.
- Add model switching and configuration.
- Add benchmarking and performance visualization.
- Conduct end-to-end testing.
- Validate reliable offline operation.

---

## 14. Current Project Structure

Main benchmark artifacts:

```text
LocalMind/
│
├── README.md
│
├── backend/
│   ├── benchmarking/
│   │   ├── benchmark_engine.py
│   │   ├── benchmark_runner.py
│   │   ├── evaluator_v3_1.py
│   │   ├── phase3_resource_monitor.py
│   │   ├── phase2_objective_statistics.py
│   │   ├── phase2_paired_comparison.py
│   │   └── reconcile_objective_audit_v2.py
│   │
│   ├── datasets/
│   │   ├── academic_benchmark_v2.json
│   │   ├── rubrics_v2.json
│   │   └── reasoning_rubrics_v2.json
│   │
│   └── results/
│       ├── multi_model/
│       │   └── localmind_complete_450.jsonl
│       │
│       ├── evaluations_v3_1_full/
│       │   ├── objective_reconciliation_306_v2.csv
│       │   ├── objective_reconciliation_v2_summary.json
│       │   ├── objective_reconciliation_v2_model_summary.csv
│       │   └── human_review_*.csv
│       │
│       └── phase4_analysis/
│           ├── PHASE4_FINAL_REPORT.md
│           ├── PHASE4_MODEL_SELECTION.md
│           ├── PHASE4_REPORT.md
│           ├── phase4_closure_summary.json
│           ├── phase4_model_selection.json
│           ├── phase4_unified_model_comparison.json
│           ├── phase4_unified_model_comparison.csv
│           ├── phase4_human_review_quality.json
│           ├── phase4_human_review_quality.csv
│           └── phase4_human_review_records.csv
│
└── results/
    └── phase3_hardware/
        └── consolidated/
            ├── phase3_hardware_consolidated.json
            ├── phase3_hardware_comparison.csv
            └── PHASE3_REPORT.md
```

This is a representative structure of the main benchmark artifacts; additional scripts, backups and intermediate reports are maintained separately.

---

## 15. Final Project Objective

The intended final product consists of four major components:

**A. Local AI Assistant**

A privacy-focused academic assistant that runs locally and supports learning, programming and document-based question answering.

**B. Benchmarking Engine**

A reproducible evaluation framework capable of testing local LLMs using standardized datasets, multiple repetitions, automated scoring and manual verification.

**C. Performance Dashboard**

An interface comparing models across:

- Accuracy.
- Academic understanding.
- Logical reasoning.
- Generation speed.
- Latency.
- Consistency.
- RAM consumption.
- VRAM consumption.
- GPU utilization.

**D. Model Selection System**

A transparent comparison mechanism that identifies suitable local models based on task requirements and hardware constraints.

---

## 16. Current Project Status

| Phase / Component | Status |
|---|---|
| Phase 1 — Multi-model benchmarking | Completed |
| Phase 2 — Statistical validation and human review | Completed |
| Phase 3 — Hardware and resource benchmarking | Completed |
| Phase 4.1 — Objective audit validation | Completed |
| Phase 4.2 — Human-reviewed quality consolidation | Completed |
| Phase 4.3 — Unified model comparison | Completed |
| Phase 4.4 — Model selection | Completed |
| Phase 4.5 — Final benchmark report | Completed |
| Phase 5 — Local AI assistant development | Upcoming |
| Phase 6 — Integration and optimization | Planned |

**Current milestone:** Phase 4 completed — final benchmark report generated and validated.

**Next milestone:** Phase 5 — build the local document ingestion, embedding, retrieval and RAG pipeline.

**Current primary model:** Phi-3 Mini (`phi3:mini`), provisionally selected.

**Fallback model:** Gemma 2 9B (`gemma2:9b`).

**Long-term vision:** A fully local, privacy-preserving AI academic assistant combined with a reproducible multi-model benchmarking and performance analysis platform.

---

*LocalMind — Private AI. Local Intelligence. Measurable Performance.*
