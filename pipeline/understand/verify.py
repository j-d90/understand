"""Verification pass: recheck every citation against the source before anything is shown (D6 gap 3).

Rules are in docs/repo-model.md. A failure never deletes data: it marks the item `failed` with a
note and downgrades `static-resolved` to `static-heuristic`.
"""
from __future__ import annotations

import collections
import posixpath
import re
from typing import Callable

from .model import Edge, External, File, Provenance, RepoModel, Symbol

NAMED_KINDS = {"CALLS", "IMPORTS", "REFERENCES", "INHERITS", "IMPLEMENTS"}
CALL_WINDOW = 2  # extra lines searched for calls that span several lines


def mentions(line: str, name: str) -> bool:
    return bool(name) and re.search(rf"(?<![\w$]){re.escape(name)}(?![\w$])", line) is not None


def check_symbol(sym: Symbol, lines: list[str] | None) -> str | None:
    """Returns a failure note, or None if the symbol's citation holds."""
    if lines is None:
        return f"file {sym.file} not found"
    if not 1 <= sym.start_line <= len(lines):
        return f"start line {sym.start_line} outside {sym.file} (1-{len(lines)})"
    if sym.end_line is not None and not sym.start_line <= sym.end_line <= len(lines):
        return f"end line {sym.end_line} invalid for start {sym.start_line} in {sym.file} (1-{len(lines)})"
    if not mentions(lines[sym.start_line - 1], sym.name):
        return f"name `{sym.name}` not on {sym.file}:{sym.start_line}"
    return None


def target_name(model: RepoModel, edge: Edge) -> str | None:
    """The name the site line should mention, or None when no reliable name exists."""
    node = model.node(edge.target)
    if isinstance(node, File):
        # Imports name a file by module path: components/earth-scene.tsx is "@/components/earth-scene".
        return posixpath.splitext(posixpath.basename(node.path))[0]
    if isinstance(node, External):
        return None  # graphify rewrites external names (node:fs -> node_fs); only the line range is checkable
    return node.name if node else None


def check_edge(model: RepoModel, edge: Edge, lines: list[str] | None) -> str | None:
    if edge.site_line is None:
        return "no call-site line"
    if lines is None:
        return f"site file {edge.site_file} not found"
    if not 1 <= edge.site_line <= len(lines):
        return f"site line {edge.site_line} outside {edge.site_file} (1-{len(lines)})"
    source = model.symbols.get(edge.source)
    if source is not None and source.file == edge.site_file and source.end_line is not None:
        if not source.start_line <= edge.site_line <= source.end_line:
            return f"site {edge.site_file}:{edge.site_line} outside caller `{source.name}` ({source.start_line}-{source.end_line})"
    if edge.kind in NAMED_KINDS:
        name = target_name(model, edge)
        if name is None:
            return None
        window = lines[edge.site_line - 1: edge.site_line + (CALL_WINDOW if edge.kind == "CALLS" else 0)]
        if not any(mentions(l, name) for l in window):
            return f"target `{name}` not mentioned at {edge.site_file}:{edge.site_line}"
    return None


def downgrade(p: Provenance) -> Provenance:
    return Provenance.STATIC_HEURISTIC if p is Provenance.STATIC_RESOLVED else p


def verify(model: RepoModel, read_lines: Callable[[str], list[str] | None]) -> dict:
    """Checks all symbols and edges in place. Returns a summary for the build report."""
    cache: dict[str, list[str] | None] = {}

    def lines(path: str):
        if path not in cache:
            cache[path] = read_lines(path)
        return cache[path]

    summary = collections.Counter()
    failures: list[str] = []
    for sym in model.symbols.values():
        note = check_symbol(sym, lines(sym.file))
        sym.verification, sym.verification_note = ("failed", note) if note else ("passed", "")
        summary[f"symbol {sym.verification}"] += 1
        if note:
            failures.append(f"symbol {sym.id}: {note}")
    for edge in model.edges:
        note = check_edge(model, edge, lines(edge.site_file))
        if note:
            edge.verification, edge.verification_note = "failed", note
            edge.provenance = downgrade(edge.provenance)
            failures.append(f"{edge.kind} {edge.source} -> {edge.target}: {note}")
        else:
            edge.verification = "passed"
        summary[f"{edge.kind} {edge.verification}"] += 1
    return {"counts": dict(sorted(summary.items())), "failures": failures}
