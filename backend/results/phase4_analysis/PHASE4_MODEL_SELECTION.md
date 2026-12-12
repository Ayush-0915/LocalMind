# LocalMind ? Phase 4.4 Model Selection

## Selected primary model: Phi-3 Mini

Phi-3 Mini (3.8B, Q4_0) is selected as the provisional primary model
for LocalMind based on its balanced quality, inference speed and
measured hardware efficiency.

## Fallback model: Gemma 2 9B

Gemma 2 9B (9.2B, Q4_0) is retained as the higher-quality fallback
for workloads where answer quality and reasoning take priority.

## Selection comparison

| Metric | Phi-3 Mini | Gemma 2 9B |
|---|---:|---:|
| Objective accuracy | 92.16% | 96.08% |
| Academic score | 90.07 | 95.60 |
| Reasoning score | 90.56 | 91.94 |
| Equal-domain average | 90.31 | 93.77 |
| Warm throughput | 88.15 tok/s | 28.41 tok/s |
| Cold throughput | 84.48 tok/s | 27.19 tok/s |
| Peak runner RAM | 583.76 MB | 1,992.47 MB |
| Cold system-wide GPU peak | 3,966.62 MB | 6,338.62 MB |

## Decision rationale

Phi-3 Mini provides approximately 3.1 times the warm generation
throughput of Gemma 2 9B while maintaining competitive academic and
reasoning performance.

Its lower measured resource footprint provides more hardware headroom
for local document processing and retrieval services.

## Important limitations

- Objective accuracy is a hybrid result, not fully human-verified.
- Hardware measurements consist of one cold and one warm run per model.
- GPU VRAM measurements are system-wide, not model-specific.
- Complete retrieval-augmented generation performance has not yet
  been evaluated.
- This selection is provisional until end-to-end LocalMind testing.

## Next steps

1. Evaluate local embedding models.
2. Benchmark document retrieval quality.
3. Test grounded answer generation.
4. Measure end-to-end latency and resource usage.
5. Validate the primary/fallback strategy.

---
LocalMind ? Private AI. Local Intelligence. Measurable Performance.
