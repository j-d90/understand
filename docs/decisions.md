# Decisions

One short entry per non-obvious decision: context, decision, alternatives, consequences.
Status is **Accepted** (owner confirmed) or **Proposed** (needs owner confirmation, usually because it conflicts with CLAUDE.md).

---

## D1. Product name: Understand
- **Date:** 2026-11-29 · **Status:** Accepted
- **Context:** CLAUDE.md used the working title "Codebase Expedition".
- **Decision:** The product is called **Understand**.
- **Alternatives:** Keep the working title.
- **Consequences:** "Expedition" stays as the name of the guided experience, not the product.

## D2. Evaluation repos
- **Date:** 2026-11-29 · **Status:** Accepted
- **Context:** The evaluation plan calls for an AI-written project, a mid-size OSS repo, and a large repo.
- **Decision:**
  | Role | Repo | Primary languages (GitHub stats) |
  |---|---|---|
  | AI-written (problem 1) | https://github.com/j-d90/earth-kg | TypeScript, JavaScript |
  | Mid-size OSS | https://github.com/relatedb/relate | Rust (+ bindings in many languages) |
  | Large | https://github.com/neo4j/neo4j | Java, Scala |
- **Alternatives:** Pick three repos in one language to match the single-language MVP rule.
- **Consequences:** The set spans three languages. See D3.

## D3. Language scope
- **Date:** 2026-11-29 · **Status:** Accepted (CLAUDE.md updated)
- **Context:** The owner wants no fixed target language. CLAUDE.md originally said the MVP should start with a single language, and listed multi-language support as a non-goal. The evaluation repos (D2) use TypeScript, Rust and Java/Scala.
- **Decision:** Be language-agnostic at the architecture level by delegating parsing to a multi-language extractor (D6). Bring the earth-kg repo (TypeScript) up end to end first, then relate. neo4j is deferred (D13). Where extraction is weak for a language, fall back to clearly labeled `llm-inferred` edges.
- **Alternatives:** (a) Strict single language, replacing two of the test repos. (b) All three languages at once from day one.
- **Consequences:** The CLAUDE.md non-goal and the "start with a single language" line have been updated. Extractor quality per language becomes a tracked risk.

## D4. Everything runs in Docker
- **Date:** 2026-11-29 · **Status:** Accepted
- **Context:** The stack needs a graph store, an extractor, a web app and a sandbox.
- **Decision:** Every component runs in Docker containers, orchestrated with Docker Compose.
- **Alternatives:** Native installs; a hosted cloud deployment.
- **Consequences:** Reproducible local setup. The sandbox (D9) builds on the same tooling.

## D5. Repo model store: a Cypher-queryable graph database
- **Date:** 2026-11-29 · **Status:** Accepted (store choice open)
- **Context:** The repo model is a graph. The owner works with graph databases professionally.
- **Decision:** Store the repo model in a graph database queried with Cypher. The candidates are **Neo4j** and **RelateDB**. The final choice is open.
- **Alternatives:** A relational store or SQLite with edge tables; an in-memory model only.
- **Consequences:** Queries are written in Cypher. Keep the queries to a portable subset until the store is chosen. Provenance and confidence are edge properties (D6).

