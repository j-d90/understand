from understand.adapter import adapt
from understand.model import Provenance
from understand.spans import add_spans
from understand.verify import verify

from helpers import graph, link, read_bytes, read_lines


def build(links=None):
    m = adapt(graph(links), repo="r", url="u", commit="c")
    add_spans(m, read_bytes)
    return m


def test_correct_citations_pass_and_keep_provenance():
    m = build()
    verify(m, read_lines)
    assert all(s.verification == "passed" for s in m.symbols.values())
    assert all(e.verification == "passed" for e in m.edges)
    assert all(e.provenance is Provenance.STATIC_RESOLVED for e in m.edges)


def test_multiline_call_found_within_window():
    m = build([link("main", "helper", "calls", "src/app.ts", 4)])  # `helper(` on 4, args on 5
    verify(m, read_lines)
    assert m.edges[0].verification == "passed"


def test_wrong_site_line_fails_and_downgrades():
    m = build([link("main", "helper", "calls", "src/app.ts", 6)])  # line 6 is `return x;`
    verify(m, read_lines)
    e = m.edges[0]
    assert e.verification == "failed" and "not mentioned" in e.verification_note
    assert e.provenance is Provenance.STATIC_HEURISTIC


def test_site_outside_caller_span_fails():
    m = build([link("main", "helper", "calls", "src/app.ts", 1)])  # line 1 mentions helper, but is outside main (3-7)
    verify(m, read_lines)
    assert m.edges[0].verification == "failed" and "outside caller" in m.edges[0].verification_note


def test_site_line_out_of_range_fails():
    m = build([link("main", "helper", "calls", "src/app.ts", 99)])
    verify(m, read_lines)
    assert m.edges[0].verification == "failed" and "outside src/app.ts" in m.edges[0].verification_note


def test_failure_never_upgrades_heuristic_edges():
    m = build([link("main", "helper", "calls", "src/app.ts", 6, confidence="INFERRED", score=0.8)])
    verify(m, read_lines)
    assert m.edges[0].provenance is Provenance.STATIC_HEURISTIC


def test_symbol_with_wrong_line_fails():
    m = build(links=[])
    m.symbols["sym:helper"].start_line = 2  # `return n + 1;`
    m.symbols["sym:helper"].end_line = None
    verify(m, read_lines)
    s = m.symbols["sym:helper"]
    assert s.verification == "failed" and "not on src/util.ts:2" in s.verification_note


def test_symbol_end_before_start_fails():
    m = build(links=[])
    m.symbols["sym:main"].end_line = 2
    verify(m, read_lines)
    assert m.symbols["sym:main"].verification == "failed"


def test_missing_file_fails():
    m = build(links=[])
    m.symbols["sym:main"].file = "src/gone.ts"
    verify(m, read_lines)
    assert "not found" in m.symbols["sym:main"].verification_note


def test_file_import_checked_by_module_name():
    m = build([link("f_app", "f_util", "imports_from", "src/app.ts", 1)])
    verify(m, read_lines)
    assert m.edges[0].verification == "passed"


def test_external_target_checks_range_only():
    m = build([link("f_app", "ref_node_fs", "imports_from", "src/app.ts", 1)])
    verify(m, read_lines)
    assert m.edges[0].verification == "passed"


def test_name_match_respects_word_boundaries():
    m = build([link("main", "helper", "calls", "src/app.ts", 4)])
    m.symbols["sym:helper"].name = "help"  # `helper(` must not count as `help`
    verify(m, read_lines)
    assert m.edges[0].verification == "failed"
