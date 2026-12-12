# AION team integration context

## Ownership and status

Krish Mehan is the Lead Architect, Core Intelligence Engineer, and Research
Lead. He owns the reusable AION Core, its contracts, architectural invariants,
integration decisions, and core research programme.

The architect-provided handoff reports these milestones complete through 003 —
SYNAPSE:

| Milestone | Capability | Reported status |
| --- | --- | --- |
| GENESIS | Architecture and integration contracts | Complete |
| CORTEX | Semantic kernel, ontology registry, validation, adapter conformance | Complete |
| MNEMOSYNE | Bitemporal history, immutable events, revisions, retractions, reconstruction | Complete |
| SYNAPSE | Typed rules, grounded derivations, truth maintenance, proof explanations | Complete |
| PLASTICITY | Algorithmic candidate ontology generation and evaluation | In development |
| HOMEOSTASIS | Evolution governance and activation | Upcoming |
| COGNITION | Evidence-backed context compilation | Upcoming |
| INTERVENTION | Core experimental infrastructure | Upcoming |

The handoff cites commit `d172607`, 322 passing tests, 21 versioned schemas, and
26 controlled experiments. These are reported from the architect's supplied
note and have not been independently verified in this application workspace.
The AION Core source snapshot and referenced contracts must accompany
integration; Markdown handoffs alone are not executable APIs.

## Applied cybersecurity workstreams

The team builds the first AION application: defensive cybersecurity and software
ecosystem intelligence, with evidence-backed vulnerability impact analysis.
Application work consumes AION Core; it does not recreate semantic validation,
temporal reconstruction, logical reasoning, or truth maintenance.

| Workstream | Consumes from AION Core | Owns in the application |
| --- | --- | --- |
| Domain ontology | Ontology contracts and CORTEX validation | Cybersecurity ontology, domain constraints, and rules |
| Data engineering | Entity, claim, evidence, and temporal contracts | OSV/GHSA/NVD/CWE ingestion, normalization, provenance |
| Graph infrastructure | Validated records, snapshots, event and reasoning contracts | Neo4j projection, indexes, fixed Cypher queries |
| Context engineering | Semantic identifiers, diagnostics, reasoning interfaces | Cybersecurity intent recognition and ambiguity resolution |
| Agent engineering | SYNAPSE conclusions, evidence, explanations | Vulnerability workflows and LLM tool calling |
| Evaluation and red team | Reasoning outputs, history, protocols | Independent benchmarks, baselines, adversarial evaluation |

## Neo4j workstream boundary

Neo4j is a queryable projection of validated AION knowledge, not an independent
source of truth. The implementation should:

- Preserve stable entity, evidence, claim, revision, event, conclusion, and
  derivation IDs as their contract versions specify.
- Preserve source attribution and source timestamps separately from trusted
  transaction times; retain revision history and original evidence references.
- Rebuild derived views from temporal history and explicit ontology/rule pins
  where MNEMOSYNE/SYNAPSE contracts require it.
- Implement the eventual `aion.store` protocols with stable-ID uniqueness,
  equality-checked retries, consistent read views, and fixed parameterized
  queries.
- Validate at the application boundary and return contract result types; schema
  validity alone does not establish factual truth.
- Use synthetic fixtures and the local reference store for contract checks.

The preliminary schema and queries in `graph/` remain research notes. Person 3
has now received and validated the lead's versioned D004-A package in
`integration/lead-package/`. The current scoped graph export follows the
package's `person-3/README.md`, ontology maps, and generated load files. It does
not finalize a generic store interface or change Core event semantics. For the
actual setup, validation evidence, workload contract, profiles, timings, and
Person 5 instructions, see [`docs/person3-handoff.md`](docs/person3-handoff.md).

## First integration checkpoint

The graph workstream's initial executable checkpoint is to import a small
validated sample batch into local Neo4j and execute three fixed queries. Use
synthetic contract fixtures first, then normalized cybersecurity records while
preserving their source IDs, snapshot IDs, evidence IDs, statuses, and separate
source timestamps. Report the adapter as an actual contract integration only
after running it against the supplied AION source/contracts and checking behavior
against the local reference store.

### VERITAS graph checkpoint (Person 3)

The two-phase handoff package has arrived. Official D001 and VERITAS adapter
validation passed; the D001 development experiments and VERITAS/PREVENT demos
passed. Person 3 loaded the pinned synthetic VERITAS cutoff-2/cutoff-3 and
PREVENT cutoff-5 graph scopes into local Neo4j Community 5.26.35. The eight
lead-supplied queries were run 20 times each and profiled. Query-specific
`(scope,id)` indexes were added after initial plans showed label scans; all
final plans use `NodeIndexSeek`, while output row counts and digests remained
stable. Measured small-fixture p50/p95 did not improve, and no speedup is
claimed. Projection connectivity is never proof of exploitability. See the
[Person 3 handoff](docs/person3-handoff.md) for exact reproducible commands,
contracts, result artifacts, and limitations. This remains a rebuildable
projection; the authenticated application boundary owns write authorization,
and any future general `aion.store` implementation must follow the versioned
contracts directly.
