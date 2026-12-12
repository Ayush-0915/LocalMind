
import json
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
import psutil
import pynvml


MODEL = "mistral:7b"
OLLAMA_URL = "http://localhost:11434/api/generate"

PROMPT = """
Explain the difference between supervised and unsupervised
machine learning. Give one practical example of each.
"""

OPTIONS = {
    "temperature": 0.2,
    "num_predict": 512,
    "num_ctx": 4096,
}


class ResourceMonitor:
    def __init__(self, interval=0.1):
        self.interval = interval
        self.running = False
        self.thread = None
        self.process = psutil.Process()

        self.ram_samples = []
        self.vram_samples = []
        self.gpu_available = False
        self.gpu_handle = None

    def start(self):
        try:
            pynvml.nvmlInit()
            self.gpu_handle = pynvml.nvmlDeviceGetHandleByIndex(0)
            self.gpu_available = True
        except Exception as exc:
            print(f"GPU monitoring unavailable: {exc}")

        self.running = True
        self.thread = threading.Thread(
            target=self._sample,
            daemon=True
        )
        self.thread.start()

    def _sample(self):
        while self.running:
            try:
                ram_mb = (
                    self.process.memory_info().rss / (1024 ** 2)
                )
                self.ram_samples.append(ram_mb)

                if self.gpu_available:
                    memory = pynvml.nvmlDeviceGetMemoryInfo(
                        self.gpu_handle
                    )
                    vram_mb = memory.used / (1024 ** 2)
                    self.vram_samples.append(vram_mb)

            except Exception:
                pass

            time.sleep(self.interval)

    def stop(self):
        self.running = False

        if self.thread:
            self.thread.join(timeout=2)

        if self.gpu_available:
            try:
                pynvml.nvmlShutdown()
            except Exception:
                pass

    def results(self):
        return {
            "process_ram_peak_mb": round(
                max(self.ram_samples, default=0), 2
            ),
            "process_ram_average_mb": round(
                sum(self.ram_samples) / len(self.ram_samples), 2
            ) if self.ram_samples else 0,
            "gpu_vram_peak_mb": round(
                max(self.vram_samples, default=0), 2
            ),
            "gpu_vram_average_mb": round(
                sum(self.vram_samples) / len(self.vram_samples), 2
            ) if self.vram_samples else 0,
            "gpu_monitoring_available": self.gpu_available,
            "resource_sample_count": len(self.ram_samples),
        }


def run_benchmark():
    monitor = ResourceMonitor()
    monitor.start()

    start_time = time.perf_counter()
    first_token_time = None
    generated_text = ""
    final_metadata = {}

    payload = {
        "model": MODEL,
        "prompt": PROMPT,
        "stream": True,
        "keep_alive": "5m",
        "options": OPTIONS,
    }

    print(f"\nBenchmarking model: {MODEL}")
    print("Generating response...\n")

    try:
        with httpx.stream(
            "POST",
            OLLAMA_URL,
            json=payload,
            timeout=None,
        ) as response:

            response.raise_for_status()

            for line in response.iter_lines():
                if not line:
                    continue

                chunk = json.loads(line)

                text = chunk.get("response", "")

                if text:
                    if first_token_time is None:
                        first_token_time = time.perf_counter()

                    generated_text += text
                    print(text, end="", flush=True)

                if chunk.get("done"):
                    final_metadata = chunk
    finally:
        total_elapsed = time.perf_counter() - start_time
        monitor.stop()

    ttft_ms = (
        (first_token_time - start_time) * 1000
        if first_token_time else None
    )

    eval_count = final_metadata.get("eval_count", 0)
    eval_duration = final_metadata.get("eval_duration", 0)

    tokens_per_second = (
        eval_count / (eval_duration / 1_000_000_000)
        if eval_duration else 0
    )

    result = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": MODEL,
        "prompt": PROMPT.strip(),
        "settings": OPTIONS,
        "response": generated_text,
        "metrics": {
            "ttft_ms": round(ttft_ms, 2) if ttft_ms else None,
            "total_latency_seconds": round(total_elapsed, 3),
            "generated_tokens": eval_count,
            "prompt_tokens": final_metadata.get(
                "prompt_eval_count", 0
            ),
            "tokens_per_second": round(tokens_per_second, 2),
            "ollama_total_duration_ms": round(
                final_metadata.get("total_duration", 0) / 1_000_000
            , 2),
            "model_load_duration_ms": round(
                final_metadata.get("load_duration", 0) / 1_000_000
            , 2),
            **monitor.results(),
        },
    }

    output_dir = Path(__file__).resolve().parents[1] / "results"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "mistral_7b_warm_512.json"
    output_file.write_text(
        json.dumps(result, indent=4, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\n\n========== BENCHMARK RESULTS ==========")
    print(json.dumps(result["metrics"], indent=4))
    print(f"\nSaved results to: {output_file}")


if __name__ == "__main__":
    run_benchmark()
