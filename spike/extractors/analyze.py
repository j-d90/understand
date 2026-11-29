"""Summarize graphify output for one repo: coverage, locations, provenance, call resolution.

Usage: docker compose run --rm analyze <repo-name>   (reads /repos/<repo> and /out/<tool>/<repo>)
"""
import collections
import json
import pathlib
import sys

REPOS = pathlib.Path("/repos")
OUT = pathlib.Path("/out")
EXT_LANG = {
    ".ts": "typescript", ".tsx": "typescript", ".js": "javascript", ".mjs": "javascript", ".jsx": "javascript",
    ".rs": "rust", ".py": "python", ".go": "go", ".java": "java", ".scala": "scala", ".kt": "kotlin",
    ".swift": "swift", ".cs": "csharp", ".c": "c", ".h": "c", ".cpp": "cpp", ".clj": "clojure",
}


def source_files(repo):
    # A fresh shallow clone holds only tracked files, so walking it matches `git ls-files`.
    files = (p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file() and ".git" not in p.relative_to(repo).parts)
    return {f: EXT_LANG[pathlib.Path(f).suffix] for f in files if pathlib.Path(f).suffix in EXT_LANG}


def coverage(src, covered):
    by_lang = collections.defaultdict(lambda: [0, 0])
    for f, lang in src.items():
        by_lang[lang][0] += 1
        by_lang[lang][1] += f in covered
    return {lang: f"{c}/{t} ({100 * c // max(t, 1)}%)" for lang, (t, c) in sorted(by_lang.items(), key=lambda x: -x[1][0])}


def run_info(out):
    info = json.loads((out / "run.json").read_text())
    peak = out / "memory-peak.txt"
    if peak.exists() and peak.read_text().strip():
        info["peak_mem_mb"] = int(peak.read_text()) // 2**20
    return info


def graphify(out, src):
    g = json.loads((out / "graph.json").read_text())
    nodes, edges = g["nodes"], g["links"]
    covered = {n["source_file"] for n in nodes if n.get("_origin") == "ast" and n.get("source_file")}
    calls = [e for e in edges if e["relation"] in ("calls", "indirect_call")]
    return {
        "nodes": len(nodes),
        "edges": len(edges),
        "edges_by_relation_confidence": dict(collections.Counter(f"{e['relation']}/{e['confidence']}" for e in edges).most_common()),
        "nodes_with_location": sum(1 for n in nodes if n.get("source_location")),
        "edges_with_location": sum(1 for e in edges if e.get("source_location")),
        "call_edges": len(calls),
        "communities": len({n.get("community") for n in nodes}),
        "coverage": coverage(src, covered),
    }


def main(name):
    repo = REPOS / name
    src = source_files(repo)
    report = {"repo": name, "source_files": len(src)}
    for tool, fn in (("graphify", graphify),):
        out = OUT / tool / name
        if not (out / "run.json").exists():
            continue
        report[tool] = run_info(out)
        try:
            report[tool].update(fn(out, src))
        except Exception as exc:  # report a broken output rather than crash the comparison
            report[tool]["error"] = repr(exc)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
