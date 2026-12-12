"""Repo-driven AION VERITAS scanner and compound-exposure workbench."""
from pathlib import Path
from itertools import combinations
import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from phase1.ingest_repo import ingest
from phase2.gemini_proposer import propose_links,test_connection
from phase2.quarantine_gate import admit_compound
from phase3.compound_risk import assess as assess_compound, severity

app=FastAPI(title="AION VERITAS Repository Scanner",version="2.0")
load_dotenv(Path(__file__).resolve().parents[1]/".env",override=False)
SESSION={"repo":None,"scanned":False,"chains":[]}
class RepositoryRequest(BaseModel):
    url:str

def _cvss_score(finding):
    vector=finding.get("score")
    if not vector: return None
    try:
        from cvss import CVSS3, CVSS4
        return float((CVSS4(vector) if vector.startswith("CVSS:4") else CVSS3(vector)).scores()[0])
    except Exception: return None

@app.get("/")
def home(): return FileResponse(Path(__file__).parent/"index.html")

@app.get("/api/state")
def state():
    repo=SESSION["repo"]
    return {"loaded":repo is not None,"repository":repo.get("repository") if repo else None,"ref":repo.get("ref") if repo else None,
      "dependency_count":len(repo["dependencies"]) if repo else 0,"finding_count":len(repo["vulnerabilities"]) if repo else 0,
      "candidate_chains":len(SESSION["chains"]),"graph_mode":repo.get("neo4j",{}).get("status","NOT_LOADED") if repo else "NOT_LOADED",
      "graph":repo.get("graph") if repo else None,"gemini_configured":bool(os.getenv("GEMINI_API_KEY")),"gemini_model":os.getenv("GEMINI_MODEL","gemini-4-neon")}

@app.post("/api/gemini/test")
def gemini_test(): return test_connection()

@app.post("/api/repository")
def load_repository(body:RepositoryRequest):
    try:
        repo=ingest(body.url)
    except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc))
    except Exception as exc: raise HTTPException(status_code=502,detail=f"Repository scan failed ({type(exc).__name__}): {exc}")
    SESSION.update(repo=repo,scanned=False,chains=[])
    return {"repository":repo["repository"],"ref":repo["ref"],"source_sha256":repo["source_sha256"],"manifests":repo["manifests"],
      "dependencies":len(repo["dependencies"]),"findings":len(repo["vulnerabilities"]),"topology":repo["graph"],"neo4j":repo["neo4j"],"scan_source":repo["scan_source"]}

@app.post("/api/scan")
def scan_repository():
    repo=SESSION["repo"]
    if not repo: raise HTTPException(status_code=409,detail="Analyze a GitHub repository first.")
    SESSION["scanned"]=True
    findings=[]
    for item in repo["vulnerabilities"]:
        score=_cvss_score(item); findings.append({**item,"cvss_base_score":score,"severity_label":severity(score)})
    repo["vulnerabilities"]=findings
    return {"repository":repo["repository"],"dependency_count":len(repo["dependencies"]),"findings":findings,"lookup":repo["scan_source"],
      "note":"Only dependencies declared in the scanned repository were queried. Missing versions can broaden advisory matching; validate affected ranges."}

