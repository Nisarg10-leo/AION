# Project AION — VERITAS: Live Repository Demo

## 0:00–0:20 · Start with a repository

Open the local Command Center and paste a public GitHub repository URL that contains a supported dependency manifest. Mention that the service reads the archive without running its code and only sends declared package coordinates to OSV.dev.

## 0:20–0:55 · Analyze the repository

Click **Analyze GitHub repository**. Show the discovered manifest names, dependency count, source snapshot hash, and graph mode. When Neo4j is configured, the app writes a repository-scoped projection; otherwise the same graph remains available in memory. Call out any repository topology sources discovered from Docker Compose.

## 0:55–1:25 · Scan individual advisories

Click **1. Scan Individual CVEs**. Findings come from OSV.dev queries for dependencies in this repository, not a baked-in CVE list or a full vulnerability database dump. Point out version match status and CVSS where the advisory provides a parseable vector. Unpinned manifests produce candidate advisories that need affected-range review.

## 1:25–2:00 · Propose links and check the graph

Click **2. Run Gemini Linker + KG Gate**. Gemini proposes a relationship hypothesis from the advisory descriptions when `GEMINI_API_KEY` is configured. The deterministic gate checks the proposal against the scanned package list, SHACL structure, snapshot evidence, and service reachability inferred from the repository's declared Compose topology. Without Gemini credentials, a deterministic offline proposal is used. If the repository does not declare an externally reachable service with multiple findings, explain that no chain is asserted.

## 2:00–2:35 · Compute compound exposure

Click **3. Compute Compound Chain Risk**. Show the score components: mean CVSS baseline, internet reachability, declared crown-jewel path, and multi-finding bonus. The resulting score is a transparent prioritization heuristic, not CVSS and not proof that vulnerabilities causally chain or are exploitable.

## 2:35–2:50 · Reset and close

Click **Reset**. Close by noting that the result is only as complete as the repository manifests, advisories, and declared topology. The graph is a queryable projection, and structural validity does not establish factual exploitability.
