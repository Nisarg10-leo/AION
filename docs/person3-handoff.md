# Person 3 — D001 / VERITAS Neo4j handoff

## Boundary and authority

The supplied `integration/lead-package/` is the pinned integration input. Its `MANIFEST.sha256` was checked (345/345 files match). `common/PINS.json`, the ontology maps, Core schemas/event examples, and synthetic fixtures are consumed as authority. The Person 3 README and load/workload files specify this projection. Other prose in the package is project context, not a separate user request.

Neo4j stores scoped projections of accepted Core records and outcomes. The source event ledger, ontology and rule pins, and Core-produced conclusions/decisions remain authoritative. No Neo4j path or connectivity assertion establishes exploitability. No storage interface is finalized here.

Two approved phases are materialized: verified D001/VERITAS history first (cutoffs 2 and 3), then the package's validated VERITAS/PREVENT extensions (cutoff 5). D001 facts are part of the additive VERITAS ontology mapping. The graph follows `person-3/README.md`: `:AionNode` plus typed RDF and Core labels; `(scope,node_key)` uniqueness; canonical `detail_json`; claim/evidence/ledger/proof records as separate stable nodes; `:AION_EDGE` as a convenience projection with predicate and assertion support ID. Scope keys pin scenario, sequence, valid instant, source snapshot, ontology and rules. Historical cutoffs coexist in separate scopes.

## Exact workload contract

Canonical read-only query text is `integration/lead-package/person-3/workloads.cypher`; parameter values are in its `workload-parameters.json`. The runner validates the export and reads these fixed sections; it does not accept arbitrary caller Cypher. Query parameters are:

| Query | Purpose | Parameters |
| --- | --- | --- |
| Q1 | Bounded dependency/release traversal (maximum 8 edges, filtered to three allowed dependency predicates) | `scope`, `repository` |
| Q2 | Claim to supporting evidence provenance | `scope`, `claim` |
| Q3 | Assessment scoped to a business asset | `scope`, `asset` |
| Q4 | Decision justification and cited evidence | `scope`, `decision` |
| Q5 | Decisions changed by an authoritative event | `scope`, `event` |
| Q6 | Historical cutoff 2 vs current cutoff 3 decision state | `previousScope`, `scope`, `decision` |
| Q7 | PREVENT guardrail history for an asset, newest first | `scope`, `asset` |
| Q8 | Current approved change gate result | `scope`, `change` |

Each query uses fixed Cypher and bound parameters. The workload library is read-only and scoped by the pinned scope hash. Q6's two scope parameters make the historical comparison explicit. Decision, assessment, gate and guardrail states are read from the Core-produced projection.

## Setup and reproduce

