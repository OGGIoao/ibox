"""Bounded synthetic CPU training for a labelled concurrency check, not GPU training.

Requires an already installed NumPy. Does not install packages, read user data,
or change the application's runtime dependencies.
"""
import argparse
import json
import os
from pathlib import Path
import time

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[name] = "2"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, default=45)
    parser.add_argument("--ready", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if not 1 <= args.seconds <= 180:
        parser.error("duration must be 1 to 180 seconds")
    if args.ready.exists() or args.report.exists():
        parser.error("choose new ready/report paths; existing files are not overwritten")
    import numpy as np
    rng = np.random.default_rng(20261125)
    x = rng.normal(size=(4096, 256)).astype(np.float32)
    target = (x @ rng.normal(size=(256, 32)).astype(np.float32))
    weights = np.zeros((256, 32), dtype=np.float32)
    initial_loss = float(np.mean(target ** 2))
    args.ready.parent.mkdir(parents=True, exist_ok=True)
    args.ready.write_text("synthetic CPU training ready; two requested BLAS threads", encoding="utf-8")
    start = time.perf_counter()
    steps = 0
    while time.perf_counter() - start < args.seconds:
        residual = x @ weights - target
        weights -= .02 * (x.T @ residual) / len(x)
        steps += 1
    report = {"kind": "synthetic_numpy_cpu_linear_regression", "seed": 20261125,
              "requested_blas_threads": 2, "steps": steps,
              "elapsed_seconds": time.perf_counter() - start,
              "initial_mse": initial_loss,
              "final_mse": float(np.mean((x @ weights - target) ** 2)),
              "not_covered": "GPU deep-learning training and GPU memory contention"}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
