// @query Q01 create_dependency
// Idempotently project a validated application dependency assertion.
MERGE (a:Entity:Application {id: $appId})
SET a.name = $appName
MERGE (p:Entity:Package {id: $packageId})
SET p.name = $packageName, p.normalizedName = $normalizedName, p.ecosystem = $ecosystem
MERGE (a)-[r:DEPENDS_ON {claimId: $claimId, revisionId: $revisionId}]->(p)
SET r.status = $status, r.txFromSeq = $txFromSeq, r.validFrom = datetime($validFrom),
    r.evidenceIds = $evidenceIds, r.sourceIds = $sourceIds
RETURN a.id AS applicationId, p.id AS packageId, r.claimId AS claimId, r.revisionId AS revisionId;

// @query Q02 vulnerabilities_for_package
// List vulnerabilities affecting package versions at a bitemporal context.
MATCH (p:Package {normalizedName: $normalizedName})-[:HAS_VERSION]->(pv:PackageVersion)
      <-[a:AFFECTS]-(v:Vulnerability)
WHERE a.status = 'accepted' AND a.txFromSeq <= $txCutoff
  AND (a.validFrom IS NULL OR a.validFrom <= datetime($validAt))
  AND (properties(a)['validTo'] IS NULL OR datetime($validAt) < properties(a)['validTo'])
RETURN DISTINCT p.normalizedName AS package, pv.version AS affectedVersion,
       v.cveId AS vulnerabilityId, a.evidenceIds AS evidenceIds
ORDER BY vulnerabilityId, affectedVersion;

// @query Q03 affected_package_versions
// Enumerate the package versions associated with one vulnerability.
MATCH (v:Vulnerability {cveId: $cveId})-[a:AFFECTS]->(pv:PackageVersion)<-[:HAS_VERSION]-(p:Package)
WHERE a.status = 'accepted' AND a.txFromSeq <= $txCutoff
  AND (a.validFrom IS NULL OR a.validFrom <= datetime($validAt))
  AND (properties(a)['validTo'] IS NULL OR datetime($validAt) < properties(a)['validTo'])
RETURN DISTINCT v.cveId AS vulnerabilityId, p.normalizedName AS package,
       pv.version AS version, pv.purl AS purl, a.evidenceIds AS evidenceIds
ORDER BY package, version;

// @query Q04 applications_for_vulnerability
// Find direct application dependencies that resolve to an affected version.
MATCH (app:Application)-[d:DEPENDS_ON]->(p:Package)-[:HAS_VERSION]->(pv:PackageVersion)
      <-[a:AFFECTS]-(v:Vulnerability {cveId: $cveId})
WHERE d.status = 'accepted' AND a.status = 'accepted'
  AND d.txFromSeq <= $txCutoff AND a.txFromSeq <= $txCutoff
  AND (d.validFrom IS NULL OR d.validFrom <= datetime($validAt))
  AND (a.validFrom IS NULL OR a.validFrom <= datetime($validAt))
  AND (properties(d)['validTo'] IS NULL OR datetime($validAt) < properties(d)['validTo'])
  AND (properties(a)['validTo'] IS NULL OR datetime($validAt) < properties(a)['validTo'])
RETURN DISTINCT app.id AS applicationId, app.name AS application,
       p.normalizedName AS package, pv.version AS affectedVersion,
       v.cveId AS vulnerabilityId, d.evidenceIds + a.evidenceIds AS evidenceIds
ORDER BY applicationId;

// @query Q05 transitive_dependency_paths
// Bounded transitive dependency walk; never accept unbounded user-supplied depth.
MATCH path=(app:Application {id: $applicationId})-[:DEPENDS_ON*1..5]->(p:Package)
      -[:HAS_VERSION]->(pv:PackageVersion)<-[a:AFFECTS]-(v:Vulnerability)
WHERE all(dep IN relationships(path) WHERE dep.status = 'accepted' AND dep.txFromSeq <= $txCutoff
          AND (dep.validFrom IS NULL OR dep.validFrom <= datetime($validAt))
          AND (properties(dep)['validTo'] IS NULL OR datetime($validAt) < properties(dep)['validTo']))
  AND a.status = 'accepted' AND a.txFromSeq <= $txCutoff
  AND (a.validFrom IS NULL OR a.validFrom <= datetime($validAt))
  AND (properties(a)['validTo'] IS NULL OR datetime($validAt) < properties(a)['validTo'])
RETURN DISTINCT v.cveId AS vulnerabilityId, p.normalizedName AS package,
       pv.version AS affectedVersion,
       [n IN nodes(path) | coalesce(n.name, n.normalizedName, n.version, n.cveId, n.id)] AS path,
       reduce(ids = coalesce(a.evidenceIds, []), rel IN relationships(path) |
         reduce(acc = ids, evidenceId IN coalesce(rel.evidenceIds, []) |
           CASE WHEN evidenceId IN acc THEN acc ELSE acc + evidenceId END)) AS evidenceIds
ORDER BY vulnerabilityId, package;

// @query Q06 advisories_for_vulnerability
// Retrieve advisories, descriptions and publication/modification source dates.
MATCH (ad:Advisory)-[:DESCRIBES]->(v:Vulnerability {cveId: $cveId})
RETURN ad.id AS advisoryId, v.cveId AS vulnerabilityId,
       ad.publishedAt AS publishedAt, ad.modifiedAt AS modifiedAt
