# VERITAS projection validation and query benchmark

## Integration phases

**Phase 1 — verified D001:** validate official ontology pins, SHACL and accepted Core records against the supplied package; build/rebuild Neo4j from that validated state; run only `modeled_exposures` and `assessment_evidence` workload samples. Do not add domain classes or predicates in Neo4j.

**Phase 2 — VERITAS/PREVENT:** after approved extensions arrive, map their decision, assumption, guardrail and event records through the authoritative contracts. Then enable `decisions_for_evidence` and `decision_states` samples using the approved schema and expected outputs. The runner rejects phase-2 manifests unless explicitly passed `--enable-veritas-prevent`. Current query files and the v0 decision carrier are scaffolding only; no additional decision/PREVENT graph schema or index is finalized here.

The Neo4j projection is disposable and rebuildable from validated Core state. Core remains authoritative for evidence validation, reasoning, truth maintenance, decisions and reassessment. Profiled graph paths report modeled relationships and provenance, not exploitability or a new decision.

## Validate a projection batch

The currently available validator is explicitly provisional and does not replace CORTEX, SHACL or Core contract validation:

```powershell
.\.venv\Scripts\python.exe scripts\veritas_admin.py validate path\to\batch.json
```

It performs local shape, accepted-event, uniqueness-within-batch, evidence-reference and modeled-edge checks without connecting to Neo4j or writing data. Once the authoritative package arrives, run its SHACL/reference-store validation first, then replace or bind this boundary validator to the official schemas and diagnostics. Preserve the original package files and their hashes with each benchmark run.

## Workload manifest

Use [veritas_benchmark_manifest.v0.schema.json](../schemas/veritas_benchmark_manifest.v0.schema.json). The manifest pins its exact fixture SHA-256, ontology versions, Core/adapter contract versions and each stable sample ID. Each sample selects a fixed query operation and parameters; raw Cypher is rejected. D001 phase permits only exposure and assessment-evidence reads. Decision dependency and state reads require `phase: veritas_prevent` and are held for phase two. Optional expected row counts are checked on every iteration and mismatches are recorded in the results artifact and cause a non-zero exit.

The current manifest is the runner’s small adapter contract, not an AION contract. Regenerate it from the validated fixture package instead of hand-editing it. Keep Case 2 exposure, Case 4 temporal state/evidence, Case 5 evidence/provenance, and negative controls as separate named samples where supported by the final approved query API. Do not use the architect’s narrative labels as ontology IDs.

## Run and report

```powershell
.\.venv\Scripts\python.exe scripts\profile_veritas_workloads.py path\to\pinned-workloads.json `
  --warmups 3 --iterations 20 --seed 73021 `
  --output docs\veritas-profile-results.json
```

The runner checks manifest shape, fixed operation/phase, exact parameter sets and traversal/row limits before connecting. It records the manifest hash, fixture and ontology/contract pins, Python/platform, Neo4j edition/version/database, sample count, measurement count, result-row counts, and expected-count checks. Warmups are excluded. It measures client wall time through full result consumption, and records the Neo4j `result_available_after` and `result_consumed_after` times separately. It reports mean, median and nearest-rank p95 with raw samples. One additional `PROFILE` execution per sample is excluded from latency statistics; its operator tree records operator names, rows, DB hits, page-cache hits/misses and operator time where Neo4j exposes them.

Execution is single-client and serial with deterministic shuffled sample order per round. Run against an unchanged, pinned fixture on an otherwise idle local database; report machine/runtime details alongside results. These measurements characterize the supplied fixture and query mix only, not production scale. Compare phases only when query samples, fixture snapshots, pins and Neo4j/runtime settings are stated. No benchmark result is claimed until the authoritative package has been delivered and this runner has processed its real fixtures.
