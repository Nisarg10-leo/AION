"""Gemini proposes candidate CVE interactions; it never issues verdicts."""
import json,os,urllib.request,hashlib
import re

_CACHE={}

def _http_detail(exc,key):
    if not isinstance(exc,urllib.error.HTTPError): return type(exc).__name__
    try:
        body=json.loads(exc.read(8192).decode("utf-8",errors="replace")); err=body.get("error",{})
        message=str(err.get("message", "" )).replace(key,"[redacted]")[:240]
        return f"HTTP {exc.code}"+(f" · {message}" if message else "")
    except Exception: return f"HTTP {exc.code}"

def test_connection():
    key=os.getenv("GEMINI_API_KEY")
    if not key: return {"status":"NOT_CONFIGURED","message":"Set GEMINI_API_KEY in the local environment or .env."}
    model=os.getenv("GEMINI_MODEL","gemini-4-neon")
    if not re.fullmatch(r"[a-z0-9.-]+",model): return {"status":"CONFIG_ERROR","message":"GEMINI_MODEL contains unsupported characters."}
    payload={"contents":[{"parts":[{"text":"Return JSON only: {\"ok\":true}."}]}],"generationConfig":{"responseMimeType":"application/json"}}
    req=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json","x-goog-api-key":key},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=12) as response: raw=json.load(response)
        text=raw["candidates"][0]["content"]["parts"][0]["text"]
        if json.loads(text).get("ok") is not True: return {"status":"INVALID_RESPONSE","model":model}
        return {"status":"CONNECTED","model":model}
    except Exception as exc:
        return {"status":"UNAVAILABLE","model":model,"error":_http_detail(exc,key)}

def propose_links(pair_rows):
    """Batch at most 20 semantic hypotheses into one Gemini request."""
    proposals=[]
    for left,right,service in pair_rows[:20]:
        proposals.append({"sourceCVE":str(left.get("id")),"targetCVE":str(right.get("id")),"serviceId":service["id"],
          "linkReason":"Both vulnerable components map to this service; this is a co-exposure hypothesis, not proof of a causal exploit chain.",
          "proposedBy":"offline-deterministic","ontologyVerified":False,"admissionStatus":"QUARANTINED"})
    key=os.getenv("GEMINI_API_KEY")
    if not key or os.getenv("AION_OFFLINE_EVAL")=="1" or not proposals: return proposals
    items=[]
    for index,(left,right,service) in enumerate(pair_rows[:20]):
        items.append({"index":index,"service":service["id"],"first":{"id":left.get("id"),"description":str(left.get("details") or left.get("summary") or "")[:900]},"second":{"id":right.get("id"),"description":str(right.get("details") or right.get("summary") or "")[:900]}})
    prompt="For each CVE pair, return a concise candidate interaction hypothesis. Return JSON only: {\"proposals\":[{\"index\":0,\"linkReason\":\"...\"}]}. State uncertainty; do not assert exploitability or a final verdict. INPUT="+json.dumps(items)
    cache_key=hashlib.sha256(prompt.encode()).hexdigest()
    if cache_key in _CACHE:
        for proposal,reason in zip(proposals,_CACHE[cache_key]): proposal["linkReason"]=reason; proposal["proposedBy"]="gemini"; proposal["cacheStatus"]="HIT"
        return proposals
    try:
        payload={"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"responseMimeType":"application/json"}}
        model=os.getenv("GEMINI_MODEL","gemini-4-neon")
        if not re.fullmatch(r"[a-z0-9.-]+",model): raise ValueError("Invalid GEMINI_MODEL identifier")
        req=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json","x-goog-api-key":key},method="POST")
        with urllib.request.urlopen(req,timeout=15) as response: raw=json.load(response)
        text=raw["candidates"][0]["content"]["parts"][0]["text"]; parsed=json.loads(text[text.find("{"):text.rfind("}")+1])
        for item in parsed.get("proposals",[]):
            index=item.get("index"); reason=item.get("linkReason")
            if isinstance(index,int) and 0<=index<len(proposals) and isinstance(reason,str) and reason.strip():
                proposals[index]["linkReason"]=reason[:1000]; proposals[index]["proposedBy"]="gemini"
        if all(p["proposedBy"]=="gemini" for p in proposals):
            _CACHE[cache_key]=[p["linkReason"] for p in proposals]
            if len(_CACHE)>100: _CACHE.pop(next(iter(_CACHE)))
    except Exception as exc:
        status=_http_detail(exc,key)
        for proposal in proposals: proposal["proposalNote"]=f"Gemini unavailable ({status}); deterministic proposals used."
    return proposals
