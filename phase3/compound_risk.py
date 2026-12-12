"""Transparent repo-specific compound exposure scoring from CVSS and topology."""
from statistics import mean

def severity(score):
    if score is None: return "Unknown"
    if score==0: return "None"
    if score<4: return "Low"
    if score<7: return "Medium"
    if score<9: return "High"
    return "Critical"

def assess(members,service,assets):
    scores=[item.get("cvss_base_score") for item in members if item.get("cvss_base_score") is not None]
    if not scores: return {"status":"INSUFFICIENT_CVSS_EVIDENCE","compound_score":None,"compound_severity":"Unknown"}
    baseline=mean(scores)*10
    exposure_bonus=15 if service.get("internet_reachable") else 0
    asset_ids=set(service.get("can_reach",[]))
    asset_bonus=15 if any(a.get("crown_jewel") and a["id"] in asset_ids for a in assets) else 0
    link_bonus=min(30,15*max(0,len(members)-1))
    score=min(100,round(baseline+exposure_bonus+asset_bonus+link_bonus))
    return {"status":"COMPUTED","individual_baseline":round(baseline),"compound_score":score,"compound_severity":severity(score/10),
      "score_components":{"mean_cvss_x10":round(baseline),"internet_reachability_bonus":exposure_bonus,"crown_jewel_path_bonus":asset_bonus,"multi_finding_bonus":link_bonus},
      "interpretation":"Modeled compound exposure score, not CVSS and not exploitability confirmation."}
