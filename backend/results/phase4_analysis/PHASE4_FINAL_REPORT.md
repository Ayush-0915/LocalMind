# LocalMind ? Phase 4 Final Benchmark Report

**Generated:** 2026-12-12T10:20:02.146609+00:00

**Phase:** Final Benchmark Analysis and Model Selection

## 1. Executive Summary

Phase 4 consolidates objective accuracy, human-reviewed academic and reasoning quality, hardware performance, and resource measurements for three local language models.

**Provisional primary model:** phi3:mini

**Fallback model:** gemma2:9b

The primary selection prioritizes balanced answer quality, inference speed, and measured hardware efficiency. The selection remains provisional until validation in the complete LocalMind document-search and retrieval-augmented generation pipeline.

## 2. Evaluation Coverage

| Evaluation | Records |
|---|---:|
| Objective decisions | 306 |
| Human-reviewed objective decisions | 132 |
| Remaining automated objective decisions | 174 |
| Academic and reasoning human reviews | 144 |
| Hardware measurements | 6 |

Hybrid objective accuracy: **91.50%**.

The objective result is hybrid: human-reviewed decisions are combined with automated decisions. It is not fully human-verified accuracy.

## 3. Objective Accuracy

| Model | Correct | Total | Hybrid accuracy |
|---|---:|---:|---:|
| gemma2:9b | 98 | 102 | 96.08% |
| mistral:7b | 88 | 102 | 86.27% |
| phi3:mini | 94 | 102 | 92.16% |

## 4. Human-Reviewed Quality

| Model | Academic | Reasoning | Equal-domain average |
|---|---:|---:|---:|
| gemma2:9b | 95.60 | 91.94 | 93.77 |
| mistral:7b | 98.90 | 71.11 | 85.01 |
| phi3:mini | 90.07 | 90.56 | 90.31 |

Academic and reasoning scores are based on human-verified review records. The equal-domain average is descriptive and does not represent a statistically validated universal model score.

## 5. Hardware Performance

| Model | Cold throughput | Warm throughput | Cold TTFT | Warm TTFT |
|---|---:|---:|---:|---:|
| gemma2:9b | 27.19 tok/s | 28.41 tok/s | 6305.14 ms | 505.45 ms |
| mistral:7b | 44.98 tok/s | 51.57 tok/s | 6145.88 ms | 396.48 ms |
| phi3:mini | 84.48 tok/s | 88.15 tok/s | 4951.49 ms | 384.16 ms |

## 6. Resource Measurements

| Model | Cold runner RAM peak | Cold system GPU VRAM peak |
|---|---:|---:|
| gemma2:9b | 1894.11 MB | 6338.62 MB |
| mistral:7b | 511.07 MB | 5066.62 MB |
| phi3:mini | 477.24 MB | 3966.62 MB |

Runner RAM refers to the monitored inference process. GPU VRAM measurements are system-wide, not process-specific.

## 7. Final Model Selection

### Primary: Phi-3 Mini

- Model: `phi3:mini`
- Objective accuracy: 92.16%
- Academic score: 90.07/100
- Reasoning score: 90.56/100
- Warm throughput: 88.15 tok/s
- Peak runner RAM: 583.76 MB

Phi-3 Mini is provisionally selected as the default generation model because it offers the strongest measured speed and resource-efficiency profile while maintaining competitive quality.

### Fallback: Gemma 2 9B

- Model: `gemma2:9b`
- Objective accuracy: 96.08%
- Academic score: 95.60/100
- Reasoning score: 91.94/100
- Warm throughput: 28.41 tok/s

Gemma 2 9B is retained as a higher-quality alternative for tasks where accuracy and reasoning are more important than response speed.

### Mistral 7B

Mistral remains part of the evaluated model set. Its academic score was the highest, but its lower objective accuracy and reasoning score make it less suitable as the default balanced model in this experiment.

## 8. Limitations

- Objective accuracy is hybrid, with 174 automated decisions remaining.
- The additional 45-record audit is a sample, not a complete manual review.
- Hardware measurements contain one cold and one warm run per model.
- GPU measurements are system-wide.
- Hardware results are descriptive and preliminary.
- Generation throughput does not measure retrieval performance.
- The complete RAG pipeline has not yet been benchmarked.
- Model routing and fallback behavior have not yet been implemented.

## 9. Phase 4 Conclusion

The three candidate models have been evaluated across objective accuracy, academic understanding, reasoning and hardware performance.

**Provisional selection: Phi-3 Mini as primary, Gemma 2 9B as fallback.**

This decision is based on the current benchmark and must be validated against actual local document-search workloads before production use.

## 10. Next Phase

Phase 5 will develop the LocalMind offline assistant, including:

1. Local document ingestion and parsing.
2. Embedding model evaluation.
3. Vector indexing and semantic retrieval.
4. Optional reranking.
5. Grounded answer generation.
6. Source citation and retrieval evaluation.
7. End-to-end latency and hardware benchmarking.

---

*LocalMind ? Private AI. Local Intelligence. Measurable Performance.*
