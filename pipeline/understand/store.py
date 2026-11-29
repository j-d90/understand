"""Write the repo model to a Relate store (D14). Schema: docs/repo-model.md."""
from __future__ import annotations

import pathlib
import shutil

import relate

from . import PIPELINE_VERSION
from .model import RepoModel

BATCH = 2000
EDGE_KINDS = {"CALLS", "IMPORTS", "CONTAINS", "REFERENCES", "INHERITS", "IMPLEMENTS", "DECLARES", "RELATED"}


def batches(rows: list[dict]):
    for i in range(0, len(rows), BATCH):
        yield rows[i:i + BATCH]


def create_nodes(conn, label: str, rows: list[dict]) -> None:
    for chunk in batches(rows):
        conn.execute(f"UNWIND $rows AS r CREATE (n:Node:{label}) SET n = r", {"rows": chunk})


def create_edges(conn, kind: str, rows: list[dict]) -> None:
    # Relationship types can't be parameters, so `kind` comes only from a fixed whitelist.
    assert kind in EDGE_KINDS | {"ENTERS"}, kind
    for chunk in batches(rows):
        conn.execute(
            f"UNWIND $rows AS r MATCH (a:Node {{id: r.source}}), (b:Node {{id: r.target}}) "
            f"CREATE (a)-[e:{kind}]->(b) SET e = r.props",
            {"rows": chunk},
        )


def write(model: RepoModel, path: pathlib.Path) -> None:
    """Rebuilds the store from scratch: a store is a pure function of repo + commit + pipeline version."""
    if path.exists():
        shutil.rmtree(path) if path.is_dir() else path.unlink()
    conn = relate.connect(str(path))
    try:
        try:
            conn.execute("CREATE INDEX node_id IF NOT EXISTS FOR (n:Node) ON (n.id)")
        except Exception as exc:  # an index only speeds up loading; carry on without one
            print(f"note: no index on :Node(id): {exc}")
        conn.execute("CREATE (:Node:Repo $props)", {"props": {
            "id": f"repo:{model.repo}@{model.commit}", "name": model.repo, "url": model.url,
            "commit": model.commit, "extractor": model.extractor, "pipeline_version": PIPELINE_VERSION,
        }})
        data = model.to_json()
        create_nodes(conn, "File", [prune(f) for f in data["files"]])
        create_nodes(conn, "Symbol", [prune(s) for s in data["symbols"]])
        create_nodes(conn, "External", [prune(e) for e in data["externals"]])
        create_nodes(conn, "EntryPoint", [prune({k: v for k, v in e.items() if k != "target"}) for e in data["entry_points"]])

        by_kind: dict[str, list[dict]] = {}
        for e in data["edges"]:
            props = prune({k: v for k, v in e.items() if k not in ("source", "target", "kind")})
            by_kind.setdefault(e["kind"], []).append({"source": e["source"], "target": e["target"], "props": props})
        for kind, rows in by_kind.items():
            create_edges(conn, kind, rows)
        create_edges(conn, "ENTERS", [{"source": e["id"], "target": e["target"], "props": {}} for e in data["entry_points"]])
    finally:
        conn.close()


def prune(row: dict) -> dict:
    """Drop None values: a missing property and a null one mean the same thing in Cypher."""
    return {k: v for k, v in row.items() if v is not None}


def query(path: pathlib.Path, cypher: str, params: dict | None = None) -> list[dict]:
    conn = relate.connect(str(path), read_only=True)
    try:
        return [dict(row) for row in conn.execute(cypher, params or {})]
    finally:
        conn.close()
