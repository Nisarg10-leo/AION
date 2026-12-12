"""Public GitHub repository ingestion and SBOM-scoped OSV lookup.

Only manifest files are read from the downloaded archive. No repository code is
executed, and archive paths are never extracted onto disk.
"""
from __future__ import annotations
import io, json, re, tarfile, tomllib, urllib.parse, urllib.request, hashlib
from pathlib import PurePosixPath

MAX_ARCHIVE=35*1024*1024
MAX_UNPACKED=100*1024*1024
MAX_FILES=12000
MANIFESTS={"requirements.txt","pyproject.toml","Pipfile.lock","poetry.lock","uv.lock","package.json","package-lock.json","pnpm-lock.yaml","yarn.lock","go.mod","Cargo.toml","Cargo.lock","composer.json","composer.lock","pom.xml","bom.json","sbom.json","bom.cdx.json","docker-compose.yml","docker-compose.yaml","compose.yml","compose.yaml"}
TOPOLOGY_MANIFESTS={"docker-compose.yml","docker-compose.yaml","compose.yml","compose.yaml"}

def _is_manifest(name):
    return name in MANIFESTS or name.startswith("requirements-") and name.endswith((".txt",".in"))

def parse_github_url(url:str):
    u=urllib.parse.urlparse(url.strip())
    if u.scheme!="https" or u.hostname not in {"github.com","www.github.com"}:
        raise ValueError("Use a public https://github.com/owner/repository URL.")
    parts=[x for x in u.path.split("/") if x]
    if len(parts)<2: raise ValueError("GitHub URL must include an owner and repository name.")
    owner,repo=parts[:2]; repo=repo.removesuffix(".git")
    ref="HEAD"
    if len(parts)>=4 and parts[2] in {"tree","blob"}: ref=parts[3]
    elif len(parts)>2: raise ValueError("Use a repository root URL or a GitHub /tree/<branch> URL.")
    return owner,repo,ref

def _fetch_archive(url):
    owner,repo,ref=parse_github_url(url)
    target=f"https://api.github.com/repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}/tarball/{urllib.parse.quote(ref,safe='/')}"
    headers={"User-Agent":"AION-VERITAS-Repository-Scanner/1.0","Accept":"application/vnd.github+json"}
    token=__import__("os").getenv("GITHUB_TOKEN")
    if token: headers["Authorization"]="Bearer "+token
    request=urllib.request.Request(target,headers=headers)
    with urllib.request.urlopen(request,timeout=25) as response:
        final=urllib.parse.urlparse(response.geturl())
        if final.hostname not in {"api.github.com","codeload.github.com"}: raise ValueError("GitHub archive redirect left an allowed GitHub host.")
        body=response.read(MAX_ARCHIVE+1)
    if len(body)>MAX_ARCHIVE: raise ValueError("Repository archive exceeds the 35 MiB scan limit.")
    return body, f"{owner}/{repo}", ref

def _manifest_files(archive):
    found={}; unpacked=0
    with tarfile.open(fileobj=io.BytesIO(archive),mode="r:gz") as tar:
        members=tar.getmembers()
        if len(members)>MAX_FILES: raise ValueError("Repository archive has too many entries for a safe scan.")
        for m in members:
            if not m.isfile() or m.issym() or m.islnk(): continue
            p=PurePosixPath(m.name)
            if p.is_absolute() or ".." in p.parts: continue
            rel=PurePosixPath(*p.parts[1:]) if len(p.parts)>1 else p
            if not _is_manifest(rel.name) or m.size>2*1024*1024: continue
            unpacked+=m.size
            if unpacked>MAX_UNPACKED: raise ValueError("Repository manifest data exceeds the scan limit.")
            f=tar.extractfile(m)
            if f: found[str(rel)]=f.read(2*1024*1024+1)
    return found

def _version(spec):
    m=re.search(r"(?:===|==)\s*([A-Za-z0-9_.+-]+)",spec or "")
    return m.group(1) if m else None

def _parse_purl(purl):
    m=re.match(r"pkg:([a-zA-Z0-9.+-]+)/(.+)",purl or "")
    if not m: return None
    ecosystem={"pypi":"PyPI","npm":"npm","golang":"Go","cargo":"crates.io","maven":"Maven","composer":"Packagist"}.get(m.group(1).lower())
    if not ecosystem: return None
    value=m.group(2).split("?",1)[0].split("#",1)[0]
    if "@" in value: path,version=value.rsplit("@",1)
    else: path,version=value,None
    path=urllib.parse.unquote(path).lstrip("/")
    if ecosystem=="Maven" and "/" in path: path=path.replace("/",":",1)
    return path,urllib.parse.unquote(version) if version else None,ecosystem

