# Repo model (stage 1 schema)

The structural layer of the repo model from CLAUDE.md, as stored in Relate (D14).
One store per repo and commit. Later layers (scenarios, paths, regions, traps, history) build on this.

## Nodes
Every node has the label `Node` and a unique `id`, plus one of these labels:

| Label | id | Properties |
|---|---|---|
| `Repo` | `repo:<name>@<commit>` | `name`, `url`, `commit`, `extractor` (e.g. `graphify 0.9.109`), `pipeline_version` |
| `File` | `file:<path>` | `path`, `language`, `line_count` |
| `Symbol` | `sym:<graphify id>` | `name`, `kind` (`function`, `class`, `value`), `file`, `start_line`, `end_line`, `span_source` (`tree-sitter` or `none`), `verification`, `verification_note`, `community` |
| `External` | `ext:<graphify id>` | `name`, and `file`/`line` when declared in the repo (e.g. a `package.json` dependency) |
| `EntryPoint` | `entry:<kind>:<name>` | `kind` (`route`, `layout`, `api-route`, `script`), `name`, `file`, `line`, `evidence`, `provenance` |

## Relationships
| Type | From → to | Meaning |
|---|---|---|
| `CALLS` | Symbol/File → Symbol | A call, a render (JSX), or a function passed as a callback (`indirect`) |
| `IMPORTS` | File/Symbol → File/Symbol/External | An import |
| `CONTAINS` | File/Symbol → Symbol | Lexical containment (a file defines a symbol; a function nests one) |
| `REFERENCES` | Symbol → Symbol | A non-call use (e.g. a type or value reference) |
| `INHERITS`, `IMPLEMENTS` | Symbol → Symbol | Type relationships |
| `DECLARES` | File → External | A manifest declares a dependency |
| `RELATED` | any → any | Any other extractor relation, with the native name kept |
| `ENTERS` | EntryPoint → Symbol/File | Where an entry point starts executing |

Every relationship except `ENTERS` carries:
- `provenance`: one of `static-resolved`, `static-heuristic`, `dynamically-observed`, `llm-inferred` (D12)
- `confidence`: the extractor's score, from 0 to 1
- `site_file`, `site_line`: the citation of where the relationship appears in source
- `native`: the extractor's own relation and tag (e.g. `calls/EXTRACTED`), for audit
- `verification`: `passed`, `failed` or `unchecked`, plus a `verification_note`

## Provenance rules (graphify adapter)
| graphify edge | Provenance |
|---|---|
| `EXTRACTED`, with a direct relation (`calls`, `imports`, `contains`, …) | `static-resolved` |
| `INFERRED`, `AMBIGUOUS` or any unknown tag | `static-heuristic` |
| `indirect_call`, `dispatches_to` (never proven by syntax alone) | `static-heuristic` |
| `_origin` other than `ast` (graphify's LLM semantic pass) | `llm-inferred` |

The adapter never upgrades provenance. Only probes (dynamic observation) do that, in a later stage.

## Verification pass
Runs before anything is stored. It checks every citation against the actual source:
- **Symbols:** the file exists, the lines are in range, `start_line ≤ end_line`, and the symbol's name appears on its start line.
- **Edges:** the site line exists. For `CALLS`, `IMPORTS`, `REFERENCES`, `INHERITS` and `IMPLEMENTS`, the target's name appears at the site line (or within the next 2 lines, for calls that span several lines). For edges from a symbol, the site lies inside the source symbol's span.

A failure sets `verification: failed` with a note, and downgrades `static-resolved` to `static-heuristic`. Nothing is silently dropped, so the guide layer can show doubt or hide the edge.

**Known limit:** these checks catch wrong lines and wrong callers, but not a wrong target that shares the name (e.g. `Vec::push` resolved to `TypedBuffer::push`). Receiver-type checks are future work.
