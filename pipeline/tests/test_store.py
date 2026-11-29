from understand import store
from understand.adapter import adapt
from understand.entrypoints import detect
from understand.spans import add_spans
from understand.verify import verify

from helpers import graph, read_bytes, read_lines


def test_round_trip(tmp_path):
    m = adapt(graph(), repo="r", url="u", commit="c")
    add_spans(m, read_bytes)
    m.entry_points = detect(m, {"package.json": '{"scripts": {"go": "node src/app.ts"}}'}.get)
    verify(m, read_lines)
    path = tmp_path / "model.rl"
    store.write(m, path)

    counts = store.query(path, "MATCH (n:Node) RETURN labels(n) AS labels, count(*) AS n ORDER BY n")
    by_label = {tuple(sorted(r["labels"])): r["n"] for r in counts}
    assert by_label[("Node", "Symbol")] == 2 and by_label[("File", "Node")] == 2 and by_label[("Node", "Repo")] == 1

    [call] = store.query(path, "MATCH (a:Symbol)-[e:CALLS]->(b:Symbol) RETURN a.name AS a, b.name AS b, "
                               "e.provenance AS p, e.site_line AS line, e.verification AS v")
    assert call == {"a": "main", "b": "helper", "p": "static-resolved", "line": 4, "v": "passed"}

    [entry] = store.query(path, "MATCH (e:EntryPoint)-[:ENTERS]->(f:File) RETURN e.name AS name, f.path AS path")
    assert entry == {"name": "go", "path": "src/app.ts"}


def test_rebuild_replaces_store(tmp_path):
    m = adapt(graph(), repo="r", url="u", commit="c")
    path = tmp_path / "model.rl"
    store.write(m, path)
    store.write(m, path)
    [row] = store.query(path, "MATCH (n:Repo) RETURN count(n) AS n")
    assert row["n"] == 1
