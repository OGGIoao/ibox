"""Run the current search code against labelled pilot inputs, without executing cards.

Uses only the standard library. Local-model and training runs require a prepared
Ollama service and a separately started, described training workload.
"""
import argparse
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ibox import cards, search, semantic  # noqa: E402


def snapshot():
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,memory.used,utilization.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5,
        )
        return result.stdout.strip() if result.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("lexical", "semantic", "offline"), required=True)
    parser.add_argument("--phase", choices=("idle", "training", "service-offline"), required=True)
    parser.add_argument("--model", default="bge-m3:567m")
    parser.add_argument("--base", default="http://127.0.0.1:11434")
    parser.add_argument("--workload", default="")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if urlparse(args.base).hostname not in ("localhost", "127.0.0.1", "::1"):
        parser.error("this local evaluation does not send inputs to cloud endpoints")
    if args.phase == "training" and not args.workload:
        parser.error("describe a separately started training workload with --workload")
    if (args.mode == "offline") != (args.phase == "service-offline"):
        parser.error("offline mode and service-offline phase must be used together")
    if args.output.exists():
        parser.error("choose a new output file; existing reports are not overwritten")

    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    os.environ["IBOX_HOME"] = str(output.parent / "isolated-state")
    semantic.BASE = args.base.rstrip("/")
    semantic._cache.clear()
    dataset_path = Path(__file__).with_name("plain-language-pilot.json")
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    library = []
    for path in sorted(cards.BUILTIN_DIR.glob("*.md")):
        library.extend(cards.parse(path.read_text(encoding="utf-8"), source=path.name))
    known_ids = {card.id for card in library}
    cases = []
    for task_id, phrases in dataset["groups"].items():
        cases.extend({"kind": "route", "query": q, "expected": [task_id]} for q in phrases)
    cases.extend(dict(case, kind="constraint") for case in dataset["constraints"])
    for kind in ("clarify", "unsupported"):
        cases.extend({"kind": kind, "query": q, "expected": []} for q in dataset[kind])
    assert all(set(c["expected"]) <= known_ids for c in cases)

    report = {
        "mode": args.mode, "phase": args.phase, "model_requested": args.model,
        "workload_description": args.workload,
        "training_evidence": "operator description and GPU snapshots only; not verified by runner",
        "dataset_sha256": hashlib.sha256(dataset_path.read_bytes()).hexdigest(),
        "cards_sha256": hashlib.sha256(json.dumps(
            [(c.id, c.title, c.purpose, c.aliases, c.impls) for c in library],
            ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest(),
        "card_count": len(library), "case_count": len(cases),
        "limitations": ["handwritten pilot, not representative user traffic",
                        "no commands from cards are executed",
                        "no parameter extraction or output interpretation evaluated",
                        "semantic mode uses existing nomic-style prefixes and current ranking"],
        "gpu_before": snapshot(), "rows": [],
    }
    preflight_started = time.perf_counter()
    try:
        if args.mode == "semantic":
            models = semantic._get("/api/tags", timeout=3).get("models", [])
            selected = next((m for m in models if m.get("name") == args.model), None)
            if selected is None:
                raise RuntimeError("fixed candidate model is not installed in the selected service")
            report["model_digest"] = selected.get("digest")
            report["model_details"] = selected.get("details")
            semantic.model = lambda: args.model
            semantic._embed("评测连接检查", is_query=True)
        elif args.mode == "offline" and semantic.available():
            raise RuntimeError("service is reachable; no service was stopped for this evaluation")
    except Exception as error:
        report["preflight_ms"] = (time.perf_counter() - preflight_started) * 1000
        report.update(status="blocked", reason=type(error).__name__ + ": " + str(error))
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"status": "blocked", "output": str(output), "reason": report["reason"]}, ensure_ascii=False))
        return 2

    report["preflight_ms"] = (time.perf_counter() - preflight_started) * 1000

    original = semantic.similarities
    observed = {"error": None, "used": False}

    def tracked(*a, **kw):
        try:
            result = original(*a, **kw)
            observed["used"] = any(v is not None for v in result.values())
            return result
        except Exception as error:
            observed["error"] = type(error).__name__
            raise

    semantic.similarities = tracked
    for index, case in enumerate(cases):
        observed.update(error=None, used=False)
        stream = io.StringIO()
        started = time.perf_counter()
        with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
            ranked = search.rank(library, case["query"], "win") if args.mode == "lexical" else search.search(library, case["query"], "win")
        elapsed = (time.perf_counter() - started) * 1000
        top = [card.id for card in ranked[:3]]
        report["rows"].append(dict(case, top3=top, elapsed_ms=elapsed,
                                   semantic_used=observed["used"], semantic_error=observed["error"],
                                   visible_notice=stream.getvalue().strip()))
        if index % 20 == 0:
            print("evaluated %d/%d" % (index + 1, len(cases)), flush=True)

    routes = [r for r in report["rows"] if r["expected"]]
    constraints = [r for r in report["rows"] if r.get("forbidden")]
    needs_choice = [r for r in report["rows"] if not r["expected"]]
    semantic_rows = sum(r["semantic_used"] for r in report["rows"])
    report["summary"] = {
        "labelled_routes": len(routes),
        "top1_hits": sum(bool(set(r["expected"]) & set(r["top3"][:1])) for r in routes),
        "top3_hits": sum(bool(set(r["expected"]) & set(r["top3"])) for r in routes),
        "forbidden_first": sum(bool(set(r["forbidden"]) & set(r["top3"][:1])) for r in constraints),
        "cases_requiring_choice_or_rejection": len(needs_choice),
        "returned_candidates_without_choice_metadata": sum(bool(r["top3"]) for r in needs_choice),
        "semantic_rows": semantic_rows,
        "median_ms": statistics.median(r["elapsed_ms"] for r in report["rows"]),
        "p95_ms": sorted(r["elapsed_ms"] for r in report["rows"])[int(.95 * (len(cases) - 1))],
        "notices": sum(bool(r["visible_notice"]) for r in report["rows"]),
    }
    report["gpu_after"] = snapshot()
    report["status"] = "measured" if args.mode != "semantic" or semantic_rows == len(cases) else "degraded"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": report["status"], "output": str(output), **report["summary"]}, ensure_ascii=False))
    return 0 if report["status"] == "measured" else 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