## D6. Structure extraction: graphify
- **Date:** 2026-11-29 · **Status:** Accepted (spike complete; see `spike/extractors/RESULTS.md`)
- **Context:** Building multi-language parsing, symbol resolution and call graphs ourselves is a large problem that is not the product's differentiator ("spend novelty on the model and the experience"). We compared two existing tools, [codegraph](https://github.com/colbymchenry/codegraph) 1.6.2 and [graphify](https://github.com/Graphify-Labs/graphify) (graphifyy 0.9.109), on earth-kg and relate.
- **Decision:** Use **graphify** (Apache-2.0), pinned, running offline in Docker with `extract --code-only`. Map its output into our repo model through an adapter. Its `EXTRACTED` edges map to `static-resolved` and its `INFERRED` edges to `static-heuristic` (D12).
- **Why:** On relate, codegraph recorded 2,516 cross-crate edges that looked wrong, with no tag (std-library calls like `insert`/`from`/`first` linked to unrelated project functions). graphify had 2. Hand-checks found about 4 of 14 codegraph edges wrong vs. about 1 of 14 for graphify. graphify also used 0.8 GB peak memory vs. 2.7 GB, and tags every edge. Precision beats recall, because a confidently wrong guide is worse than no guide.
- **Alternatives:** codegraph (better spans and route detection, worse precision and memory); a custom tree-sitter plus language-server extractor.
- **Consequences:** Gaps we must fill ourselves:
  1. **Spans:** graphify records start lines only. Add a tree-sitter pass that computes end lines for each symbol, so citations cover the whole function.
  2. **Entry points:** graphify detects none. Detect trailheads ourselves (e.g. Next.js routes, `package.json` scripts, `Cargo.toml` bin targets, `main` functions).
  3. **Edge verification:** graphify's tags aren't fully reliable (e.g. a `Vec::push` was resolved to `TypedBuffer::push` as `EXTRACTED`). The verification pass must recheck call edges against the source, not just citation line numbers, and downgrade them when the check fails.
  - The adapter keeps the extractor replaceable.

## D7. Delivery: web app
- **Date:** 2026-11-29 · **Status:** Accepted
- **Decision:** The MVP is a web app that takes a GitHub URL. No CLI for the MVP.
- **Alternatives:** CLI; both.

## D8. 3D-first interface: walking control flows
- **Date:** 2026-11-29 · **Status:** Accepted (CLAUDE.md updated)
- **Context:** The owner wants a 3D interface that feels like walking a codebase's control flows. CLAUDE.md principle 1 says the primary surface is a linearized sequence, not a node-and-edge diagram. The owner's motivation: READMEs state the main point up front at best, then dive into setup, install and tutorials. A reader still struggling with *why this exists* gets lost in them. Understand should make the README unnecessary for orientation.
- **Decision:** The MVP is 3D-first. The world is made of **flows**, not nodes and edges:
  - A scenario's spine is a **stream or river** the user travels along, in execution order.
  - Forks are where the stream branches. Unexplored branches stay visible.
  - Regions are distinct terrain, with a stable layout across sessions so users build spatial memory.
  - Unvisited code is **fog of war**.
  - Traps and treasure are **symbols, not rooms**: color, shape, icon. Examples: a black hole, a hazard or nuclear-waste symbol, a crossed red circle or a bug for traps and issues; a glowing Platonic solid for core logic (treasure). Final symbol set is a design task.

  Dialogue and real source stay first-class: code is always one click away from any point on the stream.
- **Alternatives:** (a) A 2D themed path view first, with 3D later (rejected: 3D is the point). (b) Corridors or rooms (rejected for streams). (c) A free-floating 3D node graph (rejected by principle 1).
- **Consequences:**
  - 3D is substantial build cost inside an MVP that must beat README plus chat. The 5-minute test must measure understanding, not novelty.
  - Every symbol also needs a text label and a non-color cue (shape or icon), so meaning doesn't depend on color alone.
  - CLAUDE.md still requires an unthemed mode. Interpreted as the same 3D flow world with neutral styling and plain labels, not a separate 2D app. Revisit if that proves wrong.
  - Provenance needs a visual encoding in the world too (e.g. solid vs. hazy stream for observed vs. inferred). Design task.

## D9. Sandbox: local machine, inside Docker
- **Date:** 2026-11-29 · **Status:** Accepted
- **Context:** CLAUDE.md requires untrusted code to run isolated and never on the host.
- **Decision:** Probes run on the owner's local computer, inside throwaway Docker containers. These have no network by default, no host mounts beyond a read-only repo copy, no host secrets, CPU, memory and time limits, and an ephemeral filesystem.
- **Alternatives:** A remote or cloud sandbox; gVisor or Firecracker microVMs.
- **Consequences:** Docker isolation is weaker than a microVM. That is acceptable for the owner's own machine and chosen repos, and should be revisited before running arbitrary third-party repos for other users.

