"""Repo model dataclasses (schema: docs/repo-model.md)."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum


class Provenance(str, Enum):
    STATIC_RESOLVED = "static-resolved"
    STATIC_HEURISTIC = "static-heuristic"
    DYNAMICALLY_OBSERVED = "dynamically-observed"
    LLM_INFERRED = "llm-inferred"


@dataclass
class File:
    id: str
    path: str
    language: str
    line_count: int | None = None


@dataclass
class Symbol:
    id: str
    name: str
    kind: str  # function | class | value
    file: str
    start_line: int
    end_line: int | None = None
    span_source: str = "none"  # tree-sitter | none
    community: int | None = None
    verification: str = "unchecked"
    verification_note: str = ""


@dataclass
class External:
    id: str
    name: str
    file: str | None = None
    line: int | None = None


@dataclass
class Edge:
    source: str
    target: str
    kind: str  # CALLS | IMPORTS | CONTAINS | REFERENCES | INHERITS | IMPLEMENTS | DECLARES | RELATED
    provenance: Provenance
    confidence: float
    site_file: str
    site_line: int | None
    native: str  # extractor relation/tag, e.g. "calls/EXTRACTED"
    verification: str = "unchecked"
    verification_note: str = ""


@dataclass
class EntryPoint:
    id: str
    kind: str  # route | layout | api-route | script
    name: str
    file: str
    line: int
    target: str  # Symbol or File id
    evidence: str
    provenance: Provenance = Provenance.STATIC_RESOLVED


@dataclass
class RepoModel:
    repo: str
    url: str
    commit: str
    extractor: str
    files: dict[str, File] = field(default_factory=dict)
    symbols: dict[str, Symbol] = field(default_factory=dict)
    externals: dict[str, External] = field(default_factory=dict)
    edges: list[Edge] = field(default_factory=list)
    entry_points: list[EntryPoint] = field(default_factory=list)
    skipped: dict[str, int] = field(default_factory=dict)  # adapter skips by reason

    def node(self, node_id: str):
        return self.files.get(node_id) or self.symbols.get(node_id) or self.externals.get(node_id)

    def to_json(self) -> dict:
        return {
            "repo": self.repo, "url": self.url, "commit": self.commit, "extractor": self.extractor,
            "files": [asdict(f) for f in self.files.values()],
            "symbols": [asdict(s) for s in self.symbols.values()],
            "externals": [asdict(e) for e in self.externals.values()],
            "edges": [asdict(e) | {"provenance": e.provenance.value} for e in self.edges],
            "entry_points": [asdict(e) | {"provenance": e.provenance.value} for e in self.entry_points],
            "skipped": self.skipped,
        }