def parse_manifests(files):
    deps={}; manifests=[]
    def add(name,version,ecosystem):
        key=(ecosystem,re.sub(r"[-_.]+","-",name).lower())
        if name:
            previous=deps.get(key)
            if not previous or version or not previous.get("version"):
                deps[key]={"name":name,"version":version,"ecosystem":ecosystem,"manifest":path}
    for path,raw in files.items():
        if PurePosixPath(path).name not in TOPOLOGY_MANIFESTS: manifests.append(path)
        text=raw.decode("utf-8-sig",errors="replace")
        base=PurePosixPath(path).name
        if base=="requirements.txt":
            for line in text.splitlines():
                m=re.match(r"\s*([A-Za-z0-9_.-]+)(?:\[[^]]+\])?\s*(.*)",line)
                if m and not line.lstrip().startswith(("#","-",".")): add(m.group(1),_version(m.group(2)),"PyPI")
        elif base=="pyproject.toml":
            try:
                doc=tomllib.loads(text); project=doc.get("project",{})
                for item in project.get("dependencies",[]):
                    m=re.match(r"\s*([A-Za-z0-9_.-]+)(?:\[[^]]+\])?\s*(.*)",item)
                    if m: add(m.group(1),_version(m.group(2)),"PyPI")
                for group in doc.get("tool",{}).get("poetry",{}).get("dependencies",{}).items():
                    name,spec=group
                    if name.lower()!="python": add(name,_version(str(spec)) or (str(spec) if re.fullmatch(r"\d+(?:\.\d+)+",str(spec)) else None),"PyPI")
            except (tomllib.TOMLDecodeError,AttributeError): pass
        elif base=="package.json":
            try:
                doc=json.loads(text)
                for section in ("dependencies","devDependencies","optionalDependencies"):
                    for name,spec in doc.get(section,{}).items(): add(name,_version(str(spec)),"npm")
            except (json.JSONDecodeError,AttributeError): pass
        elif base in {"bom.json","sbom.json","bom.cdx.json"}:
            try:
                doc=json.loads(text)
                for component in doc.get("components",[]):
                    parsed=_parse_purl(component.get("purl"))
                    if parsed: add(parsed[0],parsed[1] or component.get("version"),parsed[2])
                for package in doc.get("packages",[]):
                    purls=[x.get("referenceLocator") for x in package.get("externalRefs",[]) if "purl" in str(x.get("referenceType","")).lower()]
                    parsed=next((_parse_purl(p) for p in purls if _parse_purl(p)),None)
                    if parsed: add(parsed[0],parsed[1] or package.get("versionInfo"),parsed[2])
            except (json.JSONDecodeError,AttributeError): pass
        elif base=="go.mod":
            for line in text.splitlines():
                m=re.match(r"\s*([\w./-]+)\s+(v\S+)",line)
                if m and m.group(1)!="module": add(m.group(1),m.group(2),"Go")
        elif base=="Cargo.toml":
            try:
                doc=tomllib.loads(text)
                for section in ("dependencies","dev-dependencies"):
                    for name,spec in doc.get(section,{}).items():
                        version=spec.get("version") if isinstance(spec,dict) else str(spec)
                        add(name,_version(version) or (version if re.fullmatch(r"\d+(?:\.\d+)+",str(version)) else None),"crates.io")
            except (tomllib.TOMLDecodeError,AttributeError): pass
        elif base in {"package-lock.json","Pipfile.lock","Cargo.lock","composer.json","composer.lock"}:
            # package.json and project declarations are authoritative for names;
            # lockfile enrichment is applied below when it is unambiguous.
            try:
                doc=json.loads(text) if base.endswith(".json") else None
                if base=="package-lock.json":
                    for name,item in doc.get("packages",{}).items():
                        if name.startswith("node_modules/"):
                            n=name.rsplit("node_modules/",1)[-1]; add(n,item.get("version"),"npm")
                elif base=="Pipfile.lock":
                    for section in ("default","develop"):
                        for n,spec in doc.get(section,{}).items(): add(n,str(spec.get("version","")).lstrip("=!") or None,"PyPI")
                elif base=="composer.json":
                    for section in ("require","require-dev"):
                        for n,spec in doc.get(section,{}).items():
                            if "/" in n: add(n,_version(str(spec)),"Packagist")
                elif base=="composer.lock":
                    for section in ("packages","packages-dev"):
                        for item in doc.get(section,[]): add(item.get("name"),str(item.get("version","")).removeprefix("v") or None,"Packagist")
            except (json.JSONDecodeError,AttributeError): pass
        elif base=="Cargo.lock":
            try:
                for item in tomllib.loads(text).get("package",[]):
                    if item.get("source"): add(item.get("name"),item.get("version"),"crates.io")
            except tomllib.TOMLDecodeError: pass
        elif base in {"uv.lock","poetry.lock"}:
            try:
                for item in tomllib.loads(text).get("package",[]):
                    add(item.get("name"),item.get("version"),"PyPI")
            except tomllib.TOMLDecodeError: pass
        elif base=="pom.xml":
            try:
                import xml.etree.ElementTree as ET
                root=ET.fromstring(text)
                for dep in root.iter():
                    if dep.tag.rsplit("}",1)[-1]!="dependency": continue
                    fields={x.tag.rsplit("}",1)[-1]:x.text for x in dep}
                    if fields.get("groupId") and fields.get("artifactId"):
                        add(fields["groupId"]+":"+fields["artifactId"],fields.get("version"),"Maven")
            except ET.ParseError: pass
        elif base=="pnpm-lock.yaml":
            try:
                doc=__import__("yaml").safe_load(text) or {}
                for key,item in doc.get("packages",{}).items():
                    m=re.match(r"/?((?:@[^/]+/)?[^@/]+)@([^()]+)",str(key))
                    if m: add(m.group(1),m.group(2),"npm")
            except Exception: pass
    return sorted(deps.values(),key=lambda d:(d["ecosystem"],d["name"].lower())),sorted(set(manifests))

