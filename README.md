# Project AION — VERITAS

Point the local Command Center at a GitHub repository. It downloads the GitHub source archive without executing project code, parses supported dependency manifests, queries OSV.dev only for those declared dependencies, infers service connectivity from Docker Compose, and builds a repository-scoped graph. Gemini can suggest candidate relationships; deterministic SHACL, SBOM, provenance, and reachability checks control admission.

## Run

```powershell
py -m pip install -r requirements.txt
py -m uvicorn app.server:app --host 127.0.0.1 --port 8000
```

Open http://localhost:8000, paste `https://github.com/owner/repository`, and follow the scan, linker, and compound-risk actions. Public repositories work without a GitHub token. Set `GITHUB_TOKEN` for private/restricted API access. Set `GEMINI_API_KEY` to enable Gemini proposals; otherwise the linker uses a deterministic offline proposal. Local `.env` is loaded but must not be added to the submission archive.

## Neo4j

Neo4j is optional. The app defaults to `bolt://127.0.0.1:7687` and reads `NEO4J_USER` / `NEO4J_PASSWORD` from the process environment or `.env`. When available it rebuilds only AION nodes scoped to the selected repository. If unavailable, the in-memory graph remains functional. The UI reports which graph mode it used.

## Evaluate

```powershell
py -m eval.run_eval
```

The offline acceptance suite checks GitHub host validation, manifest parsing, Compose reachability, actual SHACL gate behavior, score calculation, and reset. A live integration smoke check can be run with a public GitHub URL through the UI. OSV results are limited to scanned dependencies; missing package versions broaden results and require review. Compound exposure scores are heuristics, not CVSS or proof of exploitability.
