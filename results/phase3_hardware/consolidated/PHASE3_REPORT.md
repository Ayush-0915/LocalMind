# LocalMind Phase 3: Hardware Benchmark Report

Generated: 2026-12-12T15:38:45.074890

## 1. Benchmark methodology

- Models: Gemma 2 9B, Mistral 7B, Phi-3 Mini.
- Conditions: one cold-start run and one warm run per model.
- Temperature: 0.2.
- Context length: 4096 tokens.
- Maximum generated tokens: 256.
- Monitoring interval: 200 ms.
- Cold runs were performed after unloading the previous model.
- Warm runs were performed with the model still loaded.

## 2. Inference performance

| Model | Condition | TTFT (ms) | tok/s | Wall time (s) | Load (ms) |
|---|---|---:|---:|---:|---:|
| gemma2:9b | cold | 6305.14 | 27.19 | 15.724 | 6031.48 |
| gemma2:9b | warm | 505.45 | 28.41 | 9.522 | 22.77 |
| mistral:7b | cold | 6145.88 | 44.98 | 11.833 | 6011.17 |
| mistral:7b | warm | 396.48 | 51.57 | 5.364 | 24.60 |
| phi3:mini | cold | 4951.49 | 84.48 | 7.984 | 4845.47 |
| phi3:mini | warm | 384.16 | 88.15 | 3.293 | 21.76 |

## 3. Resource utilization

| Model | Condition | Runner RAM peak (MB) | CPU peak (%) | GPU VRAM peak (MB) | GPU peak (%) |
|---|---|---:|---:|---:|---:|
| gemma2:9b | cold | 1894.11 | 1738.00 | 6338.62 | 77.00 |
| gemma2:9b | warm | 1992.47 | 1744.20 | 6338.62 | 65.00 |
| mistral:7b | cold | 511.07 | 146.20 | 5066.62 | 98.00 |
| mistral:7b | warm | 546.20 | 115.50 | 5066.62 | 98.00 |
| phi3:mini | cold | 477.24 | 130.80 | 3966.62 | 97.00 |
| phi3:mini | warm | 583.76 | 115.50 | 3966.62 | 97.00 |

## 4. Warm versus cold comparison

| Model | TTFT improvement (%) | Throughput change (%) | Wall-time reduction (%) |
|---|---:|---:|---:|
| gemma2:9b | 91.98 | +4.49 | 39.44 |
| mistral:7b | 93.55 | +14.65 | 54.67 |
| phi3:mini | 92.24 | +4.34 | 58.76 |

## 5. Interpretation and limitations

- These are individual cold and warm measurements, not repeated-trial averages.
- Results should be treated as preliminary hardware observations.
- GPU VRAM and GPU utilization are system-wide measurements, not model-specific.
- Runner RAM and CPU refer to the llama-server process.
- Cold-start latency includes model initialization and prompt processing.
- WDDM process-level GPU memory attribution is not available in these measurements.
- The older initial Gemma monitoring result was excluded.
- Hardware performance alone does not establish answer quality or RAG retrieval quality.

## 6. Model selection

Final LocalMind model selection must combine these hardware results with the Phase 1 and Phase 2 academic-quality evaluation and a separate RAG evaluation.

## 7. Source files

- `20261212_153238_gemma2_9b_phase3.json`
- `20261212_153322_gemma2_9b_phase3.json`
- `20261212_153441_mistral_7b_phase3.json`
- `20261212_153544_mistral_7b_phase3.json`
- `20261212_153632_phi3_mini_phase3.json`
- `20261212_153704_phi3_mini_phase3.json`
