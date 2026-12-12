"""Repository URL entry point for the live, SBOM-driven ingestion pipeline."""
from .repo_scanner import analyze_repository
from .topology import topology
from .neo4j_projection import project

def ingest(repository_url, include_neo4j=True):
    if not repository_url: raise ValueError("Pass a GitHub repository URL; no built-in repository fixture is used.")
    result=analyze_repository(repository_url)
    result["graph"]=topology(result)
    result["evidence_sha256"]=result["source_sha256"]
    result["neo4j"]=project(result) if include_neo4j else {"status":"LOCAL_GRAPH","reason":"Neo4j projection disabled by caller"}
    return result

if __name__=="__main__":
    import argparse,json
    ap=argparse.ArgumentParser(); ap.add_argument("repository_url"); ap.add_argument("--no-neo4j",action="store_true"); args=ap.parse_args()
    print(json.dumps(ingest(args.repository_url,not args.no_neo4j),indent=2))