def osv_scan(dependencies,timeout=25):
    """Query OSV only for packages declared by this repository."""
    queries=[]; mapped=[]
    for dep in dependencies[:500]:
        q={"package":{"name":dep["name"],"ecosystem":dep["ecosystem"]}}
        if dep.get("version"): q["version"]=dep["version"]
        queries.append(q); mapped.append(dep)
    if not queries: return [],{"provider":"OSV.dev","queried":0,"errors":[]}
    payload=json.dumps({"queries":queries}).encode()
    req=urllib.request.Request("https://api.osv.dev/v1/querybatch",data=payload,headers={"Content-Type":"application/json","User-Agent":"AION-VERITAS/1.0"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=timeout) as response:
            raw=response.read(20*1024*1024+1)
            if len(raw)>20*1024*1024: raise ValueError("OSV response exceeded the 20 MiB safety limit.")
            data=json.loads(raw)
    except Exception as exc:
        return [],{"provider":"OSV.dev","queried":len(queries),"errors":[f"OSV lookup failed: {type(exc).__name__}: {exc}"]}
    findings=[]
    for dep,result in zip(mapped,data.get("results",[])):
        for advisory in result.get("vulns",[]):
            aliases=advisory.get("aliases",[]); cve=next((a for a in aliases if a.startswith("CVE-")),None)
            severity="Unknown"; score=None
            for item in advisory.get("severity",[]):
                vector=item.get("score","")
                if vector:
                    severity=item.get("type","CVSS"); score=vector; break
            findings.append({"id":cve or advisory.get("id"),"osv_id":advisory.get("id"),"package":dep["name"],"ecosystem":dep["ecosystem"],"version":dep.get("version"),"version_match":"OSV version match" if dep.get("version") else "unversioned candidate; verify affected range","summary":advisory.get("summary") or advisory.get("details","")[:500],"details":advisory.get("details","")[:4000],"severity":severity,"score":score,"modified":advisory.get("modified"),"references":[r.get("url") for r in advisory.get("references",[])[:8]],"affected":advisory.get("affected",[])[:4]})
    errors=[f"Only the first 500 of {len(dependencies)} dependencies were queried." ] if len(dependencies)>500 else []
    return findings,{"provider":"OSV.dev","queried":len(queries),"errors":errors}

def analyze_repository(url):
    archive,slug,ref=_fetch_archive(url); files=_manifest_files(archive); deps,manifests=parse_manifests(files)
    if not manifests: raise ValueError("No supported dependency manifests were found (requirements.txt, pyproject.toml, package.json, go.mod, Cargo.toml, or composer.json).")
    findings,source=osv_scan(deps)
    return {"repository":slug,"ref":ref,"source_sha256":hashlib.sha256(archive).hexdigest(),"manifests":manifests,"topology_files":{p:b.decode("utf-8",errors="replace") for p,b in files.items() if PurePosixPath(p).name in TOPOLOGY_MANIFESTS},"dependencies":deps,"vulnerabilities":findings,"scan_source":source,"archive_bytes":len(archive)}
