# Temporal data and provenance experiment

## Experiment setup

`graph/fixtures/synthetic_demo.cypher` creates a fictional vulnerability with
two advisory sources reporting different affected-version ranges. It records
source publication/modification/retrieval times, evidence IDs, and immutable
claim revisions/events at transaction sequences 1, 2, and 3. One vendor claim is
later withdrawn without rewriting its original accepted revision. A
`TemporalEvent` node points to each revision. The scenario tests whether a query can:

1. Return only the original accepted vendor revision at cutoff 1 and show its
   later withdrawal when querying through cutoff 3; the separate registry claim
   is recorded at sequence 2.
2. Preserve both conflicting source ranges and their evidence.
3. Retrieve advisory publication/modification times separately.
4. Show revision and event history without deleting the earlier assertion.

Run `python scripts/neo4j_workbench.py seed` followed by `suite`; the query
library includes conflict (`Q08`) and history (`Q09`) queries. All fixture facts
are synthetic and deliberately use CVE-2099-0001.

## Observed behavior and limits

The fixture demonstrates that graph traversal can retain and return the two
source-specific claims and their evidence IDs. Q09 returned one accepted
revision at cutoff 1 and both the accepted and withdrawn revisions at cutoff 3.
Q08 returned both disagreeing source ranges. A transaction cutoff filters
revisions by recorded sequence, while valid-time properties remain separate.
This is a structural experiment only: it does not resolve
whether either source is trustworthy or whether either range is semantically
correct.

The demo's `txFromSeq` and edge projection are placeholders. The final event
identity, attempt/commit timestamps, replay order, unknown-validity policy,
revision/retraction semantics, and consistent read cutoff must come from
MNEMOSYNE/GENESIS contracts. Do not make mutable `txToSeq` closure the canonical
history unless those contracts require it. Rebuild projection edges from the
immutable event/revision history and retain the original evidence references.

`AFFECTS` means that a source assertion is represented; it is not by itself a
proof of exploitability. Q10 intentionally labels upgrade options
`unverified_candidate`; absence of an affected edge is not proof of safety.
