"""Optional repository-scoped projection into Neo4j; local graph stays authoritative."""
import os
from pathlib import Path
from neo4j import GraphDatabase

def project(repo):
    uri=os.getenv("NEO4J_URI","bolt://127.0.0.1:7687")
    user=os.getenv("NEO4J_USER","neo4j"); password=os.getenv("NEO4J_PASSWORD")
    if not password: return {"status":"LOCAL_GRAPH","reason":"NEO4J_PASSWORD is not configured"}
    rid=repo["repository"]
    nodes=[]; edges=[]
    nodes.append({"id":"repo:"+rid,"kind":"Repository","name":rid})
    for d in repo["dependencies"]:
        key=f"package:{d['ecosystem']}:{d['name']}"
        nodes.append({"id":key,"kind":"Package","name":d["name"],"version":d.get("version"),"ecosystem":d["ecosystem"]})
        edges.append(("repo:"+rid,key,"DECLARES"))
    for v in repo["vulnerabilities"]:
        key="vulnerability:"+str(v["id"])
        nodes.append({"id":key,"kind":"Vulnerability","name":v["id"],"summary":v.get("summary","")[:400]})
        edges.append(("repo:"+rid,key,"HAS_FINDING"))
        edges.append(("package:"+v["ecosystem"]+":"+v["package"],key,"HAS_VULNERABILITY"))
    for s in repo.get("graph",{}).get("services",[]):
        key="service:"+s["id"]; nodes.append({"id":key,"kind":"Service","name":s["id"],"exposed":s["exposed"]})
        edges.append(("repo:"+rid,key,"CONTAINS_SERVICE"))
        for name in s["packages"]: edges.append((key,"package:"+next((d["ecosystem"] for d in repo["dependencies"] if d["name"]==name),"unknown")+":"+name,"USES"))
    for a in repo.get("graph",{}).get("assets",[]):
        key="asset:"+a["id"]; nodes.append({"id":key,"kind":"Asset","name":a["id"],"crown_jewel":a.get("crown_jewel",False)})
        for s in repo.get("graph",{}).get("services",[]):
            if a["id"] in s.get("can_reach",[]): edges.append(("service:"+s["id"],key,"CAN_REACH"))
    for edge in repo.get("graph",{}).get("edges",[]):
        edges.append(("service:"+edge["from"],"service:"+edge["to"],edge["type"]))
    if any(s.get("exposed") for s in repo.get("graph",{}).get("services",[])):
        nodes.append({"id":"internet:external","kind":"ExternalNetwork","name":"external-network"})
        for s in repo["graph"]["services"]:
            if s.get("exposed"): edges.append(("internet:external","service:"+s["id"],"CAN_REACH"))
    nodes_by_id={n["id"]:n for n in nodes}
    try:
        with GraphDatabase.driver(uri,auth=(user,password),connection_timeout=3) as driver:
            with driver.session() as session:
                for statement in (Path(__file__).resolve().parents[1]/"graph/schema.cypher").read_text(encoding="utf-8").splitlines():
                    statement=statement.strip()
                    if statement and not statement.startswith("//"): session.run(statement).consume()
                session.run("MATCH (n:AIONEntity {repository_id:$rid}) DETACH DELETE n",rid=rid).consume()
                for n in nodes_by_id.values():
                    session.run("MERGE (n:AIONEntity {repository_id:$rid,id:$id}) SET n.kind=$kind,n.name=$name,n += $props",rid=rid,id=n["id"],kind=n["kind"],name=n["name"],props={k:v for k,v in n.items() if k not in {"id","kind","name"}}).consume()
                for source,target,kind in edges:
                    session.run("MATCH (a:AIONEntity {repository_id:$rid,id:$source}),(b:AIONEntity {repository_id:$rid,id:$target}) MERGE (a)-[:AION_REL {kind:$kind}]->(b)",rid=rid,source=source,target=target,kind=kind).consume()
        return {"status":"NEO4J_PROJECTED","uri":uri,"nodes":len(nodes_by_id),"edges":len(edges)}
    except Exception as exc:
        return {"status":"LOCAL_GRAPH","reason":f"Neo4j connection/projection unavailable ({type(exc).__name__})"}
