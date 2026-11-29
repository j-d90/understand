"""Small synthetic graphify-shaped inputs. Invented code, not facts about any real repo."""

SOURCES = {
    "src/app.ts": (
        "import { helper } from './util';\n"   # 1
        "\n"                                    # 2
        "export default function main() {\n"   # 3
        "  const x = helper(\n"                # 4
        "    1);\n"                            # 5
        "  return x;\n"                        # 6
        "}\n"                                  # 7
    ),
    "src/util.ts": (
        "export function helper(n: number) {\n"  # 1
        "  return n + 1;\n"                      # 2
        "}\n"                                    # 3
    ),
}


def node(gid, label, path, line, **extra):
    return {"id": gid, "label": label, "file_type": "code", "_origin": "ast", "source_file": path,
            "source_location": f"L{line}", **extra}


def link(src, dst, relation, path, line, confidence="EXTRACTED", score=1.0, **extra):
    return {"source": src, "target": dst, "relation": relation, "confidence": confidence,
            "confidence_score": score, "source_file": path, "source_location": f"L{line}", "_origin": "ast", **extra}


def graph(links=None):
    return {
        "graph": {"graphify_version": "test"},
        "nodes": [
            node("f_app", "app.ts", "src/app.ts", 1),
            node("f_util", "util.ts", "src/util.ts", 1),
            node("main", "main()", "src/app.ts", 3, _callable=True),
            node("helper", "helper()", "src/util.ts", 1, _callable=True),
            {"id": "ref_node_fs", "label": "ref_node_fs", "file_type": "concept", "external": True, "source_file": ""},
        ],
        "links": links if links is not None else [
            link("main", "helper", "calls", "src/app.ts", 4),
            link("f_app", "f_util", "imports_from", "src/app.ts", 1),
        ],
    }


def read_bytes(path):
    return SOURCES[path].encode() if path in SOURCES else None


def read_lines(path):
    return SOURCES[path].splitlines() if path in SOURCES else None
