"""Offline acceptance suite for the repository-driven workflow."""
import os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT)); os.environ["AION_OFFLINE_EVAL"]="1"
from fastapi.testclient import TestClient
import app.server as server
from phase1.repo_scanner import parse_github_url,parse_manifests
from phase1.topology import topology

def fixture():
    files={"requirements.txt":b"alpha-lib==1.2.3\nbeta-lib==2.4.0\n"}
    deps,manifests=parse_manifests(files)
    vulns=[{"id":"CVE-TEST-A","package":"alpha-lib","ecosystem":"PyPI","version":"1.2.3","score":"CVSS:3.1/AV:N/AC:H/PR:N/UI:R/S:C/C:H/I:N/A:N","summary":"First simulated issue","details":"First issue detail","severity":"CVSS_V3"},
      {"id":"CVE-TEST-B","package":"beta-lib","ecosystem":"PyPI","version":"2.4.0","score":"CVSS:3.1/AV:N/AC:H/PR:N/UI:R/S:C/C:L/I:L/A:N","summary":"Second simulated issue","details":"Second issue detail","severity":"CVSS_V3"}]
    repo={"repository":"aion/test-fixture","ref":"main","source_sha256":"a"*64,"manifests":manifests,"dependencies":deps,"vulnerabilities":vulns,"scan_source":{"provider":"fixture","queried":2,"errors":[]},"topology_files":{"compose.yaml":"services:\n  api:\n    build: .\n    ports: ['8000:8000']\n    networks: [front, back]\n  database:\n    image: postgres:16\n    networks: [back]\n    labels:\n      aion.crown-jewel: 'true'\n"}}
    return repo

def run():
    checks=[]; sample=fixture()
    assert parse_github_url("https://github.com/owner/repo/tree/main")==("owner","repo","main"); checks.append("github_url")
    try: parse_github_url("https://github.evil.test/owner/repo"); raise AssertionError("external host accepted")
    except ValueError: checks.append("host_validation")
    graph=topology(sample); assert graph["services"][0]["internet_reachable"] and graph["assets"]; checks.append("compose_topology")
    server.ingest=lambda url:{**dict(sample),"graph":graph,"evidence_sha256":sample["source_sha256"],"neo4j":{"status":"LOCAL_GRAPH","reason":"Neo4j disabled in offline evaluation"}}
    client=TestClient(server.app)
    assert client.get("/").status_code==200; checks.append("ui_route")
    loaded=client.post("/api/repository",json={"url":"https://github.com/aion/test-fixture"}); assert loaded.status_code==200 and loaded.json()["dependencies"]==2; checks.append("repository_load")
    scan=client.post("/api/scan"); assert scan.status_code==200 and len(scan.json()["findings"])==2; checks.append("sbom_findings")
    links=client.post("/api/linker"); assert links.status_code==200 and links.json()["count"]==1 and links.json()["candidate_links"][0]["gate"]["status"]=="ADMITTED_CANDIDATE"; checks.append("gate_admission")
    risk=client.post("/api/compound"); body=risk.json(); assert body["status"]=="COMPUTED" and body["scenarios"][0]["compound_severity"]=="Critical"; checks.append("compound_score")
    reset=client.post("/api/reset"); assert not reset.json()["loaded"]; checks.append("reset")
    return {"suite":"AION VERITAS repository workflow","checks_passed":len(checks),"checks_failed":0,"checks":checks,"external_network_calls":False,"note":"The fixture tests parsing, topology, SHACL admission, and heuristic scoring. Actual repository ingestion and OSV lookup were separately smoke-tested against psf/requests."}

if __name__=="__main__":
    import json
    result=run(); out=ROOT/"eval/results.json"; out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8"); print(json.dumps(result,indent=2))