## D10. Theme: adventurous archaeology, grounded
- **Date:** 2026-11-29 · **Status:** Accepted
- **Context:** The inspiration is an experienced explorer leading you through an unmapped temple: no certainty about where it goes or what the traps are, but enough experience to guide.
- **Decision:** An adventurous, immersive tone with light gamification, not cartoonish. The guide sounds experienced but honest about uncertainty, which maps to provenance.
- **Alternatives:** A neutral or professional tone only.
- **Consequences:** This is inspiration only: no franchise names, characters, likenesses, music or iconography. The theme stays optional (an unthemed mode is required), and real risk is shown without manufactured drama.

## D11. Explain-it-back: pure conversation, agent-assessed
- **Date:** 2026-11-29 · **Status:** Accepted (CLAUDE.md updated)
- **Context:** CLAUDE.md describes grading against a rubric generated from the repo model, and the evaluation plan compares rubric scores between the guided experience and a control.
- **Decision:** At the end of a session, the agent asks the user to explain the codebase in their own words. No forms, no visible checklist. The agent has the full repo model and the session history, and judges the explanation on whatever matters most given the scenarios explored and what the user emphasized. Feedback is conversational.
- **Recorded criteria:** The agent still writes down, behind the scenes, the criteria it used and its assessment for each one, each criterion citing the repo model. This makes scores comparable across guided vs. control runs, checkable for grader drift, and auditable against the map. The user never sees a rubric unless they ask.
- **Alternatives:** A visible rubric or checklist; purely free-form judgment with no recorded criteria.
- **Consequences:** Validating the grader means checking recorded criteria against owner judgment on the regression set.

## D12. Fourth provenance label: `static-heuristic`
- **Date:** 2026-11-29 · **Status:** Accepted
- **Context:** The extractor spike (earth-kg) showed both candidate tools emitting edges resolved by pattern rather than proof: JSX renders (codegraph `heuristic`), and callbacks passed as arguments (graphify `INFERRED`). These are neither proven nor LLM guesses.
- **Decision:** There are four provenance labels:
  - `static-resolved`: resolved from source by the analyzer
  - `static-heuristic`: matched by the analyzer using patterns or name resolution, plausible but not proven
  - `dynamically-observed`
  - `llm-inferred`
- **Alternatives:** Fold heuristic edges into `static-resolved` (overstates certainty), or into `llm-inferred` (understates it, and confuses the source of the claim).
- **Consequences:** Every extractor adapter must map its native tags onto these four labels, conservatively when unsure. Probes can upgrade `static-heuristic` to `dynamically-observed`. The UI and voice need a distinct "the analyzer matched this by pattern" register.

## D13. Defer neo4j as an evaluation repo
- **Date:** 2026-11-29 · **Status:** Accepted
- **Context:** neo4j has roughly 30× relate's source. The machine gives WSL about 6 GB of RAM, and the extractor sandbox is capped at 3 GB.
- **Decision:** Skip neo4j for now. Work with earth-kg first, then relate.
- **Alternatives:** Index a subset of neo4j's modules; raise WSL's memory and the cap.
- **Consequences:** The "large repo" leg of the evaluation plan (D2) is open. Revisit once the pipeline streams large repos in layers, as CLAUDE.md requires.

## D14. Graph store: Relate (embedded, Python)
- **Date:** 2026-11-29 · **Status:** Accepted
- **Context:** D5 left Neo4j vs. Relate open. The owner wants to try Relate. It is Apache-2.0, embedded, runs Cypher 25, and works in-process from Python (`relate-db`). `relate serve` can expose the same store over Bolt/HTTP later.
- **Decision:** Store each repo model in a Relate store file, one per repo and commit (`data/<repo>/<commit>/model.rl`), written by the Python pipeline. Pin `relate-db==1.4.0`. Every release is under two weeks old (the project started 2026-11-04), so the image checks the wheel against its published PyPI sha256 before installing.
- **Alternatives:** Neo4j Community in Docker: more mature, with a built-in browser, but a server to run.
- **Consequences:** No database server to run for the pipeline. Keep Cypher to a portable subset, so a move to Neo4j stays cheap (both speak Cypher; Relate can `push` to Neo4j). The working set must fit in memory, which is fine for earth-kg and relate. A young dependency means expect bugs: pin the version, and upgrade deliberately.
