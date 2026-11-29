"""Span pass: graphify gives start lines only; tree-sitter supplies each symbol's end line (D6 gap 1)."""
from __future__ import annotations

import importlib
import posixpath
from typing import Callable

from tree_sitter import Language, Node, Parser

from .model import RepoModel

# extension -> (grammar module, language function); all grammars ship with graphify.
GRAMMARS = {
    ".ts": ("tree_sitter_typescript", "language_typescript"),
    ".tsx": ("tree_sitter_typescript", "language_tsx"),
    ".js": ("tree_sitter_javascript", "language"),
    ".jsx": ("tree_sitter_javascript", "language"),
    ".mjs": ("tree_sitter_javascript", "language"),
    ".cjs": ("tree_sitter_javascript", "language"),
    ".rs": ("tree_sitter_rust", "language"),
    ".py": ("tree_sitter_python", "language"),
}
_parsers: dict[str, Parser] = {}


def parser_for(path: str) -> Parser | None:
    ext = posixpath.splitext(path)[1]
    if ext not in GRAMMARS:
        return None
    if ext not in _parsers:
        module, fn = GRAMMARS[ext]
        _parsers[ext] = Parser(Language(getattr(importlib.import_module(module), fn)()))
    return _parsers[ext]


def definition_end_line(root: Node, start_line: int, name: str) -> int | None:
    """End line of the outermost node that starts on start_line and mentions name.

    Outermost, so `export default function F() {…}` spans the whole export statement.
    The root node is excluded, otherwise every symbol on line 1 would span the file.
    """
    row, needle = start_line - 1, name.encode()
    best: Node | None = None
    stack = [c for c in root.children if c.start_point[0] <= row <= c.end_point[0]]
    while stack:
        node = stack.pop()
        if node.start_point[0] == row and node.is_named and needle in node.text:
            if best is None or node.end_byte - node.start_byte > best.end_byte - best.start_byte:
                best = node
        stack.extend(c for c in node.children if c.start_point[0] <= row <= c.end_point[0])
    return best.end_point[0] + 1 if best else None


def add_spans(model: RepoModel, read_bytes: Callable[[str], bytes | None]) -> dict[str, int]:
    """Fill end lines and file line counts in place. Returns counts for the build report."""
    counts = {"spanned": 0, "no grammar": 0, "no match": 0, "missing file": 0}
    by_file: dict[str, list] = {}
    for sym in model.symbols.values():
        by_file.setdefault(sym.file, []).append(sym)
    for f in model.files.values():
        source = read_bytes(f.path)
        if source is not None:
            f.line_count = source.count(b"\n") + (0 if source.endswith(b"\n") or not source else 1)
        symbols = by_file.get(f.path, [])
        if not symbols:
            continue
        if source is None:
            counts["missing file"] += len(symbols)
            continue
        parser = parser_for(f.path)
        if parser is None:
            counts["no grammar"] += len(symbols)
            continue
        root = parser.parse(source).root_node
        for sym in symbols:
            end = definition_end_line(root, sym.start_line, sym.name)
            if end is None:
                counts["no match"] += 1
                continue
            sym.end_line, sym.span_source = end, "tree-sitter"
            counts["spanned"] += 1
    return counts
