import json
import time
import threading
import urllib.request
import psutil
from datetime import datetime
from pathlib import Path

try:
    import pynvml
    pynvml.nvmlInit()
    GPU_AVAILABLE = True
    GPU_HANDLE = pynvml.nvmlDeviceGetHandleByIndex(0)
except Exception:
    GPU_AVAILABLE = False
    GPU_HANDLE = None


ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "results" / "phase3_hardware"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

API_URL = "http://127.0.0.1:11434/api/generate"
SAMPLE_INTERVAL = 0.2

stop_event = threading.Event()
samples = []


def get_gpu_stats():
    if not GPU_AVAILABLE:
        return None

    try:
        memory = pynvml.nvmlDeviceGetMemoryInfo(GPU_HANDLE)
        utilization = pynvml.nvmlDeviceGetUtilizationRates(GPU_HANDLE)

        return {
            "vram_used_mb": round(memory.used / 1024**2, 2),
            "gpu_utilization_percent": utilization.gpu
        }
    except Exception:
        return None


def monitor_resources():
    global samples

    tracked_processes = {}
    next_sample = time.monotonic()

    while not stop_event.is_set():

        sample_start = time.monotonic()

        # Discover inference processes and retain their handles.
        try:
            for proc in psutil.process_iter(["pid", "name"]):
                try:
                    name = (proc.info["name"] or "").lower()

                    if "llama-server" in name:
                        pid = proc.info["pid"]

                        if pid not in tracked_processes:
                            process = psutil.Process(pid)

                            # Prime CPU measurement.
                            process.cpu_percent(interval=None)

                            tracked_processes[pid] = process

                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue

        except Exception:
            pass

        runner_ram = 0
        runner_cpu = 0
        runner_count = 0

        for pid, process in list(tracked_processes.items()):
            try:
                if not process.is_running():
                    tracked_processes.pop(pid, None)
                    continue

                runner_ram += process.memory_info().rss
                runner_cpu += process.cpu_percent(interval=None)
                runner_count += 1

            except (psutil.NoSuchProcess, psutil.AccessDenied):
                tracked_processes.pop(pid, None)

        gpu = get_gpu_stats()

        samples.append({
            "timestamp": datetime.now().isoformat(),
            "elapsed_seconds": round(
                time.monotonic() - next_sample_origin, 3
            ),
            "runner_count": runner_count,
            "runner_ram_mb": round(runner_ram / 1024**2, 2),
            "runner_cpu_percent": round(runner_cpu, 2),
            "gpu": gpu
        })

        next_sample += SAMPLE_INTERVAL
        remaining = next_sample - time.monotonic()

        if remaining > 0:
            stop_event.wait(remaining)
        else:
            # Do not generate a burst of catch-up samples.
            next_sample = time.monotonic()


next_sample_origin = time.monotonic()


