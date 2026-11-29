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

## relate (Rust + bindings, 2,772 source files) — 2026-11-29

Run through Docker Compose (repo in a Docker volume, extractors offline). Edge checks used scratch scripts run in the `analyze` container.

| Criterion | codegraph | graphify |
|---|---|---|
| Runtime | 73 s | 135 s |
| **Peak memory** | **2,702 MB (of 3 GB cap)** | 783 MB |
| Graph size | 62,740 nodes, 198,033 edges | 58,865 nodes, 157,524 edges |
| Coverage | Rust 2252/2269, all bindings ≥96% except TS 3/4; Clojure 0/22 | 100% for every language except Clojure 0/22 |
| Locations | All nodes have start and end lines | Start line only; **0 of 58,865** nodes have a range, and the cache has none either |
| Rust call edges | 73,918 (0.9% tagged `heuristic`) | 41,413 (`EXTRACTED` or `INFERRED`) |
| Agreement | Of 30,856 call sites both resolved, 30,069 (97.4%) have the same target |  |
| **Std-name misresolution** (calls to `insert`/`from`/`first`/`push`/… resolved to a project function in a *different crate*) | **2,516 edges (3.4% of all calls)**, untagged | 2 edges |

### Hand-check (14 sampled edges per tool, plus 6 disagreements)
- **codegraph: about 4 of 14 wrong, none tagged.**
  - `rest.as_bytes().first()` → `OrderKey::first` (different crate)
  - `String::from(...)` → `McpChildError`'s `From` impl
  - `map.insert(...)` → `PropertyMap::insert` (different crate)
  - `tail_ops.insert(...)` → `PlanCache::insert`
  - All of these are name-based guesses stored as plain resolved edges. Under D12 they would map to `static-resolved`, which is false.
- **graphify: about 1 of 14 wrong.** In `TypedBuffer::Bool(buffer) => buffer.push(false)`, the call is resolved to `TypedBuffer::push` (same file), but `buffer` is the inner Vec. It was tagged `EXTRACTED`.
- **Disagreements:** codegraph was better at module-scoped resolution. `refusal(...)` in `mcp/tests/tools.rs` resolved to the parent module's `refusal` (correct); graphify picked one from an unrelated `install/tests` module. graphify also linked `bare(...)` to a method in another crate. In one case codegraph linked a call to `type Err = Error`.

### Observations
- **Precision favors graphify.** It resolves fewer calls (41k vs. 74k), but its extra caution is mostly about standard-library methods it rightly declines to link. For a guide where "confidently wrong is worse than no guide", precision matters more than recall.
- **Neither tool's edge tags are fully trustworthy.** Both have `EXTRACTED`/untagged edges that are wrong. Our verification pass must recheck call edges, e.g. by checking that the call site's receiver type plausibly matches the target. The tool's tag alone isn't enough.
- **Spans:** graphify has no end lines, so citations need a span pass. Options: our own tree-sitter pass (small; graphify already uses tree-sitter), or joining codegraph's node ranges on (file, start line).
- **Entry points:** neither detected any for relate (no web routes). Rust `main`/bin targets and CLI commands must be detected by us (e.g. from `Cargo.toml` `[[bin]]` targets).
- **Memory:** codegraph used 2.7 GB on relate. neo4j has about 30× more source and would very likely exceed the 3 GB cap. graphify at 0.8 GB has headroom, but may still not fit.
