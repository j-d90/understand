"""Summarize extractor outputs for one repo: coverage, locations, provenance, call resolution.

Usage: docker compose run --rm analyze <repo-name>   (reads /repos/<repo> and /out/<tool>/<repo>)
"""
import collections
import json
import pathlib
import sqlite3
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


def codegraph(out, src):
    c = sqlite3.connect(f"file:{out / 'codegraph.db'}?mode=ro&immutable=1", uri=True)
    q = lambda s: c.execute(s).fetchall()
    covered = {f for (f,) in q("select distinct file_path from nodes where kind != 'file'")}
    calls = q("select count(*) from edges where kind='calls'")[0][0]
    unresolved_calls = q("select count(*) from unresolved_refs where reference_kind='calls'")[0][0]
    return {
        "nodes": q("select count(*) from nodes")[0][0],
        "edges": q("select count(*) from edges")[0][0],
        "nodes_by_kind": dict(q("select kind, count(*) from nodes group by 1 order by 2 desc")),
        "edges_by_kind_provenance": {f"{k}/{p}": n for k, p, n in q("select kind, coalesce(provenance,'-'), count(*) from edges group by 1,2 order by 3 desc")},
        "nodes_with_line_range": q("select count(*) from nodes where end_line >= start_line and start_line > 0")[0][0],
        "edges_with_line": q("select count(*) from edges where line is not null")[0][0],
        "call_resolution": f"{calls} resolved, {unresolved_calls} unresolved",
        "entry_points": dict(q("select kind, count(*) from nodes where kind in ('route','endpoint','main') group by 1")),
        "coverage": coverage(src, covered),
    }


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
    for tool, fn in (("codegraph", codegraph), ("graphify", graphify)):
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