ORDER BY modifiedAt DESC;

// @query Q07 reporting_sources
// Return the source node and evidence references behind an advisory.
MATCH (ad:Advisory)-[:DESCRIBES]->(v:Vulnerability {cveId: $cveId})
MATCH (ad)-[:REPORTED_BY]->(s:Source)
OPTIONAL MATCH (ad)-[r:CLAIMS_AFFECTED_RANGE]->(p:Package)
RETURN ad.id AS advisoryId, s.id AS sourceId, s.name AS source,
       r.affectedRange AS affectedRange, r.evidenceIds AS evidenceIds
ORDER BY sourceId;

// @query Q08 conflicting_affected_ranges
// Surface disagreeing source range claims; disagreement is not auto-resolved.
MATCH (ad1:Advisory)-[:DESCRIBES]->(v:Vulnerability {cveId: $cveId})
MATCH (ad2:Advisory)-[:DESCRIBES]->(v)
MATCH (ad1)-[r1:CLAIMS_AFFECTED_RANGE]->(p:Package)<-[r2:CLAIMS_AFFECTED_RANGE]-(ad2)
WHERE r1.affectedRange <> r2.affectedRange
  AND r1.status = 'accepted' AND r2.status = 'accepted'
  AND r1.txFromSeq <= $txCutoff AND r2.txFromSeq <= $txCutoff
  AND (r1.validFrom IS NULL OR r1.validFrom <= datetime($validAt))
  AND (r2.validFrom IS NULL OR r2.validFrom <= datetime($validAt))
  AND (properties(r1)['validTo'] IS NULL OR datetime($validAt) < properties(r1)['validTo'])
  AND (properties(r2)['validTo'] IS NULL OR datetime($validAt) < properties(r2)['validTo'])
  AND ad1.id < ad2.id
MATCH (ad1)-[:REPORTED_BY]->(s1:Source)
MATCH (ad2)-[:REPORTED_BY]->(s2:Source)
RETURN v.cveId AS vulnerabilityId, p.normalizedName AS package,
       s1.name AS source1, r1.affectedRange AS range1, r1.evidenceIds AS evidence1,
       s2.name AS source2, r2.affectedRange AS range2, r2.evidenceIds AS evidence2
ORDER BY package;

// @query Q09 historical_claim_revisions
// Show append-only revisions at/before transaction cutoff with provenance.
MATCH (c:Claim {id: $claimId})-[:HAS_REVISION]->(r:ClaimRevision)
WHERE r.txFromSeq <= $txCutoff
OPTIONAL MATCH (r)-[:SUPPORTED_BY]->(e:Evidence)
WHERE e.sourceId IN r.sourceIds
RETURN c.id AS claimId, r.id AS revisionId, r.predicate AS predicate,
       r.status AS status, r.txFromSeq AS recordedSequence,
       r.recordedAt AS recordedAt, r.affectedRange AS affectedRange,
       r.sourceIds AS sourceIds,
       collect(DISTINCT {id: e.id, sourceId: e.sourceId, recordId: e.recordId,
                         snapshotId: e.snapshotId, observedAt: e.sourceObservedAt,
                         publishedAt: e.sourcePublishedAt, modifiedAt: e.sourceModifiedAt,
                         retrievedAt: e.retrievedAt}) AS evidence
ORDER BY recordedSequence, revisionId;

// @query Q10 upgrade_candidates
// Suggest other known versions with no recorded AFFECTS edge; this is not proof
// of safety and must not be reported as such by downstream agents.
MATCH (app:Application)-[d:DEPENDS_ON]->(p:Package)-[:HAS_VERSION]->(current:PackageVersion)
      <-[a:AFFECTS]-(v:Vulnerability {cveId: $cveId})
MATCH (p)-[:HAS_VERSION]->(candidate:PackageVersion)
WHERE d.status = 'accepted' AND d.txFromSeq <= $txCutoff
  AND a.status = 'accepted' AND a.txFromSeq <= $txCutoff
  AND (d.validFrom IS NULL OR d.validFrom <= datetime($validAt))
  AND (a.validFrom IS NULL OR a.validFrom <= datetime($validAt))
  AND (properties(d)['validTo'] IS NULL OR datetime($validAt) < properties(d)['validTo'])
  AND (properties(a)['validTo'] IS NULL OR datetime($validAt) < properties(a)['validTo'])
  AND current <> candidate
  AND NOT EXISTS { MATCH (v)-[other:AFFECTS]->(candidate)
                   WHERE other.status = 'accepted' AND other.txFromSeq <= $txCutoff
                     AND (other.validFrom IS NULL OR other.validFrom <= datetime($validAt))
                     AND (properties(other)['validTo'] IS NULL OR datetime($validAt) < properties(other)['validTo']) }
RETURN DISTINCT app.id AS applicationId, p.normalizedName AS package,
       current.version AS affectedVersion, candidate.version AS candidateVersion,
       candidate.purl AS candidatePurl, 'unverified_candidate' AS qualification
ORDER BY applicationId, candidateVersion;