@app.post("/api/linker")
def linker():
    repo=SESSION["repo"]
    if not repo: raise HTTPException(status_code=409,detail="Analyze a GitHub repository first.")
    if not SESSION["scanned"]: raise HTTPException(status_code=409,detail="Run the individual CVE scan first.")
    findings=repo["vulnerabilities"]; candidates=[]; gate_results=[]; pair_rows=[]
    for service in repo["graph"]["services"]:
        if not service.get("internet_reachable"): continue
        pkg_names={x.lower().replace("_","-") for x in service["packages"]}
        local=sorted((f for f in findings if f["package"].lower().replace("_","-") in pkg_names),key=lambda f:_cvss_score(f) or -1,reverse=True)
        for left,right in combinations(local,2):
            pair_rows.append((left,right,service))
            if len(pair_rows)>=20: break
        if len(pair_rows)>=20: break
    proposals=propose_links(pair_rows)
    for (left,right,service),proposal in zip(pair_rows,proposals):
        gate=admit_compound(proposal,repo); gate_results.append({"proposal":proposal,"gate":gate})
        if gate["status"]=="ADMITTED_CANDIDATE": candidates.append({"service":service["id"],"members":[left["id"],right["id"]],"proposal":proposal,"gate":gate})
    SESSION["chains"]=candidates
    if not os.getenv("GEMINI_API_KEY"): gemini_status="NOT_CONFIGURED"
    elif not pair_rows: gemini_status="SKIPPED_NO_ELIGIBLE_PAIRS"
    elif any(x["proposal"]["proposedBy"]=="gemini" for x in gate_results): gemini_status="CONNECTED"
    elif any("HTTP 429" in x["proposal"].get("proposalNote","") for x in gate_results): gemini_status="RATE_LIMITED"
    elif any("Gemini unavailable" in x["proposal"].get("proposalNote","") for x in gate_results): gemini_status="API_ERROR"
    else: gemini_status="OFFLINE_FALLBACK"
    return {"repository":repo["repository"],"gemini_status":gemini_status,"semantic_source":"gemini" if any(x["proposal"]["proposedBy"]=="gemini" for x in gate_results) else "offline-deterministic",
      "candidate_links":gate_results,"candidate_chains":candidates,"count":len(candidates),"candidate_pair_limit":20,
      "explanation":"Candidate links mean both advisories map to pinned packages on a service reachable from a declared public port. This is a compound-exposure hypothesis, not proof the CVEs causally chain or are exploitable." if candidates else _no_candidate_reason(pair_rows,gate_results,repo)}

def _no_candidate_reason(pair_rows,gate_results,repo):
    if not pair_rows:
        reachable=[s for s in repo["graph"]["services"] if s.get("internet_reachable")]
        if not reachable: return "No service is reachable from a declared public port in the repository topology. Gemini was not called because there are no topology-eligible vulnerable-component pairs."
        return "No scanned vulnerable package is mapped to an internet-reachable service, so Gemini has no eligible CVE pair to propose. Check service build contexts and include the actual image SBOMs/manifests."
    if any(x["gate"].get("reason")=="DEPENDENCY_VERSION_UNPINNED" for x in gate_results): return "Gemini proposals were checked, but the gate abstained because one or more dependency versions are unpinned. Provide a lockfile or exact versions."
    return "Candidate proposals were rejected by the deterministic graph gate; inspect candidate_links for the specific topology, SBOM, or evidence reason."

@app.post("/api/compound")
def compound():
    repo=SESSION["repo"]
    if not repo: raise HTTPException(status_code=409,detail="Analyze a GitHub repository first.")
    if not SESSION["scanned"]: raise HTTPException(status_code=409,detail="Run the individual CVE scan first.")
    if not SESSION["chains"]: return {"status":"NO_GRAPH_SUPPORTED_CHAIN","message":"No graph-supported compound path found; the engine will not invent one.","individual_findings":len(repo["vulnerabilities"])}
    by_id={v["id"]:v for v in repo["vulnerabilities"]}; scenarios=[]
    for chain in SESSION["chains"]:
        members=[by_id[v] for v in chain["members"] if v in by_id]
        for member in members: member["cvss_base_score"]=_cvss_score(member)
        service=next(s for s in repo["graph"]["services"] if s["id"]==chain["service"])
        assessment=assess_compound(members,service,repo["graph"]["assets"])
        scenarios.append({"service":chain["service"],"members":[{"id":v["id"],"package":v["package"],"cvss":v["cvss_base_score"]} for v in members],**assessment})
    return {"status":"COMPUTED","repository":repo["repository"],"scenarios":scenarios,"graph_mode":repo["neo4j"]["status"]}

@app.post("/api/reset")
def reset_demo():
    SESSION.update(repo=None,scanned=False,chains=[])
    return state()
