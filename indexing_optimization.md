# Neo4j indexing and query optimization

## Index choices

- `Entity.id` uniqueness is the primary stable-ID lookup and global identity
  guard for typed records.
- `Vulnerability.cveId` uniqueness supports exact CVE lookup and prevents
  duplicate vulnerability identifiers.
- `PackageVersion.purl` uniqueness supports exact package-version lookup.
- `Package.normalizedName` range index supports the package-centric queries
  used by the demo. The workbench measures the planner before and after adding
  this property index.
- `ClaimRevision.txFromSeq`, `ClaimRevision.validFrom`, and
  `TemporalEvent.sequence` are range indexes for temporal reconstruction.

Do not index every timestamp, status, or free-text field. Index utility depends
on data volume, predicate selectivity, and actual query plans. Composite indexes
are only useful when the query filters on their indexed fields in the appropriate
leading-property order. Full-text/vector indexes are out of scope because this
subsystem answers explicit relationship and identity questions.

## Experiment procedure

Run `python scripts/neo4j_workbench.py experiment`. It profiles an exact lookup
by `Package.normalizedName` before and after creating the `package_normalized_name`
index, then saves the actual planner output to
`docs/indexing-experiment-results.json`. Use `EXPLAIN` when only a plan is needed;
`PROFILE` executes the query and reports actual rows, DB hits, page cache, and
operator details. The Python workbench reports DB hits and index use from the
profile tree.

The fixture is intentionally small. Its latency is not a meaningful performance
benchmark: startup, cache warmth, and runtime overhead dominate. Treat the
experiment as evidence that the planner can use the intended access path, not as
a throughput claim. For a real benchmark, generate a controlled, documented
dataset at multiple sizes, warm the cache consistently, run repeated trials,
compare medians and plan/DB-hit counts, and preserve fixture hashes.

## Results

On the local Neo4j 5.26.35 instance, the experiment used 5,000 synthetic package
probe nodes and one exact-name lookup. Before the property index, the plan used
`NodeByLabelScan` plus a filter; PROFILE reported 5,000 filter DB hits and 5,001
label-scan DB hits (10,002 total across the tree). After adding the range index,
the plan used `NodeIndexSeek` and PROFILE reported 2 seek DB hits (3 total
including projection). Both executions returned the same probe ID. The single
observed result-available times were 25 ms before and 6 ms after, but these are
not benchmark claims; this one small fixture/run does not establish production
latency improvements. Full raw plans and per-operator counts are in
[`docs/indexing-experiment-results.json`](docs/indexing-experiment-results.json).

The experiment also creates a `Package.normalizedName` range index for the
application query library. CVE and package URL uniqueness constraints already
provide indexed equality lookups. Validate all choices with realistic source
data and repeated measurements before tuning further.
