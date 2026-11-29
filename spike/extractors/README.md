# Extractor spike (D6)

Chose the structure extractor for the repo model: **graphify** (graphifyy 0.9.109), over
[codegraph](https://github.com/colbymchenry/codegraph) 1.6.2. See D6 and `RESULTS.md`.
codegraph's harness has been removed; this directory now runs graphify on the evaluation
repos pinned in `repos.tsv` (neo4j deferred, D13).

Run: `./run.sh` (or `REPOS=relate ./run.sh`), then `docker compose run --rm analyze <repo>`.
Outputs land in `work/out/<tool>/<repo>/` (gitignored).

## Isolation
Everything runs through Docker Compose (`compose.yaml`).
- The `fetch` service shallow-clones each repo into the `repos` Docker volume. It is the only service with network. Repos never land on the host, and no repo code runs during cloning or indexing.
- Extraction and analysis run with:
  - no network (`network_mode: none`)
  - the repo mounted read-only
  - 3 GB memory, 4 CPUs, a PID limit, all capabilities dropped
  - a 1-hour timeout

Telemetry is disabled.

## Criteria
1. **Language coverage:** TypeScript (earth-kg), Rust (relate), Java/Scala (neo4j). Measured as the fraction of source files that yield symbols.
2. **Locations:** whether every node and edge has a file and line range (needed for citations).
3. **Provenance:** whether the tool says how each edge was resolved, so it maps onto `static-resolved` vs. `llm-inferred`.
4. **Call-graph quality:** resolved vs. unresolved call ratio, plus a hand-check of about 20 edges per repo against source.
5. **Flow support:** whether entry points (routes, CLI, main) are detected. This seeds trailheads and scenarios.
6. **Determinism:** whether two runs produce an identical graph.
7. **Cost:** wall time and peak memory, especially on neo4j.
8. **Integration:** how easily the output can be read programmatically and loaded into a Cypher store. License.

Results go in `RESULTS.md`, and the decision goes in `docs/decisions.md`.
