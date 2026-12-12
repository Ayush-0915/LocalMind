<div align="center">

# 🧠 LocalMind

**A private, offline AI academic assistant, built on evidence from a reproducible local LLM benchmark**

![Python](https://img.shields.io/badge/Python-3.11.9-3776AB?logo=python&logoColor=white)
![Ollama](https://img.shields.io/badge/Runtime-Ollama-000000?logo=ollama&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6)
![Benchmark](https://img.shields.io/badge/Benchmark-450%20responses-success)
![Status](https://img.shields.io/badge/Status-Phase%204%20complete-blue)

[Results](#-key-results) •
[Methodology](#-methodology) •
[Model Selection](#-model-selection) •
[Setup](#-setup) •
[Roadmap](#-roadmap) •
[Limitations](#-limitations)

</div>

---

## 📌 Overview

Which local LLM should power an academic assistant on a laptop with 8 GB of VRAM? LocalMind answers this by measuring it.

The project has two parts:

| Part | Description | State |
|---|---|---|
| **Benchmarking platform** | Compares local models on accuracy, academic understanding, reasoning, speed, consistency and resource use | ✅ Built |
| **Local AI assistant** | Answers academic and programming questions, and searches local documents, without cloud AI APIs | 🔜 Phase 5 |

**Principles:** local data processing · offline inference · reproducible runs · human-checked evaluation · transparent limitations

## 🏆 Key Results

**450 responses** (3 models × 50 questions × 3 repetitions) with **0 failed responses**.

| Metric | Gemma 2 9B | Phi-3 Mini | Mistral 7B |
|---|---:|---:|---:|
| Objective accuracy (hybrid) | **96.08%** | 92.16% | 86.27% |
| Academic score (/100) | 95.60 | 90.07 | **98.90** |
| Reasoning score (/100) | **91.94** | 90.56 | 71.11 |
| Equal-domain average¹ | **93.77** | 90.31 | 85.01 |
| Warm throughput (tok/s) | 28.41 | **88.15** | 51.57 |
| Warm time to first token | 505 ms | **384 ms** | 396 ms |
| Peak runner RAM | 1,992 MB | 584 MB | **546 MB** |
| Peak GPU VRAM (system-wide) | 6,339 MB | **3,967 MB** | 5,067 MB |

¹ Mean of the academic and reasoning scores. A descriptive aggregate, not an official benchmark score.

**Takeaway:** no model wins everywhere. Gemma 2 is the most accurate, Phi-3 Mini is the fastest and uses the least VRAM, and Mistral scores highest on academic answers but lowest on reasoning.

## 🎯 Model Selection

| Role | Model | Why |
|---|---|---|
| **Primary** | `phi3:mini` | 3.1× the warm throughput of Gemma 2, lowest VRAM peak, competitive quality |
| **Fallback** | `gemma2:9b` | Highest objective accuracy and reasoning score, for quality-first tasks |

Mistral 7B stays in the benchmark but is not a default.

> [!IMPORTANT]
> This selection is **provisional**. It has not yet been validated on document retrieval or RAG workloads, which is the focus of Phase 5.

## 🔬 Methodology

```mermaid
flowchart LR
    A[50 questions] --> B[3 models × 3 repetitions]
    B --> C[450 responses]
    C --> D[Evaluator V3.1]
    D --> E[Human review and reconciliation]
    E --> G[Model selection]
    H[Hardware benchmark] --> G
```

### Models

| Model | Parameters | Quantization | Context |
|---|---:|---|---:|
| Gemma 2 9B | 9.2B | Q4_0 | 8,192 |
| Phi-3 Mini | 3.8B | Q4_0 | 131,072 |
| Mistral 7B | 7.2B | Q4_K_M | 32,768 |

### Dataset

| Category | Questions | Responses | Evaluation |
|---|---:|---:|---|
| Numeric | 12 | 108 | Expected numerical answer |
| Exact | 12 | 108 | Exact-answer verification |
| Code output | 10 | 90 | Program output verification |
| Academic | 10 | 90 | Criterion-based rubric |
| Logical reasoning | 6 | 54 | Reasoning rubric |
| **Total** | **50** | **450** | |

Evaluator V3.1 is frozen. It extracts and verifies answers, applies the V2 rubrics and flags uncertain cases for manual review. Original outputs are preserved, and human-review results are stored separately.

### Human verification

- **Academic and reasoning:** all 144 responses manually reviewed.
- **Objective:** 132 of 306 decisions human-reviewed (87 previously verified plus a 45-record stratified audit, all 45 confirmed correct). The other 174 keep their automated scores.

## 📊 Detailed Results

<details>
<summary><b>Objective accuracy and consistency</b></summary>

<br>

| Model | Correct | Accuracy | Repetition SD | 95% bootstrap CI |
|---|---:|---:|---:|---:|
| Gemma 2 9B | 98 / 102 | 96.08% | 1.70 pp | 89.22 – 100.00% |
| Phi-3 Mini | 94 / 102 | 92.16% | 1.70 pp | 82.35 – 100.00% |
| Mistral 7B | 88 / 102 | 86.27% | 1.70 pp | 74.51 – 97.06% |
| **Combined** | **280 / 306** | **91.50%** | | |

| Category | Correct | Accuracy |
|---|---:|---:|
| Exact | 108 / 108 | 100.00% |
| Numeric | 97 / 108 | 89.81% |
| Code output | 75 / 90 | 83.33% |

Confidence intervals use a question-cluster bootstrap with 10,000 iterations.

</details>

<details>
<summary><b>Paired model comparison</b></summary>

<br>

| Comparison | Accuracy difference | 95% CI | Excludes zero? |
|---|---:|---:|:---:|
| Gemma vs Mistral | +9.80 pp | +0.98 to +20.59 pp | Yes |
| Gemma vs Phi | +3.92 pp | −1.96 to +11.76 pp | No |
| Phi vs Mistral | +5.88 pp | −3.92 to +17.65 pp | No |

Paired question-cluster bootstrap, 20,000 iterations. Exploratory and unadjusted for multiple testing.

</details>

<details>
<summary><b>Quality scores by weighting</b></summary>

<br>

| Model | Academic | Reasoning | Equal-domain | Response-weighted |
|---|---:|---:|---:|---:|
| Gemma 2 9B | 95.60 | 91.94 | 93.77 | 94.23 |
| Phi-3 Mini | 90.07 | 90.56 | 90.31 | 90.25 |
| Mistral 7B | 98.90 | 71.11 | 85.01 | 88.48 |

</details>

<details>
<summary><b>Hardware performance (cold and warm)</b></summary>

<br>

| Model | Condition | TTFT | Wall time | Throughput |
|---|---|---:|---:|---:|
| Gemma 2 9B | Cold | 6,305 ms | 15.724 s | 27.19 tok/s |
| Gemma 2 9B | Warm | 505 ms | 9.522 s | 28.41 tok/s |
| Mistral 7B | Cold | 6,146 ms | 11.833 s | 44.98 tok/s |
| Mistral 7B | Warm | 396 ms | 5.364 s | 51.57 tok/s |
| Phi-3 Mini | Cold | 4,951 ms | 7.984 s | 84.48 tok/s |
| Phi-3 Mini | Warm | 384 ms | 3.293 s | 88.15 tok/s |

**Settings:** `temperature=0.2`, `num_ctx=4096`, `num_predict=256`, same prompt for all models.

**Monitoring:** Ollama streaming API, `psutil` and NVML, sampled about every 200 ms. One cold and one warm run per model.

- Runner RAM is that of the `llama-server.exe` process.
- GPU VRAM and utilization are system-wide, not model-specific.
- CPU usage can exceed 100% because it is summed across cores.

</details>

## 🖥️ Test Environment

| Component | Configuration |
|---|---|
| CPU | Intel Core i9-13900HX |
| GPU | NVIDIA RTX 4060 Laptop, 8 GB VRAM |
| RAM | 32 GB |
| OS | Windows |
| Runtime | Python 3.11.9 · Ollama · Node.js v24.19.0 |
| Libraries and tools | NumPy, Pandas, psutil, NVML, Git, PowerShell |
| Data formats | JSON / JSONL (datasets, results), CSV (reports, review records) |

## ⚙️ Setup

**Prerequisites:** Windows, Python 3.11, [Ollama](https://ollama.com), and an NVIDIA GPU for GPU monitoring.

```powershell
# Pull the benchmarked models
ollama pull phi3:mini
ollama pull gemma2:9b
ollama pull mistral:7b

# Create an environment and install core packages
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install numpy pandas psutil nvidia-ml-py
```

## 📁 Project Structure

```text
LocalMind/
├── README.md
├── backend/
│   ├── benchmarking/
│   │   ├── benchmark_engine.py
│   │   ├── benchmark_runner.py
│   │   ├── evaluator_v3_1.py
│   │   ├── phase3_resource_monitor.py
│   │   ├── phase2_objective_statistics.py
│   │   ├── phase2_paired_comparison.py
│   │   └── reconcile_objective_audit_v2.py
│   ├── datasets/
│   │   ├── academic_benchmark_v2.json
│   │   ├── rubrics_v2.json
│   │   └── reasoning_rubrics_v2.json
│   └── results/
│       ├── multi_model/             # raw 450 responses
│       ├── evaluations_v3_1_full/   # reconciliation and human reviews
│       └── phase4_analysis/         # comparison, selection, final report
└── results/
    └── phase3_hardware/
        └── consolidated/            # hardware JSON, CSV, report
```

**Start here:** `backend/results/phase4_analysis/PHASE4_FINAL_REPORT.md`

## 🗺️ Roadmap

| Phase | Scope | Status |
|---|---|:---:|
| 1 | Multi-model benchmarking and automated evaluation | ✅ |
| 2 | Statistical validation and human review | ✅ |
| 3 | Hardware and resource benchmarking | ✅ |
| 4 | Final analysis and model selection | ✅ |
| **5** | **Local assistant with RAG** | 🔜 Next |
| 6 | Integration and optimization | 📋 Planned |

### Phase 5: planned RAG pipeline

```mermaid
flowchart TD
    A[Local documents] --> B[Ingestion and text extraction]
    B --> C[Chunking and metadata]
    C --> D[Local embedding model]
    D --> E[(Vector index)]
    Q[User question] --> F[Semantic search]
    E --> F
    F --> G[Optional reranking]
    G --> H[Selected local LLM]
    H --> I[Grounded answer with citations]
```

Phase 5 will evaluate embedding quality, chunking strategies, retrieval precision and recall, reranking, answer correctness, groundedness, citation accuracy, end-to-end latency and RAM/VRAM use.

### Phase 6: planned

- Complete assistant interface with model switching and configuration
- Performance dashboard comparing accuracy, speed, consistency and resource use
- Task-based model selection
- Latency and memory optimization
- End-to-end testing and offline validation

## ⚠️ Limitations

- **Small dataset:** 50 questions (34 objective clusters per model) do not measure general LLM capability, so confidence intervals are wide.
- **Partial human verification:** 174 objective decisions remain automated, and the 45-record audit does not prove they are all correct.
- **Automated extraction:** it can produce false negatives or ambiguous matches.
- **Exploratory statistics:** paired comparisons are not corrected for multiple testing.
- **Single-run hardware tests:** speed and memory figures are preliminary.
- **System-wide GPU readings:** these are not per-model memory consumption.
- **No RAG evaluation yet:** generation throughput says nothing about retrieval performance.

Accuracy, reasoning, speed, stability and resource metrics are deliberately reported separately rather than merged into one arbitrary weighted score.

---

<div align="center">

**LocalMind: Private AI. Local Intelligence. Measurable Performance.**

</div>
