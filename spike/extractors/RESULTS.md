# Extractor spike results

## earth-kg (TypeScript / Next.js, 12 source files) — 2026-11-29

Tools: codegraph 1.6.2, graphifyy 0.9.109. Both ran offline in the sandbox described in README.md.

| Criterion | codegraph | graphify |
|---|---|---|
| Runtime | ~3 s | ~3 s |
| Coverage | All 12 TS/TSX/MJS source files | Same 12, plus package.json and tsconfig.json; "AST extraction incomplete for 2 source(s)" (not identified; likely the large generated `public/data/*.json`) |
| Graph size | 163 nodes, 314 edges | 152 nodes, 226 edges |
| Locations | Nodes have **start and end line and column**. Edges have a call-site line | Nodes and edges have a **start line only** (`"L173"`), no end line |
| Provenance | `provenance` is `heuristic` or NULL. Explicitly **records unresolved refs** (317, nearly all external: React, three.js, Next) | Every edge has `EXTRACTED` or `INFERRED` plus `confidence_score` |
| Calls | 49 call edges. Repeated calls kept as separate edges. JSX renders tagged `heuristic` | 43 call edges. Repeated same-target calls collapsed into one. JSX renders `EXTRACTED` |
| Citation accuracy (hand-checked ~12 edges) | Correct, **except** heuristic (JSX) edges cite the caller's start line, not the render site (e.g. `Earth`→`CountyLayer` at L451; the actual render is at L550) | All correct at exact call-site lines (e.g. L549–551, L678–683) |
| Callbacks | Missed `extractPolygons → simplifyRing` (passed to `.map`) | Found it, correctly tagged `INFERRED 0.85` |
| Entry points | Detected the Next.js route `/` → `Home` | None detected |
| Regions | None | 13 Leiden communities (could seed Regions) |
| Determinism | Identical nodes and edges on rerun | Identical nodes and edges on rerun |
| Output | SQLite (nodes, edges, files, unresolved_refs). Also a JS library API | `graph.json` (networkx node-link format) |
| License | MIT | Apache-2.0 |

### Observations
- Both tools recover the same main spine: route `/` → `Home` → `EarthScene` → `Earth` → `CountryBorder` / `CountyLayer` / `CityLabels` → `lib/*` loaders and geometry helpers. That is a credible "thinnest scenario" seed.
- **codegraph's strength is citations and entry points.** End lines give real Span ranges, unresolved refs are recorded explicitly (good for honest "I don't know" edges), and routes come out as trailheads.
- **graphify's strength is provenance and grouping.** Exact call sites, an explicit `EXTRACTED`/`INFERRED` label on every edge, callback edges, and communities.
- Gaps we'd have to fill ourselves:
  - codegraph: fix heuristic edge lines, and add callback edges.
  - graphify: compute end lines (a tree-sitter pass), and detect entry points.
- earth-kg is too small to tell the tools apart. relate (Rust) is the real test of resolution quality and scale.

### Mapping to our provenance labels (tentative)
- codegraph NULL provenance → `static-resolved`; codegraph `heuristic` → `static-heuristic`.
- graphify `EXTRACTED` → `static-resolved`; graphify `INFERRED` → `static-heuristic`.
- Resolved: a fourth label, `static-heuristic`, was added (D12).
