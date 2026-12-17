import json
import math
import platform
import statistics
import sys
import time
from pathlib import Path

import rdflib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.engine import evaluate


SCENARIOS = {
    "simple": {
        "conditions": ["CKD", "T2DM"],
        "drugs": ["Metformin"],
        "egfr": 22,
        "alt": 25,
    },
    "multi_rule": {
        "conditions": ["CKD", "HTN", "RA"],
        "drugs": ["Lisinopril", "Hydrochlorothiazide", "Ibuprofen"],
        "egfr": 42,
        "alt": 25,
    },
    "large": {
        "conditions": ["CKD", "PUD"],
        "drugs": ["Ibuprofen", "Meloxicam", "Lisinopril", "Hydrochlorothiazide"],
        "egfr": 20,
        "alt": 25,
    },
}


def measure(payload: dict, repetitions: int) -> dict[str, float]:
    for _ in range(5):
        evaluate(**payload)

    samples = []
    for _ in range(repetitions):
        started = time.perf_counter()
        evaluate(**payload)
        samples.append((time.perf_counter() - started) * 1000)

    ordered = sorted(samples)
    p95_index = max(0, math.ceil(0.95 * len(ordered)) - 1)
    return {
        "median_ms": round(statistics.median(ordered), 3),
        "p95_ms": round(ordered[p95_index], 3),
        "min_ms": round(ordered[0], 3),
        "max_ms": round(ordered[-1], 3),
    }


def main() -> None:
    result = {
        "spec": {
            "os": platform.platform(),
            "cpu": platform.processor() or "unknown",
            "cpu_count": __import__("os").cpu_count(),
            "python": sys.version.split()[0],
            "rdflib": rdflib.__version__,
        },
        "repetitions": 50,
        "scenarios": {
            name: measure(payload, 50)
            for name, payload in SCENARIOS.items()
        },
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
