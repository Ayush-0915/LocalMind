
import argparse
import json
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import httpx
import psutil
import pynvml


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

OLLAMA_URL = "http://localhost:11434/api/generate"

MODELS = [
    "gemma2:9b",
    "phi3:mini",
    "mistral:7b",
]

OPTIONS = {
    "temperature": 0.2,
    "num_predict": 512,
    "num_ctx": 4096,
}

SYSTEM_PROMPT = (
    "You are an accurate academic assistant. "
    "Answer the question directly and correctly. "
    "Explain your reasoning when necessary. "
    "Do not invent facts."
)

DATASET_PATH = (
    Path(__file__).resolve().parents[1]
    / "datasets"
    / "academic_benchmark.json"
)

RESULTS_DIR = (
    Path(__file__).resolve().parents[1]
    / "results"
    / "multi_model"
)


# --------------------------------------------------
# RESOURCE MONITOR
# --------------------------------------------------

class ResourceMonitor:

    def __init__(self, interval=0.1):
        self.interval = interval
        self.running = False
        self.thread = None

        self.ram_samples = []
        self.vram_samples = []

        self.gpu_available = False
        self.gpu_handle = None

    def start(self):
        self.ram_samples = []
        self.vram_samples = []

        try:
            pynvml.nvmlInit()
            self.gpu_handle = pynvml.nvmlDeviceGetHandleByIndex(0)
            self.gpu_available = True
        except Exception as exc:
            self.gpu_available = False
            print(f"GPU monitoring unavailable: {exc}")

        # Record initial resource usage.
        self.baseline_ram = (
            psutil.virtual_memory().used / (1024 ** 2)
        )

        self.baseline_vram = 0

        if self.gpu_available:
            memory = pynvml.nvmlDeviceGetMemoryInfo(
                self.gpu_handle
            )
            self.baseline_vram = memory.used / (1024 ** 2)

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
                    psutil.virtual_memory().used / (1024 ** 2)
                )
                self.ram_samples.append(ram_mb)

                if self.gpu_available:
                    memory = pynvml.nvmlDeviceGetMemoryInfo(
                        self.gpu_handle
                    )
                    self.vram_samples.append(
                        memory.used / (1024 ** 2)
                    )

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
        peak_ram = max(
            self.ram_samples,
            default=self.baseline_ram
        )

        peak_vram = max(
            self.vram_samples,
            default=self.baseline_vram
        )

        return {
            "system_ram_baseline_mb": round(
                self.baseline_ram, 2
            ),
            "system_ram_peak_mb": round(
                peak_ram, 2
            ),
            "system_ram_peak_delta_mb": round(
                max(0, peak_ram - self.baseline_ram), 2
            ),
            "gpu_vram_baseline_mb": round(
                self.baseline_vram, 2
            ),
            "gpu_vram_peak_mb": round(
                peak_vram, 2
            ),
            "gpu_vram_peak_delta_mb": round(
                max(0, peak_vram - self.baseline_vram), 2
            ),
            "gpu_monitoring_available": self.gpu_available,
            "resource_sample_count": len(self.ram_samples),
        }


# --------------------------------------------------
# DATASET
# --------------------------------------------------

def load_dataset():
    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        dataset = json.load(file)

    questions = dataset["questions"]

    if len(questions) != dataset["total_questions"]:
        raise ValueError("Dataset question count mismatch.")

    ids = [q["id"] for q in questions]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate question IDs detected.")

    return questions


# --------------------------------------------------
# SINGLE INFERENCE
# --------------------------------------------------

