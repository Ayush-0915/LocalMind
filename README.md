# LocalMind — Private, Offline AI Academic Assistant & LLM Benchmarking Platform

> **Project Status:** Phase 1 — Multi-Model Benchmarking Completed  
> **Current Stage:** Statistical Validation & Hardware Benchmarking  
> **Platform:** Windows · Python · Ollama · Local LLMs  
> **Primary Objective:** Build a privacy-focused, fully local AI academic assistant with a reproducible multi-model evaluation and benchmarking system.

---

## 1. Project Overview

LocalMind is a locally running AI platform designed to explore, evaluate, and eventually deploy local Large Language Models (LLMs) for academic assistance.

The project has two major objectives:

1. **Local AI Assistant:** Develop an AI assistant that can answer academic questions, explain concepts, assist with programming, and support learning without depending on cloud-based AI APIs.
2. **LLM Benchmarking Platform:** Build a reproducible evaluation system to compare local language models based on accuracy, academic understanding, logical reasoning, inference speed, latency, consistency, and hardware resource consumption.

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
- Compare different AI models using standardized benchmarks.
- Understand model accuracy, strengths, and limitations.
- Monitor inference performance and hardware utilization.
- Select the most appropriate model for a particular task.

LocalMind aims to combine a practical AI assistant with a research-oriented model evaluation framework.

## 3. Hardware and Development Environment

### Development hardware

| Component | Configuration |
|---|---|
| Processor | Intel Core i9-13900HX |
| GPU | NVIDIA RTX 4060 Laptop GPU |
| GPU VRAM | 8 GB |
| System RAM | 32 GB |
| Operating System | Windows 10 Home Single Language |
| Python | 3.11.9 |
| Node.js | v24.19.0 |
| Ollama | Local model runtime |
| CUDA | NVIDIA CUDA environment |

### Primary technologies

| Technology | Purpose |
|---|---|
| Python | Core development and evaluation |
| Ollama | Local LLM inference |
| NumPy / Pandas | Data processing and analysis |
| JSON / JSONL | Dataset and benchmark storage |
| CSV | Evaluation reports and human-review records |
| Git | Version control |
| PowerShell | Development and automation |

## 4. Local Language Models

Three quantized local models are currently included in the benchmark.

| Model | Parameters | Quantization | Context |
|---|---:|---|---:|
| Gemma 2 9B | 9.2B | Q4_0 | 8,192 |
| Phi-3 Mini | 3.8B | Q4_0 | 131,072 |
| Mistral 7B | 7.2B | Q4_K_M | 32,768 |

All three models were evaluated using comparable generation settings:

```python
temperature = 0.2
num_predict = 512
num_ctx = 4096
```

The benchmark uses the same question set and repetition strategy to support a controlled comparison.

## 5. Benchmark Methodology

### Dataset and inference experiment

The academic benchmark contains 50 questions divided across multiple evaluation categories.

Each of the three models answers all 50 questions three times.

| Metric | Value |
|---|---:|
| Models | 3 |
| Questions | 50 |
| Repetitions per model | 3 |
| Responses per model | 150 |
| Total responses | 450 |
| Failed responses | 0 |

The completed inference experiment produced 450 successful responses.

### Evaluation categories

The 450 responses are divided into the following categories:

| Category | Total responses | Evaluation approach |
|---|---:|---|
| Numeric | 108 | Expected numerical answer |
| Exact | 108 | Exact-answer verification |
| Code output | 90 | Programming output verification |
| Academic rubric | 90 | Criterion-based evaluation |
| Logical reasoning | 54 | Reasoning rubric |
| **Total** | **450** | |

### Evaluation system

LocalMind uses Evaluator V3.1 as its current frozen evaluation engine.

It uses:

- Academic benchmark dataset V2.
- Academic rubrics V2.
- Reasoning rubrics V2.
- Answer extraction and verification.
- Numeric and code-output evaluation.
- Criterion-based scoring.
- Manual-review flags for ambiguous or uncertain evaluations.

The original V3.1 evaluation has been preserved.

## 6. Current Benchmark Results

### 6.1 Objective accuracy

After reviewing flagged evaluations and reconciling the results:

