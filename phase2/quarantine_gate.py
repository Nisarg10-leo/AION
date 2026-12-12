"""Deterministic SHACL, SBOM, provenance and topology gate for CVE-pair proposals."""
from datetime import datetime,timezone
from pathlib import Path
from rdflib import Graph,Namespace,Literal,RDF
from pyshacl import validate

ROOT=Path(__file__).resolve().parents[1]
AION=Namespace("https://aion.example/ontology#")

def admit_compound(proposal,repo,evidence_fresh=True):
    graph=repo.get("graph",repo)
    cves={v["id"]:v for v in repo.get("vulnerabilities",[])}
    services={s["id"]:s for s in graph.get("services",[])}
    if proposal.get("sourceCVE")==proposal.get("targetCVE") or proposal.get("sourceCVE") not in cves or proposal.get("targetCVE") not in cves or proposal.get("serviceId") not in services:
        return {"status":"REJECTED","reason":"STRUCTURE_INVALID"}
    if proposal.get("ontologyVerified") is not False or proposal.get("proposedBy") not in {"gemini","offline-deterministic"}:
        return {"status":"REJECTED","reason":"PROPOSAL_PROVENANCE_INVALID"}
    data=Graph(); node=AION["compound-proposal"]; data.add((node,RDF.type,AION.CompoundLink))
    fields=(("sourceCVE",AION.sourceCVE),("targetCVE",AION.targetCVE),("serviceId",AION.serviceId),("admissionStatus",AION.admissionStatus))
    for name,pred in fields:
        if name in proposal: data.add((node,pred,Literal(proposal[name])))
    shapes=Graph().parse(ROOT/"ontology/shapes.shacl.ttl",format="turtle")
    conforms,_,_=validate(data_graph=data,shacl_graph=shapes,inference="none",abort_on_first=False,allow_infos=False,allow_warnings=False)
    if not conforms or proposal.get("admissionStatus")!="QUARANTINED" or not proposal.get("linkReason"):
        return {"status":"REJECTED","reason":"SHAPE_INVALID"}
    service=services[proposal["serviceId"]]
    if any(not cves[cid].get("version") for cid in (proposal["sourceCVE"],proposal["targetCVE"])):
        return {"status":"ABSTAIN","reason":"DEPENDENCY_VERSION_UNPINNED","review":"REVIEW_REQUIRED"}
    package_names={x.lower().replace("_","-") for x in service.get("packages",[])}
    if any(cves[cid]["package"].lower().replace("_","-") not in package_names for cid in (proposal["sourceCVE"],proposal["targetCVE"])):
        return {"status":"REJECTED","reason":"PACKAGE_NOT_IN_SERVICE_SBOM"}
    if not service.get("internet_reachable",service.get("exposed",False)):
        return {"status":"REJECTED","reason":"NO_NETWORK_PATH"}
    if not evidence_fresh or not repo.get("evidence_sha256"):
        return {"status":"ABSTAIN","reason":"INSUFFICIENT_EVIDENCE","review":"REVIEW_REQUIRED"}
    return {"status":"ADMITTED_CANDIDATE","reason":"SBOM_AND_DECLARED_NETWORK_PATH_MATCH","admitted_at":datetime.now(timezone.utc).isoformat(),"causal_chain_confirmed":False}
