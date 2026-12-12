# Lead architect scenario mapping for the graph adapter

Source: the supplied lead architect notes, especially the five example cases and the locked D002/D003 direction. These are scenario descriptions, not a validated fixture bundle or approved ontology/API contract. Identifiers in backticks below are scenario names or predicate labels exactly as written in the notes; the ontology owner must map them to canonical D001/VERITAS IDs before loading.

## Demonstration order

| Scenario | Graph view exercised | What this projection can report | What it must not conclude |
| --- | --- | --- | --- |
| Case 4, primary: orders API and WAF state changes from `t1` to `t2` | Valid-time exposure view; evidence provenance; changed-evidence to decision dependency; historical/current decision revision | Modeled `PROTECTS`/control assertions, evidence and recorded Core decision states at each cutoff; candidate decisions to review as recorded by Core | WAF inactivity or path connectivity proves exploitation, or graph recalculates `REVIEW_REQUIRED` itself |
| Case 2, cross-service: checkout API to internal PDF worker to billing role/payment DB | Bounded multi-hop modeled exposure and business-asset relevance | The accepted, evidence-backed modeled path and source claims | `CAN_REACH` establishes exploitability or a confirmed breach |
| Case 5, conflicting advisories: auth library versions and OAuth configuration | Evidence/provenance lookup and dependencies of an assessment | Separate source evidence, scope/configuration and any Core-recorded conflict outcome | Different version ranges alone prove a material contradiction; choose one source without Core policy |

Cases 1 and 3 remain supporting scenarios. They do not displace the agreed Case 4 centerpiece and Case 2/5 supporting cases. The architect’s corrective notes say to distinguish version/product/configuration scope, treat connectivity and control presence as prerequisites rather than proof, preserve valid risk exceptions, and present synthetic vulnerabilities only as synthetic.

## Graph adapter boundary

The adapter can project typed source assertions and read their provenance. AION Core owns validation, temporal truth maintenance, proof selection, exposure/risk assessment, and decision reassessment. Graph reads expose support/dependency paths only. In particular, a disabled control invalidates a stated assumption only if the accepted Core event and rule outcome say so; it does not produce `CONFIRMED_EXPLOITABLE` by itself.

The case notes do not provide exact ontology fingerprints, accepted event records, stable IDs, evidence payloads, or canonical expected results. Person 2’s frozen shared enterprise fixture and the D001/VERITAS contract package are still needed to turn these maps into executable integration cases and measured workload samples.