| Model | Correct | Total | Accuracy |
|---|---:|---:|---:|
| Gemma 2 9B | 98 | 102 | **96.08%** |
| Phi-3 Mini | 94 | 102 | **92.16%** |
| Mistral 7B | 88 | 102 | **86.27%** |
| **Combined** | **280** | **306** | **91.50%** |

Important: This is a hybrid reconciled result. Of the 306 objective responses, 87 were manually reviewed and 219 retain their original automated decisions. It is not a fully human-verified accuracy score.

### 6.2 Category-wise objective results

| Category | Correct | Total | Accuracy |
|---|---:|---:|---:|
| Exact | 108 | 108 | 100.00% |
| Numeric | 97 | 108 | 89.81% |
| Code output | 75 | 90 | 83.33% |

### 6.3 Academic understanding

All 90 academic responses were manually reviewed.

**Overall academic score: 94.86/100**

| Question | Average score |
|---|---:|
| AC01 | 100 |
| AC02 | 100 |
| AC03 | 100 |
| AC04 | 100 |
| AC05 | 100 |
| AC06 | 100 |
| AC07 | 92.67 |
| AC08 | 100 |
| AC09 | 67.00 |
| AC10 | 88.89 |

### 6.4 Logical reasoning

All 54 logical reasoning responses were manually reviewed.

| Model | Human-reviewed score |
|---|---:|
| Gemma 2 9B | **85.56/100** |
| Phi-3 Mini | **83.89/100** |
| Mistral 7B | **77.78/100** |

Combined equal-weighted reasoning score: **82.41/100**.

### 6.5 Inference performance

The following figures are based on the three repetition-level benchmark measurements.

| Model | Average generation speed | Average of repetition-level median latency |
|---|---:|---:|
| Gemma 2 9B | 29.42 tokens/sec | 6.15 sec |
| Phi-3 Mini | **88.65 tokens/sec** | **3.99 sec** |
| Mistral 7B | 49.98 tokens/sec | 4.60 sec |

**Current observations:**

- Gemma 2 9B leads in objective accuracy and human-reviewed reasoning.
- Phi-3 Mini delivers the highest generation speed and lowest reported latency.
- Mistral 7B currently trails the other models in objective accuracy.

These findings do not establish a final overall winner. Further statistical and hardware validation is required.

## 7. Human Review and Evaluation Audit

A total of 87 flagged objective responses were manually reviewed.

| Evaluation type | Reviewed | Correct | Incorrect |
|---|---:|---:|---:|
| Numeric | 71 | 60 | 11 |
| Code output | 15 | 0 | 15 |
| Exact | 1 | 1 | 0 |
| **Total** | **87** | **61** | **26** |

The manual review identified both genuine model errors and answer-extraction errors.

For example, the Phi-3 Mini response to the Romeo and Juliet question correctly identified William Shakespeare, but the automated evaluator extracted an unrelated explanatory phrase.

Human review was therefore used to override the incorrect automated decision.

The review process preserves:

- Original model responses.
- Reference answers.
- Automated evaluation decisions.
- Human-verified decisions.
- Reviewer notes.
- Reconciliation source files.

## 8. Current Project Progress

### Phase 1 — Multi-Model Benchmarking and Evaluation

**Status: Completed**

Implemented:

- Three-model inference benchmark.
- 50-question academic benchmark.
- Three repetitions per model.
- 450 successful responses.
- Evaluator V3.1.
- Academic and reasoning rubric evaluation.
- Human review of all 90 academic responses.
- Human review of all 54 reasoning responses.
- Manual audit of 87 flagged objective responses.
- Reconciliation of all 306 objective responses.

### Phase 2 — Statistical Validation

**Status: Pending**

Planned activities:

- Calculate model-wise standard deviation.
- Analyze repetition consistency.
- Calculate confidence intervals.
- Evaluate accuracy stability.
- Investigate extraction errors.
- Perform representative manual audits of unflagged responses.
- Compare model performance across question categories.

### Phase 3 — Hardware and Resource Benchmarking

**Status: Pending**

Planned measurements:

- Actual GPU VRAM consumption using NVIDIA monitoring tools.
- Process-specific RAM consumption.
- GPU utilization.
- GPU power consumption.
- Cold-start model loading time.
- Warm-start model loading time.
- Time to first token (TTFT).
- Generation throughput.
- Response latency.
- Resource consumption under comparable conditions.

### Phase 4 — Final Benchmark Analysis and Reporting