def run_benchmark(model):

    global samples, next_sample_origin

    samples = []
    stop_event.clear()

    print(f"\nStarting Phase 3 test: {model}")

    baseline_gpu = get_gpu_stats()

    next_sample_origin = time.monotonic()

    monitor = threading.Thread(
        target=monitor_resources,
        daemon=True
    )

    monitor.start()

    prompt = (
        "Explain supervised and unsupervised machine learning "
        "with examples. Give a clear academic explanation."
    )

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": True,
        "keep_alive": "5m",
        "options": {
            "temperature": 0.2,
            "num_ctx": 4096,
            "num_predict": 256
        }
    }

    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    start = time.perf_counter()
    first_token_time = None
    response_text = ""
    final_data = {}

    try:
        with urllib.request.urlopen(
            request,
            timeout=600
        ) as response:

            for line in response:
                if not line.strip():
                    continue

                data = json.loads(line.decode("utf-8"))

                token = data.get("response", "")

                if token:
                    if first_token_time is None:
                        first_token_time = time.perf_counter()

                    response_text += token

                if data.get("done"):
                    final_data = data

    except Exception as exc:
        stop_event.set()
        monitor.join(timeout=5)
        raise RuntimeError(
            f"Ollama inference failed: {exc}"
        ) from exc

    end = time.perf_counter()

    stop_event.set()
    monitor.join(timeout=5)

    if monitor.is_alive():
        raise RuntimeError(
            "Resource monitor did not stop cleanly."
        )

    wall_seconds = end - start

    eval_count = final_data.get("eval_count", 0)
    eval_duration = final_data.get("eval_duration", 0)

    throughput = (
        eval_count / (eval_duration / 1e9)
        if eval_duration else None
    )

    first_token_ms = (
        (first_token_time - start) * 1000
        if first_token_time else None
    )

    runner_ram_values = [
        s["runner_ram_mb"]
        for s in samples
        if s["runner_count"] > 0
    ]

    runner_cpu_values = [
        s["runner_cpu_percent"]
        for s in samples
        if s["runner_count"] > 0
    ]

    gpu_values = [
        s["gpu"]
        for s in samples
        if s["gpu"] is not None
    ]

    vram_values = [
        x["vram_used_mb"] for x in gpu_values
    ]

    gpu_util_values = [
        x["gpu_utilization_percent"]
        for x in gpu_values
    ]

    result = {
        "timestamp": datetime.now().isoformat(),
        "model": model,
        "configuration": payload["options"],

        "inference": {
            "wall_time_seconds": round(wall_seconds, 3),
            "time_to_first_token_ms": (
                round(first_token_ms, 2)
                if first_token_ms is not None else None
            ),
            "generated_tokens": eval_count,
            "tokens_per_second": (
                round(throughput, 2)
                if throughput is not None else None
            ),
            "ollama_total_duration_ms": round(
                final_data.get("total_duration", 0) / 1e6, 2
            ),
            "model_load_duration_ms": round(
                final_data.get("load_duration", 0) / 1e6, 2
            ),
            "evaluation_duration_ms": round(
                eval_duration / 1e6, 2
            )
        },

        "process_resources": {
            "measurement_scope": "llama-server_process",
            "runner_process_count": max(
                [s["runner_count"] for s in samples],
                default=0
            ),
            "runner_ram_peak_mb": (
                max(runner_ram_values)
                if runner_ram_values else None
            ),
            "runner_ram_average_mb": (
                round(sum(runner_ram_values) / len(runner_ram_values), 2)
                if runner_ram_values else None
            ),
            "runner_cpu_peak_percent": (
                max(runner_cpu_values)
                if runner_cpu_values else None
            ),
            "runner_cpu_average_percent": (
                round(
                    sum(runner_cpu_values) / len(runner_cpu_values), 2
                )
                if runner_cpu_values else None
            )
        },

        "gpu_resources": {
            "measurement_scope": "system_wide",
            "baseline_vram_mb": (
                baseline_gpu["vram_used_mb"]
                if baseline_gpu else None
            ),
            "peak_vram_mb": (
                max(vram_values) if vram_values else None
            ),
            "peak_vram_increase_mb": (
                max(vram_values) - baseline_gpu["vram_used_mb"]
                if vram_values and baseline_gpu else None
            ),
            "peak_gpu_utilization_percent": (
                max(gpu_util_values)
                if gpu_util_values else None
            ),
            "average_gpu_utilization_percent": (
                round(
                    sum(gpu_util_values) / len(gpu_util_values), 2
                )
                if gpu_util_values else None
            )
        },

        "monitoring": {
            "sample_interval_seconds": SAMPLE_INTERVAL,
            "sample_count": len(samples),
            "gpu_monitor_available": GPU_AVAILABLE,
            "resource_samples": samples
        },

        "response_preview": response_text[:500]
    }

    filename = (
        f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_"
        f"{model.replace(':', '_')}_phase3.json"
    )

    output_path = OUTPUT_DIR / filename

    output_path.write_text(
        json.dumps(result, indent=4),
        encoding="utf-8"
    )

    print("\n========== PHASE 3 RESULTS ==========")
    print(json.dumps(result, indent=4))
    print(f"\nSaved: {output_path}")

    return result


if __name__ == "__main__":
    run_benchmark("mistral:7b")

