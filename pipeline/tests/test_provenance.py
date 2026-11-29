import pytest

from understand.adapter import adapt, provenance_for, symbol_name
from understand.model import Provenance

from helpers import graph, link


@pytest.mark.parametrize("edge, expected", [
    ({"relation": "calls", "confidence": "EXTRACTED"}, Provenance.STATIC_RESOLVED),
    ({"relation": "calls", "confidence": "INFERRED"}, Provenance.STATIC_HEURISTIC),
    ({"relation": "calls", "confidence": "AMBIGUOUS"}, Provenance.STATIC_HEURISTIC),
    ({"relation": "calls"}, Provenance.STATIC_HEURISTIC),  # missing tag is never treated as proof
    ({"relation": "indirect_call", "confidence": "EXTRACTED"}, Provenance.STATIC_HEURISTIC),
    ({"relation": "dispatches_to", "confidence": "EXTRACTED"}, Provenance.STATIC_HEURISTIC),
    ({"relation": "calls", "confidence": "EXTRACTED", "_origin": "semantic"}, Provenance.LLM_INFERRED),
])
def test_provenance_mapping(edge, expected):
    assert provenance_for(edge) is expected


def test_adapter_never_emits_dynamic_provenance():
    m = adapt(graph(), repo="r", url="u", commit="c")
    assert all(e.provenance is not Provenance.DYNAMICALLY_OBSERVED for e in m.edges)


def test_adapter_maps_nodes_and_edges():
    m = adapt(graph(), repo="r", url="u", commit="c")
    assert set(m.files) == {"file:src/app.ts", "file:src/util.ts"}
    assert m.symbols["sym:main"].name == "main" and m.symbols["sym:main"].kind == "function"
    assert "ext:ref_node_fs" in m.externals and m.externals["ext:ref_node_fs"].name == "node_fs"
    call = next(e for e in m.edges if e.kind == "CALLS")
    assert (call.source, call.target, call.site_line, call.native) == ("sym:main", "sym:helper", 4, "calls/EXTRACTED")


def test_symbol_without_location_is_skipped_and_counted():
    g = graph(links=[])
    g["nodes"].append({"id": "ghost", "label": "ghost()", "file_type": "code", "_origin": "ast", "source_file": "src/app.ts"})
    m = adapt(g, repo="r", url="u", commit="c")
    assert "sym:ghost" not in m.symbols and m.skipped == {"symbol without location": 1}


def test_unknown_relation_kept_as_related_with_native_name():
    m = adapt(graph(links=[link("main", "helper", "rationale_for", "src/app.ts", 3)]), repo="r", url="u", commit="c")
    assert m.edges[0].kind == "RELATED" and m.edges[0].native == "rationale_for/EXTRACTED"


def test_manifest_dependency_name_drops_version():
    assert symbol_name("@react-three/fiber@^9.7.0", "package.json") == "@react-three/fiber"
    assert symbol_name("next@16.3.0", "package.json") == "next"
    assert symbol_name("user@host", "src/app.ts") == "user@host"
    assert symbol_name("render()", "src/app.ts") == "render"
