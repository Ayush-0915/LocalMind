# LocalMind ? Phase 4 Unified Model Comparison

Generated: 2026-12-12T10:17:54.740993+00:00

## 1. Objective accuracy

| Model | Correct | Total | Hybrid accuracy |
|---|---:|---:|---:|
| gemma2:9b | 98 | 102 | 96.08% |
| mistral:7b | 88 | 102 | 86.27% |
| phi3:mini | 94 | 102 | 92.16% |

## 2. Human-reviewed quality

| Model | Academic | Reasoning | Equal-domain average |
|---|---:|---:|---:|
| gemma2:9b | 95.60 | 91.94 | 93.77 |
| mistral:7b | 98.90 | 71.11 | 85.01 |
| phi3:mini | 90.07 | 90.56 | 90.31 |

## 3. Hardware performance

| Model | Cold tok/s | Warm tok/s | Cold TTFT ms | Warm TTFT ms |
|---|---:|---:|---:|---:|
| gemma2:9b | 27.19 | 28.41 | 6305.14 | 505.45 |
| mistral:7b | 44.98 | 51.57 | 6145.88 | 396.48 |
| phi3:mini | 84.48 | 88.15 | 4951.49 | 384.16 |

## 4. Resource measurements

| Model | Cold runner RAM peak MB | Cold system GPU VRAM peak MB |
|---|---:|---:|
| gemma2:9b | 1894.11 | 6338.62 |
| mistral:7b | 511.07 | 5066.62 |
| phi3:mini | 477.24 | 3966.62 |

## 5. Independent leaders

| Metric | Leading model | Measured value |
|---|---|---:|
| Objective Accuracy | gemma2:9b | 96.08 |
| Academic Score | mistral:7b | 98.9 |
| Reasoning Score | gemma2:9b | 91.9444 |
| Equal Domain Quality | gemma2:9b | 93.7722 |
| Warm Throughput | phi3:mini | 88.15 |
| Cold Throughput | phi3:mini | 84.48 |
| Warm Ttft | phi3:mini | 384.16 |
| Cold Ttft | phi3:mini | 4951.49 |
| Cold Runner Ram Peak | phi3:mini | 477.24 |
| Cold Gpu System Peak Vram | phi3:mini | 3966.62 |

## 6. Audit coverage

- Objective decisions: 306
- Correct: 280
- Incorrect: 26
- Hybrid objective accuracy: 91.50%
- Previously human-reviewed objective decisions: 87
- Additional human sample audit: 45
- Total human-reviewed objective decisions: 132
- Remaining automated objective decisions: 174
- Academic and reasoning human-reviewed responses: 144

## 7. Methodology and limitations

- Objective accuracy is a hybrid result, not fully human-verified accuracy.
- The 45 additional human-reviewed records were sampled; the remaining 174 objective decisions retain automated results.
- Academic and reasoning scores are based on human-verified scores.
- Hardware results contain one cold and one warm run per model.
- Hardware throughput and latency results are preliminary descriptive measurements.
- GPU VRAM and GPU utilization are system-wide measurements, not model-specific process measurements.
- Warm GPU VRAM increase of zero means the model was already loaded at baseline; it does not mean zero model memory consumption.
- Runner RAM measurements refer to llama-server processes.
- CPU utilization can exceed 100% because multi-core utilization is summed.
- Generation throughput is not equivalent to document retrieval or RAG performance.
- No arbitrary overall weighted winner is declared.

## 8. Interpretation

Gemma 2 9B leads hybrid objective accuracy and reasoning quality.
Mistral 7B leads the manually reviewed academic domain.
Phi-3 Mini leads measured cold and warm generation throughput and has the lowest recorded cold system-wide GPU VRAM peak.

These results describe different model strengths. Final model selection requires task-specific priorities and further evaluation of the complete LocalMind offline search and question-answering pipeline.

---

*LocalMind ? Private AI. Local Intelligence. Measurable Performance.*