**Status: Pending**

Planned deliverables:

- Final model comparison.
- Accuracy and reasoning charts.
- Inference performance charts.
- Resource utilization comparison.
- Model stability analysis.
- Final benchmark report.
- CSV and JSON exports.
- Research methodology documentation.
- Limitations and future improvements.

### Phase 5 — LocalMind AI Assistant Development

**Status: Future development**

The next major objective is to turn the benchmarking platform into a practical local AI assistant.

Planned capabilities:

- Local model selection.
- Academic question answering.
- Concept explanation.
- Programming assistance.
- Conversation interface.
- Local document interaction.
- Model performance monitoring.
- Offline inference.
- Configurable inference parameters.

### Phase 6 — Integration, Optimization and Final Demonstration

**Status: Future development**

Final activities:

- Integrate the assistant with the benchmark engine.
- Build an interactive model comparison dashboard.
- Optimize local inference.
- Improve user experience.
- Validate offline operation.
- Test reliability and performance.
- Prepare final project documentation and demonstration.

---

## 9. Current Project Structure

The following represents the main benchmark artifacts created so far.

```text
LocalMind/
│
├── .gitignore
│
├── backend/
│   ├── benchmarking/
│   │   ├── benchmark_engine.py
│   │   ├── benchmark_runner.py
│   │   ├── evaluator_v3_1.py
│   │   └── reconcile_objective_audit.py
│   │
│   ├── datasets/
│   │   ├── academic_benchmark_v2.json
│   │   ├── rubrics_v2.json
│   │   └── reasoning_rubrics_v2.json
│   │
│   └── results/
│       └── evaluations_v3_1_full/
│           ├── 20261212_135111_evaluations_v3_1.json
│           ├── human_review_*.csv
│           ├── objective_reconciliation_306.csv
│           ├── objective_reconciliation_summary.json
│           └── objective_reconciliation_model_summary.csv
│
└── README.md
```

Additional frontend and application components will be documented as they are implemented.

## 10. Research Integrity and Limitations

The current benchmark has several limitations that must be addressed before making final research claims.

1. The 219 unflagged objective responses have not all been manually verified.
2. Automated exact-answer and numeric extraction can produce false negatives or ambiguous matches.
3. System-wide memory deltas are not equivalent to process-specific model memory consumption.
4. Near-zero VRAM deltas may occur when model memory is already included in the measurement baseline.
5. Cold-start and warm-start measurements require separate analysis.
6. The benchmark contains 50 questions and should not be treated as a universal measure of LLM capability.
7. The academic and reasoning scores are manually evaluated using the current rubric definitions and should be interpreted within that scope.

The project will maintain separate accuracy, reasoning, speed, stability, and resource metrics instead of prematurely combining them into an arbitrary weighted score.

## 11. Final Project Objective

The intended final product is a complete local AI ecosystem consisting of:

**A. Local AI Assistant**

A privacy-focused academic assistant that runs locally, supports learning and programming, and operates without requiring cloud AI APIs.

**B. Benchmarking Engine**

A reproducible evaluation framework capable of testing multiple local LLMs using standardized datasets, multiple repetitions, automated scoring, and manual verification.

**C. Performance Dashboard**

An interactive interface that compares models across:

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

A transparent model comparison mechanism that helps users choose the most appropriate local model based on their task and hardware constraints.

---

## 12. Current Status Summary

| Area | Status |
|---|---|
| Local model setup | Completed |
| Multi-model inference | Completed |
| 450-response dataset | Completed |
| Evaluator V3.1 | Completed |
| Academic human review | Completed |
| Reasoning human review | Completed |
| Objective manual audit | Completed |
| Objective reconciliation | Completed |
| Statistical validation | Pending |
| Hardware benchmarking | Pending |
| Final benchmark report | Pending |
| AI assistant implementation | Future development |
| Dashboard and integration | Future development |
| Final demonstration | Future development |

**Current milestone:** Phase 1 completed — 450-response multi-model evaluation and human-review reconciliation.

**Next milestone:** Statistical validation, followed by hardware benchmarking.

**Long-term vision:** A fully local, privacy-preserving AI academic assistant combined with a reproducible multi-model benchmarking and performance analysis platform.

---

*LocalMind — Private AI. Local Intelligence. Measurable Performance.*