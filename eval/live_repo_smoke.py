"""Network integration smoke for the whole GitHub→OSV→Neo4j path."""
import os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from neo4j import GraphDatabase
import app.server as server

def run(url="https://github.com/psf/requests"):
    load_dotenv(ROOT/".env",override=False)
    try:
        with TestClient(server.app) as client:
            loaded=client.post("/api/repository",json={"url":url}); loaded.raise_for_status(); info=loaded.json()
            scan=client.post("/api/scan"); scan.raise_for_status(); scan_data=scan.json()
            links=client.post("/api/linker"); links.raise_for_status(); link_data=links.json()
            risk=client.post("/api/compound"); risk.raise_for_status(); risk_data=risk.json()
            return {"repository":info["repository"],"dependency_count":info["dependencies"],"finding_count":len(scan_data["findings"]),
              "osv_provider":scan_data["lookup"]["provider"],"neo4j":info["neo4j"]["status"],"topology_source":info["topology"]["topology_source"],
              "candidate_chain_count":link_data["count"],"compound_status":risk_data["status"],"neo4j_projection_used":info["neo4j"]["status"]=="NEO4J_PROJECTED"}
    finally:
        password=os.getenv("NEO4J_PASSWORD")
        if password:
            try:
                uri=os.getenv("NEO4J_URI","bolt://127.0.0.1:7687")
                from phase1.repo_scanner import parse_github_url
                owner,repo,_=parse_github_url(url)
                with GraphDatabase.driver(uri,auth=(os.getenv("NEO4J_USER","neo4j"),password)) as driver:
                    with driver.session() as session: session.run("MATCH (n:AIONEntity {repository_id:$rid}) DETACH DELETE n",rid=owner+"/"+repo).consume()
            except Exception: pass

if __name__=="__main__": print(run())
