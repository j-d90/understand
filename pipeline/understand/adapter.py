"""Map graphify's graph.json onto the repo model, with provenance per D12 (docs/repo-model.md)."""
from __future__ import annotations

import collections
import posixpath
import re

from .model import Edge, External, File, Provenance, RepoModel, Symbol

LANGUAGES = {
    ".ts": "typescript", ".tsx": "typescript", ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript",
    ".cjs": "javascript", ".rs": "rust", ".py": "python", ".go": "go", ".java": "java", ".json": "json",
    ".toml": "toml", ".swift": "swift", ".cs": "csharp", ".c": "c", ".h": "c", ".scala": "scala",
}

RELATION_KIND = {
    "calls": "CALLS", "indirect_call": "CALLS", "dispatches_to": "CALLS",
    "imports": "IMPORTS", "imports_from": "IMPORTS", "re_exports": "IMPORTS",
    "contains": "CONTAINS", "method": "CONTAINS", "defines": "CONTAINS", "case_of": "CONTAINS",
    "references": "REFERENCES", "uses": "REFERENCES", "embeds": "REFERENCES",
    "inherits": "INHERITS", "implements": "IMPLEMENTS", "declares": "DECLARES",
}

# Relations that syntax alone cannot prove, whatever graphify's tag says.
HEURISTIC_RELATIONS = {"indirect_call", "dispatches_to"}


def provenance_for(link: dict) -> Provenance:
    """Never claims more certainty than the extractor's own tag; unknown tags count as heuristic."""
    if link.get("_origin", "ast") != "ast":
        return Provenance.LLM_INFERRED
    if link.get("confidence") == "EXTRACTED" and link.get("relation") not in HEURISTIC_RELATIONS:
        return Provenance.STATIC_RESOLVED
    return Provenance.STATIC_HEURISTIC


def parse_line(location: str | None) -> int | None:
    """graphify locations look like "L173"."""
    if not location or not location.startswith("L"):
        return None
    digits = location[1:].split("-")[0]
    return int(digits) if digits.isdigit() and int(digits) > 0 else None


MANIFESTS = {"package.json", "Cargo.toml", "pyproject.toml"}
PINNED = re.compile(r"^(@?[^@\s]+)@\S+$")  # graphify labels manifest dependencies `name@version`


def symbol_name(label: str, path: str = "") -> str:
    if posixpath.basename(path) in MANIFESTS and (m := PINNED.match(label)):
        return m.group(1)
    return label.removesuffix("()").lstrip(".")


def language_of(path: str) -> str:
    return LANGUAGES.get(posixpath.splitext(path)[1], "other")


def is_file_node(node: dict) -> bool:
    path = node.get("source_file") or ""
    return bool(path) and node.get("label") == posixpath.basename(path) and not node.get("_callable")


def adapt(graph: dict, *, repo: str, url: str, commit: str) -> RepoModel:
    version = graph.get("graph", {}).get("graphify_version", "unknown")
    model = RepoModel(repo=repo, url=url, commit=commit, extractor=f"graphify {version}")
    skipped = collections.Counter()
    ids: dict[str, str] = {}  # graphify id -> model id

    for node in graph["nodes"]:
        gid, path = node["id"], node.get("source_file") or ""
        if node.get("external") or node.get("file_type") == "concept":
            ext = External(id=f"ext:{gid}", name=node["label"].removeprefix("ref_"), file=path or None,
                           line=parse_line(node.get("source_location")))
            model.externals[ext.id] = ext
            ids[gid] = ext.id
        elif is_file_node(node):
            f = File(id=f"file:{path}", path=path, language=language_of(path))
            model.files[f.id] = f
            ids[gid] = f.id
        else:
            line = parse_line(node.get("source_location"))
            if not path or line is None:
                skipped["symbol without location"] += 1
                continue
            kind = "class" if node.get("_callable_class") else "function" if node.get("_callable") else "value"
            sym = Symbol(id=f"sym:{gid}", name=symbol_name(node["label"], path), kind=kind, file=path,
                         start_line=line, community=node.get("community"))
            model.symbols[sym.id] = sym
            ids[gid] = sym.id

    for sym in list(model.symbols.values()):  # every cited file gets a File node
        model.files.setdefault(f"file:{sym.file}", File(id=f"file:{sym.file}", path=sym.file, language=language_of(sym.file)))

    for link in graph["links"]:
        source, target = ids.get(link["source"]), ids.get(link["target"])
        if source is None or target is None:
            skipped["edge to skipped node"] += 1
            continue
        relation = link.get("relation", "")
        model.edges.append(Edge(
            source=source, target=target, kind=RELATION_KIND.get(relation, "RELATED"),
            provenance=provenance_for(link), confidence=float(link.get("confidence_score", 0.0)),
            site_file=link.get("source_file") or "", site_line=parse_line(link.get("source_location")),
            native=f"{relation}/{link.get('confidence', '?')}",
        ))

    model.skipped = dict(skipped)
    return model
