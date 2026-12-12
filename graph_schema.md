# Preliminary property-graph schema

This graph is a local, rebuildable query projection. It does not define the
cybersecurity ontology and does not replace AION Core or the not-yet-received
GENESIS storage contract. Person 1 owns the ontology. All records use stable IDs;
the current model is for review with that owner.

```mermaid
graph LR
  App[Application] -->|DEPENDS_ON| Pkg[Package]
  App -->|STORED_IN| Repo[Repository]
  Pkg -->|DEPENDS_ON| Pkg2[Package]
  Pkg -->|HAS_VERSION| Ver[PackageVersion]
  Vuln[Vulnerability] -->|AFFECTS| Ver
  Adv[Advisory] -->|DESCRIBES| Vuln
  Adv -->|REPORTED_BY| Src[Source]
  Adv -->|CLAIMS_AFFECTED_RANGE| Pkg
  Claim[Claim] -->|HAS_REVISION| Rev[ClaimRevision]
  Claim -->|ABOUT| Subject[Subject entity]
  Rev -->|SUPPORTED_BY, ordered| Ev[Evidence]
  Event[TemporalEvent] -->|AFFECTS| Rev
```

## Nodes and properties

| Label | Working properties |
| --- | --- |
| `Application` | `id`, `name`, deployment/environment identifiers |
| `Repository` | `id`, host, namespace/path |
| `Package` | `id`, ecosystem, display name, normalized name |
| `PackageVersion` | `id`, version, package URL (`purl`), optional source snapshot |
| `Vulnerability` | `id`, CVE identifier, title/summary |
| `Advisory` | `id`, source record ID, published and modified instants |
| `Source` | `id`, name, source kind |
| `Evidence` | `id`, source/record/snapshot IDs, source timestamps, retrieval instant, payload reference/hash |
| `Claim` | Stable logical assertion ID |
| `ClaimRevision` | Revision ID, predicate, status, valid-time bounds, transaction sequence, ontology pin, range/qualifications |
| `TemporalEvent` | Event ID, commit sequence, attempted/committed instants, actor, event kind |

Every typed domain node also carries `:Entity`, allowing the preliminary
`entity_id_unique` constraint to enforce globally unique IDs. Additional CVE ID
and package URL uniqueness constraints protect natural lookup keys. Domain
relationships (`DEPENDS_ON`, `HAS_VERSION`, `AFFECTS`, etc.) are query
projections; each temporal assertion carries `claimId` and `revisionId`, status,
transaction sequence, valid-time bounds, evidence IDs, and source IDs where
relevant. The corresponding `ClaimRevision` and `Evidence` nodes retain the
recorded history and provenance. Derived edges must be rebuildable from those
records once the contract event semantics are known.

## Temporal and provenance rules

- Source publication, source modification, source observation, retrieval, and
  trusted AION transaction time are separate fields. Do not substitute source
  timestamps for commit time.
- Revisions are retained with increasing `txFromSeq`; withdrawals and
  supersessions are new statuses/revisions/events, not destructive deletion.
- `validFrom`/`validTo` represent world validity; `txFromSeq` and the query's
  `txCutoff` represent what the system had recorded at a transaction snapshot.
- Keep every source's affected range and evidence link independently. A
  disagreement query reports both sources; it does not choose a winner.
- `Evidence.payloadRef` should point to immutable local/approved storage. Source
  authenticity and semantic entailment are not established by graph validation.
- Ordered evidence is represented by `SUPPORTED_BY.ordinal`; projected
  relationship `evidenceIds` preserve convenient query references.

## Assumptions to revisit after GENESIS and ontology review

1. The graph is a projection, not the authoritative store.
2. Labels/predicates are provisional and must align with Person 1's ontology.
3. Affected version ranges are opaque source claims in the demo, not a range
   parser or proof that a release is affected.
4. `txFromSeq` is a placeholder until the event schema defines canonical
   sequences and replay behavior.
5. Stable ID constraints do not implement equality-checked retry semantics,
   atomic multi-record admission, or consistent snapshot guarantees.
6. Unknown validity, trust policy, ontology versioning, and v4 proof fields must
   follow the eventual contracts exactly.
