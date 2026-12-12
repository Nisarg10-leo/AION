"""Construct a small repo-derived service/package reachability graph."""
from pathlib import PurePosixPath
import yaml

def topology(repo):
    deps=repo["dependencies"]; files=repo.get("topology_files",{})
    compose={}
    for content in files.values():
        try:
            doc=yaml.safe_load(content) or {}
            if isinstance(doc.get("services"),dict): compose.update(doc["services"])
        except yaml.YAMLError: continue
    if not compose:
        return {"services":[{"id":"repository","packages":[d["name"] for d in deps],"depends_on":[],"networks":[],"exposed":False,"crown_jewel":False,"can_reach":[]}],"assets":[],"edges":[],"topology_source":"dependency manifests only; no service/network topology was declared"}
    names=list(compose); service_rows=[]; edges=[]
    app_names=[name for name,conf in compose.items() if not any(x in str(conf.get("image","" )).lower() for x in ("postgres","mysql","mariadb","redis","mongo","memcached"))]
    for name,conf in compose.items():
        conf=conf if isinstance(conf,dict) else {}
        build=conf.get("build")
        context=build.get("context",".") if isinstance(build,dict) else build
        prefix=PurePosixPath(str(context)).as_posix().rstrip("/") if context else None
        assigned=[d["name"] for d in deps if prefix and d.get("manifest") and (prefix=="." or d["manifest"].startswith(prefix+"/"))]
        if not assigned and len(app_names)==1 and name in app_names: assigned=[d["name"] for d in deps]
        labels=conf.get("labels",{}) or {}
        if isinstance(labels,list): labels={x.split("=",1)[0]:x.split("=",1)[1] for x in labels if "=" in x}
        depends=conf.get("depends_on",[]) or []
        if isinstance(depends,dict): depends=list(depends)
        networks=conf.get("networks",[]) or []
        if isinstance(networks,dict): networks=list(networks)
        exposed=bool(conf.get("ports")) or str(labels.get("aion.exposed","false")).lower()=="true"
        crown=str(labels.get("aion.crown-jewel","false")).lower()=="true"
        service_rows.append({"id":str(name),"packages":assigned,"depends_on":[str(x) for x in depends if x in compose],"networks":[str(x) for x in networks],"exposed":exposed,"crown_jewel":crown,"can_reach":[]})
    by={s["id"]:s for s in service_rows}
    for s in service_rows:
        for target in s["depends_on"]:
            edges.append({"from":s["id"],"to":target,"type":"DEPENDS_ON"})
        for other in service_rows:
            if other["id"]!=s["id"] and (set(s["networks"])&set(other["networks"]) or not s["networks"] and not other["networks"]):
                edges.append({"from":s["id"],"to":other["id"],"type":"CAN_REACH"})
        if s["exposed"]: s["can_reach"].append("internet")
        # A declared dependency is a directed runtime path; explicit same-network
        # membership is a physical path in Compose's default network model.
        s["can_reach"].extend(e["to"] for e in edges if e["from"]==s["id"] and e["type"] in {"CAN_REACH","DEPENDS_ON"})
    neighbors={s["id"]:set() for s in service_rows}
    for e in edges:
        if e["type"] in {"CAN_REACH","DEPENDS_ON"}: neighbors[e["from"]].add(e["to"])
    internet_reachable={s["id"] for s in service_rows if s["exposed"]}; todo=list(internet_reachable)
    while todo:
        current=todo.pop()
        for target in neighbors.get(current,()):
            if target not in internet_reachable: internet_reachable.add(target); todo.append(target)
    for s in service_rows: s["internet_reachable"]=s["id"] in internet_reachable
    assets=[{"id":s["id"],"crown_jewel":True} for s in service_rows if s["crown_jewel"]]
    return {"services":service_rows,"assets":assets,"edges":edges,"topology_source":"Docker Compose services, ports, depends_on, networks, and aion labels"}