def run_question(model, question, repetition):

    monitor = ResourceMonitor()

    prompt = (
        f"{SYSTEM_PROMPT}\n\n"
        f"Category: {question['category']}\n"
        f"Question: {question['question']}\n\n"
        "Answer:"
    )

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": True,
        "keep_alive": "5m",
        "options": OPTIONS,
    }

    generated_text = ""
    metadata = {}

    first_token_time = None
    start_time = time.perf_counter()

    monitor.start()

    error = None

    try:
        with httpx.stream(
            "POST",
            OLLAMA_URL,
            json=payload,
            timeout=300.0,
        ) as response:

            response.raise_for_status()

            for line in response.iter_lines():

                if not line:
                    continue

                chunk = json.loads(line)

                token_text = chunk.get("response", "")

                if token_text:

                    if first_token_time is None:
                        first_token_time = time.perf_counter()

                    generated_text += token_text

                if chunk.get("done"):
                    metadata = chunk

    except Exception as exc:
        error = str(exc)

    total_latency = time.perf_counter() - start_time

    monitor.stop()

    ttft_ms = None

    if first_token_time is not None:
        ttft_ms = round(
            (first_token_time - start_time) * 1000, 2
        )

    eval_count = metadata.get("eval_count", 0)
    eval_duration = metadata.get("eval_duration", 0)

    tokens_per_second = 0

    if eval_duration:
        tokens_per_second = (
            eval_count / (eval_duration / 1_000_000_000)
        )

    return {
        "model": model,
        "question_id": question["id"],
        "category": question["category"],
        "repetition": repetition,
        "question": question["question"],
        "reference_answer": question["reference_answer"],
        "response": generated_text,
        "error": error,
        "success": error is None and bool(generated_text.strip()),
        "metrics": {
            "ttft_ms": ttft_ms,
            "total_latency_seconds": round(
                total_latency, 3
            ),
            "generated_tokens": eval_count,
            "prompt_tokens": metadata.get(
                "prompt_eval_count", 0
            ),
            "tokens_per_second": round(
                tokens_per_second, 2
            ),
            "model_load_duration_ms": round(
                metadata.get("load_duration", 0) / 1_000_000,
                2
            ),
            "ollama_total_duration_ms": round(
                metadata.get("total_duration", 0) / 1_000_000,
                2
            ),
            **monitor.results(),
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# --------------------------------------------------
# BENCHMARK ENGINE
# --------------------------------------------------

def run_benchmark(limit=None, repetitions=1, start_repetition=1):

    questions = load_dataset()

    if limit:
        questions = questions[:limit]

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    run_id = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S"
    ) + "_" + uuid.uuid4().hex[:6]

    output_file = RESULTS_DIR / f"{run_id}_results.jsonl"

    total_runs = len(MODELS) * len(questions) * repetitions
    completed = 0

    print("\n========== LOCALMIND BENCHMARK ==========")
    print(f"Run ID: {run_id}")
    print(f"Models: {len(MODELS)}")
    print(f"Questions per model: {len(questions)}")
    print(f"Repetitions: {repetitions}")
    print(f"Total inference requests: {total_runs}")
    print("=========================================\n")

    with open(output_file, "w", encoding="utf-8") as output:

        for model in MODELS:

            print(f"\nStarting model: {model}")
            model_success = 0

            for repetition in range(start_repetition, start_repetition + repetitions):

                print(
                    f"\nRepetition {repetition}/{repetitions}"
                )

                for question in questions:

                    completed += 1

                    print(
                        f"\n[{completed}/{total_runs}] "
                        f"{model} | {question['id']}"
                    )

                    result = run_question(
                        model,
                        question,
                        repetition
                    )

                    output.write(
                        json.dumps(
                            result,
                            ensure_ascii=False
                        ) + "\n"
                    )

                    output.flush()

                    if result["success"]:
                        model_success += 1

                        metrics = result["metrics"]

                        print(
                            f"Success | "
                            f"TTFT: {metrics['ttft_ms']} ms | "
                            f"Speed: {metrics['tokens_per_second']} "
                            f"tokens/sec"
                        )
                    else:
                        print(
                            f"FAILED: {result['error']}"
                        )

            print(
                f"\nCompleted {model}: "
                f"{model_success} successful requests"
            )

            # Release the model before loading the next one.
            import subprocess

            try:
                subprocess.run(
                    ["ollama", "stop", model],
                    capture_output=True,
                    text=True,
                    timeout=30,
                    check=False,
                )
            except Exception as exc:
                print(f"Model unload warning: {exc}")

    print("\n========== BENCHMARK FINISHED ==========")
    print(f"Successful output file: {output_file}")
    print(f"Total requests attempted: {total_runs}")


# --------------------------------------------------
# COMMAND LINE
# --------------------------------------------------

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="LocalMind multi-model benchmark"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit questions for a test run"
    )

    parser.add_argument(
        "--repetitions",
        type=int,
        default=1,
        help="Number of repetitions per question"
    )

    parser.add_argument(
        "--start-repetition",
        type=int,
        default=1,
        help="Starting repetition number"
    )

    args = parser.parse_args()

    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be at least 1")

    if args.repetitions < 1:
        parser.error("--repetitions must be at least 1")

    if args.start_repetition < 1:
        parser.error("--start-repetition must be at least 1")

    run_benchmark(
        limit=args.limit,
        repetitions=args.repetitions,
        start_repetition=args.start_repetition
    )
