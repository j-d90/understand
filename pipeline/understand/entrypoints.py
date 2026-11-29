"""Entry-point detection (trailheads): graphify detects none (D6 gap 2).

Covers JS/TS for now: Next.js app-router files and package.json scripts.
"""
from __future__ import annotations

import json
import re
from typing import Callable

from .model import EntryPoint, Provenance, RepoModel

NEXT_FILES = re.compile(r"^(?:src/)?app/(?P<dir>(?:.*/)?)(?P<kind>page|layout|route)\.(?:tsx|ts|jsx|js)$")
SCRIPT_FILE = re.compile(r"[\w./-]+\.(?:mjs|cjs|js|ts|mts|py)\b")
KIND = {"page": "route", "layout": "layout", "route": "api-route"}


def route_path(directory: str) -> str:
    """app/(group)/blog/[slug]/ -> /blog/[slug]; route groups in parentheses don't appear in URLs."""
    parts = [p for p in directory.strip("/").split("/") if p and not (p.startswith("(") and p.endswith(")"))]
    return "/" + "/".join(parts)


def default_export(model: RepoModel, path: str, lines: list[str]) -> tuple[str, int]:
    """The symbol a Next.js file exports by default, else the file itself."""
    for sym in sorted((s for s in model.symbols.values() if s.file == path), key=lambda s: s.start_line):
        if 0 < sym.start_line <= len(lines) and "export default" in lines[sym.start_line - 1]:
            return sym.id, sym.start_line
    return f"file:{path}", 1


def detect(model: RepoModel, read_text: Callable[[str], str | None]) -> list[EntryPoint]:
    found: list[EntryPoint] = []
    manifest_text = read_text("package.json")
    manifest = json.loads(manifest_text) if manifest_text else {}
    deps = {**manifest.get("dependencies", {}), **manifest.get("devDependencies", {})}

    if "next" in deps:
        for f in sorted(model.files.values(), key=lambda f: f.path):
            m = NEXT_FILES.match(f.path)
            if not m:
                continue
            kind, name = KIND[m["kind"]], route_path(m["dir"])
            target, line = default_export(model, f.path, (read_text(f.path) or "").splitlines())
            found.append(EntryPoint(
                id=f"entry:{kind}:{name}", kind=kind, name=name, file=f.path, line=line, target=target,
                evidence=f"Next.js app-router convention ({f.path}; `next` in package.json)",
            ))

    manifest_lines = (manifest_text or "").splitlines()
    for script, command in manifest.get("scripts", {}).items():
        line = next((i for i, l in enumerate(manifest_lines, 1) if f'"{script}"' in l), 1)
        files = [p.removeprefix("./") for p in SCRIPT_FILE.findall(command)]
        files = [p for p in files if f"file:{p}" in model.files]
        target = f"file:{files[0]}" if files else "file:package.json"
        found.append(EntryPoint(
            id=f"entry:script:{script}", kind="script", name=script, file="package.json", line=line,
            target=target, evidence=f"package.json scripts.{script}: `{command}`",
            # A script that runs a repo file is resolved; one that runs a tool (`next build`) only names it.
            provenance=Provenance.STATIC_RESOLVED if files else Provenance.STATIC_HEURISTIC,
        ))
    return found
