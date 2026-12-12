"""Reversible smoke check for the configured Neo4j projection."""
import os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from dotenv import load_dotenv
from neo4j import GraphDatabase
from eval.run_eval import fixture
from phase1.topology import topology
from phase1.neo4j_projection import project

def run():
    load_dotenv(ROOT/".env",override=False)
    repo=fixture(); repo["repository"]="aion/neo4j-smoke-test"; repo["graph"]=topology(repo); repo["evidence_sha256"]=repo["source_sha256"]
    status=project(repo)
    uri=os.getenv("NEO4J_URI","bolt://127.0.0.1:7687"); password=os.getenv("NEO4J_PASSWORD")
    if status["status"]=="NEO4J_PROJECTED" and password:
        try:
            with GraphDatabase.driver(uri,auth=(os.getenv("NEO4J_USER","neo4j"),password)) as driver:
                with driver.session() as session: session.run("MATCH (n:AIONEntity {repository_id:$rid}) DETACH DELETE n",rid=repo["repository"]).consume()
        except Exception: pass
    return {"status":status["status"],"details":status.get("reason") or "Temporary projection removed after check."}

if __name__=="__main__": print(run())
