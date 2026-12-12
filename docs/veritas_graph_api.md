# VERITAS graph adapter handoff (provisional)

This local projection consumes accepted AION Core event outcomes and copies D001/VERITAS ontology identifiers verbatim. It defines no ontology and performs no risk or entailment reasoning. It is explicitly **not** the final `aion.store` protocol and must be mapped to the authoritative package before integration. The D001/VERITAS/PREVENT sources were not attached to this workspace yet. Use phase one to confirm only the validated D001 projection. Decision-assurance and PREVENT fields, indexes, and event mappings remain unfinalized scaffolding for phase two. Connectivity reports modeled assertions only; it does not prove reachability, exploitability, impact, or safety.

## Local setup

Neo4j Community 5.26.35 and Python driver 6.4.1 are installed locally in the workspace environment. Configure `.env` from `.env.example`, start the local service with `scripts/start.ps1`, and run:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\veritas_admin.py init
```

To stop it use `scripts/stop.ps1`. The schema creates one uniqueness constraint for namespaced projection IDs and composite lookup indexes. `init` is repeatable.

## Write contract

The provisional-only payload carrier is described by [veritas_graph_projection.v0.schema.json](../schemas/veritas_graph_projection.v0.schema.json); it is not the promised official event contract. The local validator is `veritas_graph.projector.validate_batch`, and its offline CLI is `python scripts/veritas_admin.py validate path\to\batch.json`. It explicitly rejects decision records until phase-two contracts are approved. Do not use this mapping as proof of SHACL or Core acceptance. Once the package arrives, validate against its official schemas/reference store, adapt the D001 projector, then write accepted outcomes with `Neo4jProjector(driver).apply_accepted_batch(batch)`. `initialize()` installs only D001-neutral projection-level indexes/constraints; decision-specific indexes are deliberately deferred. There is no reader write API.

Namespaced internal keys are `entity:<source ID>`, `evidence:<source ID>`, `claim:<source ID>`, `claim_revision:<revision ID>`, `core_decision:<decision ID>`, `decision_revision:<revision ID>`, and equivalent derivation/event IDs. Source IDs are retained unmodified in `sourceId`. Generic `ProjectionRecord` nodes avoid manufacturing D001/VERITAS class labels. Ontology class and predicate IDs are opaque values supplied by the ontology adapter.

## Read API

All return lists of dictionaries, use constant Cypher files, and pass parameters separately. Every query is bounded by limit `1..500`; dependency traversal is at most 6 hops, exposure traversal at most 5. Exposure query additionally requires exact ontology class/predicate/pin filters and a transaction cutoff and valid instant.

```python
reader.modeled_exposures(asset_id, asset_class_ids, exposure_class_ids,
    predicate_ids, ontology_pins, tx_cutoff, valid_at, max_hops=3, limit=100)
reader.assessment_evidence(assessment_id, tx_cutoff, limit=100)
reader.decisions_for_evidence(evidence_id, tx_cutoff, limit=100)
reader.decision_states(decision_id, tx_cutoff=None, limit=100)
```

Query files: `veritas_graph/queries/{modeled_exposures,assessment_evidence,decisions_for_evidence,decision_states}.cypher`. State queries return recorded Core state and pins; dependency queries return recorded dependencies, never recompute or change a decision. Historical views filter by transaction sequence and modeled assertions by valid time. Event replay should be tested against Core canonical exports before production use.

## Tests and profiling

Run `python -m unittest discover -s tests -v`. The suite verifies validation, opaque ontology IDs, stable ID constraints, read-only query text, and traversal caps. It does not substitute local demo graph data for shared enterprise fixtures.

Create a pinned workload manifest using [the benchmark methodology](veritas_benchmark_methodology.md) and [its v0 manifest schema](../schemas/veritas_benchmark_manifest.v0.schema.json), populated from the verified fixture package. Then run:

```powershell
.\.venv\Scripts\python.exe scripts/profile_veritas_workloads.py path\to\shared-workloads.json
```

The runner validates the fixed operation IDs and parameter bounds, warms each sample, records repeated elapsed latency, row counts, server timings and a structured Neo4j `PROFILE` tree. D001 phase permits only exposure and assessment evidence. Decision/PREVENT queries are reserved for phase two. No actual workload profile or latency claim is reported until the authoritative D001 package and fixtures are run through it.

## Person 5 integration dependencies

The lead architect will provide a versioned package with authoritative D001 ontology/SHACL, accepted Core event contracts and validated fixture data. Phase one then binds and verifies D001 claims/evidence and runs the D001 workload. Phase two waits for the approved VERITAS/PREVENT decision and guardrail extensions before finalizing those projections and profiling decision queries. Existing generic demo files and scenario prose are not validated fixture data.