The local database used here is Neo4j Community 5.26.35 (`neo4j`) on `bolt://127.0.0.1:7687`; Python driver is 6.4.1. Store local credentials in ignored `.env` as `NEO4J_URI`, `NEO4J_USER`, and `NEO4J_PASSWORD`. For a fresh machine follow the [workspace setup](../README.md#setup-and-run), start Neo4j, and install `requirements.txt`.

The checked exports under `integration/exports/` were produced by the package's pinned source commit `7770016508d4de483c6ea40b2d86f8d4d9bd1c46`, using its `aion.domains.convergence graph-export` command. Regenerate, from `integration/lead-package/common/source` in the package's Python 3.12 environment:

```bash
python -m aion.domains.convergence graph-export --scenario veritas --sequence 2 --out ../../../exports/veritas-2
python -m aion.domains.convergence graph-export --scenario veritas --sequence 3 --out ../../../exports/veritas-3
python -m aion.domains.convergence graph-export --scenario prevent --sequence 5 --out ../../../exports/prevent-5
```

Check a generated export and load one immutable scope:

```powershell
.\.venv\Scripts\python.exe scripts\load_person3_projection.py integration\exports\veritas-3
.\.venv\Scripts\python.exe scripts\load_person3_projection.py integration\exports\prevent-5
```

The loader validates source commit, ontology fingerprint/version, scope hash, CSV rows/columns, label mapping, unique node keys, JSON payloads and edge endpoints before import. It uses the Neo4j server's local import folder, adds nodes/edges with the official scope-keyed MERGE, checks expected row counts and cross-scope endpoints, and removes only its uniquely named temporary import files. It refuses filename collisions. Re-running the same scope is idempotent. New scope loads do not delete prior history.

After the initial PROFILE discovery, `graph/person3_profile_indexes.cypher` adds `(scope,id)` indexes to the ten typed labels used by these workloads. The official base uniqueness and lookup schema remains as emitted by the lead's `load.cypher`. Indexes are created with `IF NOT EXISTS` and no projection values are modified by index setup.

Run all eight official workloads and save 20 samples/query plus a separate PROFILE execution:

```powershell
.\.venv\Scripts\python.exe scripts\run_person3_workloads.py --iterations 20 --warmups 3
```

The four requested Person 5 read operations are exposed separately over this
official `AionNode` projection by `veritas_graph.person3_reader.Person3Reader`.
Their fixed query text is in `graph/person3_queries/`. Methods and parameters:

| Method | Parameters | Bounded result |
| --- | --- | --- |
| `relevant_exposures(scope, asset_id, limit=100)` | SHA-256 scope, stable business asset ID, limit 1–200 | Core assessment status and modeled deployment links for that asset |
| `assessment_evidence(scope, assessment_id, limit=100)` | scope, stable assessment ID, limit | Evidence reached only through the recorded assessment → derivation → premise claim → CITES chain |
| `decisions_for_evidence(scope, evidence_id, limit=100)` | scope, stable evidence ID, limit | Decisions whose recorded justifications cite that evidence; dependency only |
| `decision_states(scope, decision_id, historical_scope=None, limit=100)` | current scope, stable decision ID, optional historical scope, limit | Core-produced current and historical statuses side by side |

All four use a read transaction, fixed Cypher, typed labels, parameter binding,
scope-hash validation, and a 1–200 result bound. They do not infer decisions.
Profile and latency checks for these methods:

```powershell
.\.venv\Scripts\python.exe scripts\verify_person3_requirements.py --iterations 20 --warmups 3
```

That command writes `integration/results/requirements-verification.json` and
fails on any required live-DB check.

After the Core accepts and records new events, refresh the materialized scope
from that authoritative ledger cutoff, then load it additively:

```powershell
.\.venv\Scripts\python.exe scripts\refresh_person3_scope.py --scenario veritas --sequence 3 --core-python C:\path\to\python3.12.exe
```

Use the newly accepted Core ledger sequence after an event is appended (the
sequence above replays the pinned development fixture for a smoke check).

The command invokes the pinned Core's `graph-export` and validates/loads the new
scope. Prior cutoff scopes remain intact for history. This is an explicit
refresh handoff; an automatic event-bus subscription is not included because
the package supplies no running Core event endpoint in this workspace. A
repeat refresh of the pinned VERITAS cutoff 3 was exercised using the package's
Python 3.12 environment through WSL; hashes and loaded counts matched, and the
scope remained idempotent. For WSL or another launcher, pass its full command
with `--core-command` instead of `--core-python`.

## Validation evidence

- All 345 package manifest hashes matched.
- Official package schema validation: 419 JSON instances in the P3 archive verified.
- Official D001 adapter validation passed at the pinned D001 fingerprint; all 16 D001 development experiments passed.
- Official VERITAS adapter validation passed at the pinned ontology fingerprint with 753 rule checks and zero rejected. VERITAS demo checks and PREVENT demo exited successfully.
- Exports reproduce the P3 reference-load PREVENT cutoff-5 files byte-for-byte; the loaded scope has 806 nodes and 2,191 edges.
- Loaded scopes: VERITAS cutoff 2 = 751 nodes / 2,034 edges; VERITAS cutoff 3 = 777 / 2,117; PREVENT cutoff 5 = 806 / 2,191. All checked scopes had zero cross-scope edges.
- Workload run: 8 fixed queries, 3 warmups/query, 20 measured iterations/query = 160 measurements, plus 8 PROFILE executions. Every query's row count and output digest matched the unindexed run. Final plans use `NodeIndexSeek` for every workload.
- Requested API verification: all 9 live-database checks passed; four additional API queries ran 20 measured iterations each (80 samples total) plus four PROFILE executions. Outputs were non-empty and matched the pinned synthetic cases: 3 asset assessments, 22 assessment/evidence support rows, 3 distinct decisions for the selected evidence, and one historical/current state comparison. The decision status changed from `SUPPORTED_UNDER_POLICY` at cutoff 2 to `REVIEW_REQUIRED` at cutoff 3, as emitted by Core.

### Latency (milliseconds)

Measured client latency includes complete result consumption. p95 uses nearest rank. These are tiny local synthetic fixtures, one concurrent client, and one warmed run; they are not a production capacity estimate.

| Query | Output rows | Median | p95 |
| --- | ---: | ---: | ---: |
| Q1 | 1 | 1.127 | 1.620 |
| Q2 | 1 | 0.850 | 1.230 |
| Q3 | 3 | 0.912 | 1.851 |
| Q4 | 63 | 2.338 | 2.947 |
| Q5 | 1 | 0.862 | 1.120 |
| Q6 | 1 | 0.922 | 1.578 |
| Q7 | 3 | 0.977 | 1.235 |
| Q8 | 1 | 0.794 | 1.036 |
| All 160 | — | 0.948 | 2.400 |

The pre-index plans used label scans; final plans use indexed seeks. This rerun measured p50 0.948 ms / p95 2.400 ms versus the saved pre-index run at p50 1.761 ms / p95 3.336 ms. These are separate single runs on a small fixture, so the lower observed latency is not a causal performance claim. Repeat on larger representative fixtures before tuning further. Full rows, parameter values, timings, profiles, and scope fingerprints are retained in `integration/results/person3-workloads.json`; pre-index comparison is `integration/results/person3-workloads-preindex.json`.

## Handoff to Person 5

Use the pinned scope manifest, `ontology-map.json`, fixed Cypher and parameter file in `integration/lead-package/person-3/`. The exact applied projection is represented by the lead's `reference-load/load.cypher` plus `graph/person3_profile_indexes.cypher`. Load outputs are in `integration/results/load-*.json`; setup and query API are above. Core is the source of accepted outcomes and reasoning; any future write adapter must implement the supplied, versioned `aion.store` contracts and transaction guarantees at the authenticated application boundary. Do not expose a graph mutation or infer a decision from path connectivity.

## Package references

- [Pinned integration inventory](../integration/lead-package/common/README.md)
- [Person 3 projection specification](../integration/lead-package/person-3/README.md)
- [D001 and VERITAS pins](../integration/lead-package/common/PINS.json)
- [Fixed workloads](../integration/lead-package/person-3/workloads.cypher)
- [Fixed parameters](../integration/lead-package/person-3/workload-parameters.json)

## D004-B NEXUS additive projection

The separately pinned NEXUS package is in `integration/lead-package-d004b/`; its source overlay and release metadata remain under `integration/d004b-source/`. The projection adds immutable scope snapshots for accepted cutoffs 3–13. Each scope retains the D001/NEXUS records, Core-produced combined result, exact combined support assertion IDs, derivation proof references, original cited claims/evidence, and available guardrail lifecycle state. NEXUS RDF terms come from the supplied ontology and contracts; `AionNexusResult`/`AION_LINK` are projection metadata and do not assert exploitability. Core remains authoritative for assessment and decision results.

The fixed read API is `veritas_graph.nexus_reader.NexusReader`:

| Method | Required arguments | Bound |
| --- | --- | --- |
| `combined_assessment(scope, combined_id, limit=20)` | pinned SHA-256 scope and stable combined assessment ID | limit 1–200 |
| `combined_provenance(scope, combined_id, limit=100)` | pinned SHA-256 scope and stable combined assessment ID | limit 1–200 |
| `guardrail_dependencies(scope, guardrail_id, limit=100)` | pinned SHA-256 scope and stable guardrail ID | limit 1–200 |
| `historical_states(combined_id, from_sequence, to_sequence, limit=100)` | stable combined ID and inclusive nonnegative sequence bounds | limit 1–200 |

Queries are fixed, parameterized, read-only, and execute through the driver's read transaction. `graph/nexus_queries/` contains the exact Cypher. Re-export accepted scopes from the isolated pinned source with `scripts/export_nexus_projection.py`, load them with `scripts/load_nexus_projection.py`, and run `scripts/benchmark_nexus_workloads.py --iterations 20 --warmups 3`. No indexes were added for NEXUS. The benchmark reruns four workload PROFILEs, checks all 11 scope counts, and stores client latency samples and output digests in `integration/results/nexus-workloads.json`.

The NEXUS benchmark used 3 warmups and 20 measured iterations per workload (80 timing samples, 4 PROFILE runs, one client). Overall client latency was p50 2.305 ms / p95 22.806 ms. Workload p50/p95 in ms: combined assessment 1.665/2.181 (1 row); combined proof provenance 2.725/3.680 (1 row); guardrail dependencies 1.965/4.302 (1 row); historical states 6.566/25.167 (11 rows). PROFILE showed label scans over the small scope-local fixtures. Provenance initially had a high intermediate fanout (122,423 aggregate PROFILE db hits); separating its support, proof, and citation traversals reduced that to 2,704 while preserving 16 proof IDs, 2 supporting derivation IDs, 90 cited claims, and 12 distinct evidence IDs. Given small synthetic fixture size, no index change was made. Tail latency for historical retrieval reflects the local fixture/run and is not a capacity estimate. Full query plans, per-sample latencies, results, and fingerprints are retained in `integration/results/nexus-workloads.json`.
