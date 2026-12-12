"""Build and load a repository-scoped graph by passing a GitHub repository URL."""
from pathlib import Path
from dotenv import load_dotenv
from phase1.ingest_repo import ingest

if __name__=="__main__":
    import argparse
    load_dotenv(Path(__file__).resolve().parents[1]/".env",override=False)
    ap=argparse.ArgumentParser(); ap.add_argument("repository_url"); args=ap.parse_args()
    result=ingest(args.repository_url,include_neo4j=True)
    print(f"{result['neo4j']['status']}: {result['repository']} · {len(result['dependencies'])} dependencies · {len(result['vulnerabilities'])} advisories")
