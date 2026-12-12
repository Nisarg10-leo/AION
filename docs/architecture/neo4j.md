# Preliminary Neo4j graph projection

## AION Core and subsystem boundary

The supplied architect handoff identifies Krish Mehan as Lead Architect, Core
Intelligence Engineer, and Research Lead. It reports GENESIS, CORTEX, MNEMOSYNE,
and SYNAPSE complete through milestone 003 (`d172607`); PLASTICITY is in
development, while HOMEOSTASIS, COGNITION, and INTERVENTION are upcoming. The
handoff reports 322 passing tests, 21 schemas, and 26 controlled experiments.
These are upstream-reported figures; AION Core source and tests are not included
in this checkout and have not been independently verified here.

This workstream owns the Neo4j graph projection and domain query infrastructure
for the cybersecurity application. It consumes validated records, snapshots,
and temporal/reasoning contracts from AION Core. It must not reimplement CORTEX
validation, MNEMOSYNE temporal reconstruction, or SYNAPSE reasoning/truth
maintenance. Neo4j is not a competing authoritative store. Keep this mapping
provisional until checked against the actual versioned contracts and source
snapshot, which are not present in this workspace yet.

The graph is a projection, not the finalized `aion.store` adapter. Integrate
against supplied schemas, examples, `TEAM_INTEGRATION.md`, and relevant
architecture/contract documents. Preserve v1-v3 wire formats and use v4 only for
opt-in SYNAPSE interfaces. Never infer fields or event semantics from this
preliminary mapping where they differ from the contracts.

## Local database

The verified local setup uses Neo4j Community 5.26.35 from the official Windows
archive under `%LOCALAPPDATA%\AION\neo4j`, with the existing Java 21 runtime.
Run setup once, then start/stop without installing a Windows service or requiring
administrator rights:

```powershell
.\scripts\setup.ps1
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\scripts\start.ps1
.\scripts\stop.ps1
```

The active local database listens on `bolt://127.0.0.1:7687` and
<http://localhost:7474>; its data persists beneath the per-user installation
directory. Credentials live in ignored `.env`. `compose.yaml` remains an
optional Docker-based route and pins the Neo4j 5.26 Community line.

## Projection model (provisional)

- `Entity {id, type, properties}` is a stable-ID subject or object projection.
- `Evidence {id, sourceId, recordId, snapshotId, sourceObservedAt,
  sourcePublishedAt, sourceModifiedAt, retrievedAt, payloadRef}` is immutable
  source attribution. Keep source times separate from trusted commit time; store
  large/raw payloads by reference.
- `Claim {id}` is the stable logical claim identity. Each immutable
  `ClaimRevision {id, predicate, objectValue, status, validFrom, validTo,
  validityUnknown, txFromSeq, txToSeq, ontologyVersion}` is attached with
  `(:Claim)-[:HAS_REVISION]->(:ClaimRevision)`. Revision updates follow the
  supplied temporal event contract.
- `(:Claim)-[:ABOUT]->(:Entity)` anchors the subject; object-entity claims may
  use `(:ClaimRevision)-[:RELATES_TO {predicate}]->(:Entity)`. Literal objects
  remain on the revision. `(:ClaimRevision)-[:SUPPORTED_BY]->(:Evidence)`
  retains ordered evidence IDs via `ordinal` on the edge.
- `TemporalEvent {id, sequence, attemptedAt, committedAt, actor, ontologyVersion}`
  and `(:TemporalEvent)-[:AFFECTS]->(:ClaimRevision)` are candidate projection
  concepts. Preserve event identity and semantics; rebuild derived views from
  history and pins where the contracts require it.
- `Conclusion {id}` and `Derivation {id, rulePin, ontologyVersion, context}`
  are candidate SYNAPSE projection concepts. Preserve stable IDs, recorded
  edges, context, qualifications, and proof traversal metadata exactly as v4
  contracts define them.

Use native relationship types for structural links and a `predicate` property
for domain predicates. Never construct Cypher labels, relationship types, or
property keys from untrusted input. Uniqueness constraints provide stable
identity, not equality-checked idempotency: the application must compare
immutable payloads on retries and reject mismatches using contract validation.
Imported statuses do not authorize mutations.

## Query and indexing notes

`graph/schema.cypher` adds uniqueness constraints for stable IDs and modest range
indexes for temporal sequence/time filters. Neo4j selects eligible indexes
automatically; composite indexes help when query predicates cover their indexed
fields, so avoid speculative indexes until representative data exists. Use
`EXPLAIN` for plans without execution and `PROFILE` on representative fixtures to
compare rows, DB hits, index use, and latency. Keep start nodes selective (stable
ID), filter by transaction cutoff and valid instant early, cap traversal depth,
allowlist predicates, return bounded rows, and parameterize all values. Do not
add vector indexes absent a measured semantic retrieval need.

Files under `graph/queries` are examples, not stable public APIs.
`claims_for_entity_at_context.cypher` illustrates transaction-time and valid-time
filtering. `multi_hop_supported_paths.cypher` illustrates bounded relationship
traversal and evidence references. Exact event semantics, equality-retry rules,
consistent-read guarantees, and result DTOs must match supplied GENESIS
contracts before finalizing an `aion.store` adapter. Graph research can proceed
against synthetic fixtures and a local reference store while the contract source
is brought into this checkout.
