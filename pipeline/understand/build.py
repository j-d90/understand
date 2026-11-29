"""Build the repo model for one repo at one commit.

Usage (inside the pipeline container): python -m understand.build <name> <url> <commit> [--force]
Reads the clone at /repos/<name>, writes /data/<name>/<commit>/{graph.json, model.json, report.json, model.rl}.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import subprocess
import tempfile
import time

from . import PIPELINE_VERSION, adapter, entrypoints, spans, store, verify
from .model import File

REPOS = pathlib.Path("/repos")
DATA = pathlib.Path("/data")


def run_graphify(repo_dir: pathlib.Path, out: pathlib.Path) -> None:
    """graphify writes into the scanned tree, so it runs on a scratch copy; the clone stays read-only."""
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp) / "src"
        shutil.copytree(repo_dir, work, ignore=shutil.ignore_patterns(".git"))
        log = subprocess.run(["graphify", "extract", ".", "--code-only"], cwd=work,
                             capture_output=True, text=True, check=False)
        (out / "graphify.log").write_text(log.stdout + log.stderr)
        if log.returncode != 0:
            raise SystemExit(f"graphify failed ({log.returncode}); see {out / 'graphify.log'}")
        shutil.copy(work / "graphify-out" / "graph.json", out / "graph.json")


def reader(root: pathlib.Path):
    def read_bytes(rel: str) -> bytes | None:
        path = (root / rel).resolve()
        if root.resolve() not in path.parents or not path.is_file():
            return None  # never read outside the clone, even if a citation says to
        return path.read_bytes()
    return read_bytes


def build(name: str, url: str, commit: str, force: bool = False) -> dict:
    repo_dir, out = REPOS / name, DATA / name / commit
    out.mkdir(parents=True, exist_ok=True)
    report_path = out / "report.json"
    if not force and report_path.exists():
        cached = json.loads(report_path.read_text())
        if cached.get("pipeline_version") == PIPELINE_VERSION:
            return cached

    timings, t = {}, time.monotonic()
    run_graphify(repo_dir, out)
    timings["graphify_s"] = round(time.monotonic() - t, 1)

    read_bytes = reader(repo_dir)
    read_text = lambda p: (b.decode("utf-8", "replace") if (b := read_bytes(p)) is not None else None)
    read_lines = lambda p: (s.splitlines() if (s := read_text(p)) is not None else None)

    model = adapter.adapt(json.loads((out / "graph.json").read_text()), repo=name, url=url, commit=commit)
    span_counts = spans.add_spans(model, read_bytes)
    model.entry_points = entrypoints.detect(model, read_text)
    for entry in model.entry_points:  # an entry point may target a file graphify had no node for
        if entry.target.startswith("file:") and entry.target not in model.files:
            path = entry.target.removeprefix("file:")
            model.files[entry.target] = File(id=entry.target, path=path, language=adapter.language_of(path))
    verification = verify.verify(model, read_lines)

    (out / "model.json").write_text(json.dumps(model.to_json(), indent=1))
    t = time.monotonic()
    store.write(model, out / "model.rl")
    timings["store_s"] = round(time.monotonic() - t, 1)

    report = {
        "repo": name, "commit": commit, "pipeline_version": PIPELINE_VERSION, "extractor": model.extractor,
        "files": len(model.files), "symbols": len(model.symbols), "externals": len(model.externals),
        "edges": len(model.edges), "entry_points": [f"{e.kind} {e.name} -> {e.target}" for e in model.entry_points],
        "adapter_skipped": model.skipped, "spans": span_counts,
        "verification": verification["counts"], "verification_failures": verification["failures"][:200],
        "timings": timings,
    }
    report_path.write_text(json.dumps(report, indent=1))
    return report


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("name"); p.add_argument("url"); p.add_argument("commit")
    p.add_argument("--force", action="store_true", help="rebuild even if a report for this pipeline version exists")
    a = p.parse_args()
    report = build(a.name, a.url, a.commit, a.force)
    print(json.dumps({k: v for k, v in report.items() if k != "verification_failures"}, indent=1))
    print(f"verification failures: {len(report['verification_failures'])} (first 200 in report.json)")


if __name__ == "__main__":
    main()
