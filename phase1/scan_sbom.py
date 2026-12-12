"""Query OSV.dev only for components declared in the supplied SBOM/manifest."""
import argparse,json,re
from pathlib import Path
from .repo_scanner import osv_scan

def scan(packages,ecosystem="PyPI"):
    dependencies=[]
    for item in packages:
        if isinstance(item,dict): dependencies.append(item)
        else: dependencies.append({"name":str(item),"version":None,"ecosystem":ecosystem})
    return osv_scan(dependencies)

if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("manifest",help="requirements.txt-style manifest"); args=ap.parse_args()
    dependencies=[]
    for line in Path(args.manifest).read_text(encoding="utf-8").splitlines():
        m=re.match(r"\s*([A-Za-z0-9_.-]+)\s*(.*)",line)
        if m and not line.lstrip().startswith(("#","-",".")):
            version=re.search(r"(?:===|==)\s*([A-Za-z0-9_.+-]+)",m.group(2))
            dependencies.append({"name":m.group(1),"version":version.group(1) if version else None,"ecosystem":"PyPI"})
    findings,source=osv_scan(dependencies); print(json.dumps({"findings":findings,"source":source},indent=2))
