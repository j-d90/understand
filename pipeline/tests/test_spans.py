from understand.adapter import adapt
from understand.spans import add_spans

from helpers import graph, read_bytes


def spanned(sources=None):
    m = adapt(graph(links=[]), repo="r", url="u", commit="c")
    counts = add_spans(m, (lambda p: sources[p].encode() if p in sources else None) if sources else read_bytes)
    return m, counts


def test_export_default_function_spans_whole_statement():
    m, counts = spanned()
    assert (m.symbols["sym:main"].start_line, m.symbols["sym:main"].end_line) == (3, 7)
    assert m.symbols["sym:main"].span_source == "tree-sitter"
    assert counts["spanned"] == 2


def test_symbol_on_line_one_does_not_span_whole_file():
    m, _ = spanned({"src/util.ts": "export function helper(n: number) {\n  return n;\n}\n\nconst other = 2;\n",
                    "src/app.ts": "\n\nfunction main() {}\n"})
    assert m.symbols["sym:helper"].end_line == 3


def test_line_counts_filled():
    m, _ = spanned()
    assert m.files["file:src/app.ts"].line_count == 7


def test_unmatched_symbol_left_without_span():
    m, counts = spanned({"src/util.ts": "// nothing here\n", "src/app.ts": "\n\nfunction main() {}\n"})
    assert m.symbols["sym:helper"].end_line is None and counts["no match"] == 1
