"""Funnel metrics for any 'as of' date (end of that day, IST).

Definitions (from the dataset Read-me / field guide):
  identified  = distinct external person_id with first_seen_at <= cutoff
  registered  = distinct external person_id with a registration created <= cutoff
  status      = latest registration_history version <= cutoff, per registration
  visitor     = distinct external person_id with an admitted + verified check-in <= cutoff
  spend       = sum of net daily marketing ledger amounts dated <= cutoff
"""
from collections import Counter, defaultdict
from datetime import datetime, timedelta

STAGES = ["identified", "registered", "confirmed", "visitors"]


def d(s):
    return datetime.strptime(s[:10], "%Y-%m-%d")


def cutoff_of(as_of):
    return f"{as_of[:10]} 23:59:59"


def event_info(ds):
    ev = ds["tables"]["event"][0]
    return {"name": ev.get("event_name", "Event"), "start": ev["event_starts_at"], "end": ev["event_ends_at"],
            "history_start": ev["history_start"][:10], "history_end": ev["history_end"][:10]}


def active_targets(ds, cut):
    ts = sorted(ds["tables"]["targets"], key=lambda t: t["effective_at"])
    elig = [t for t in ts if t["effective_at"] <= cut] or ts[:1]
    t = elig[-1]
    return {"version": t.get("target_version", ""), "effective_at": t["effective_at"],
            "identified": t["identified_external_people_goal"], "registered": t["registration_goal"],
            "visitors": t["unique_external_visitors_goal"], "budget": t["marketing_budget_inr"],
            "history": [{"version": x.get("target_version", ""), "effective_at": x["effective_at"],
                         "identified": x["identified_external_people_goal"], "registered": x["registration_goal"],
                         "visitors": x["unique_external_visitors_goal"], "budget": x["marketing_budget_inr"]} for x in ts]}


def person_types(ds):
    return {p["person_id"]: p["person_type"] for p in ds["tables"]["people"]}


def latest_status(ds, cut):
    best = {}
    for h in ds["tables"]["registration_history"]:
        if h["effective_at"] and h["effective_at"] <= cut:
            k = h["registration_id"]
            if k not in best or h["effective_at"] >= best[k]["effective_at"]:
                best[k] = h
    return {k: v["status"] for k, v in best.items()}


def visitors_set(ds, cut, ext):
    return {c["person_id"] for c in ds["tables"]["check_ins"]
            if c["occurred_at"] and c["occurred_at"] <= cut and c["result"] == "admitted"
            and c["verification"] == "verified" and c["person_id"] in ext}


def core_sets(ds, cut):
    """Person-level sets every view builds on."""
    T = ds["tables"]
    pt = person_types(ds)
    ext = {p for p, t in pt.items() if t == "external"}
    ident = [p for p in T["people"] if p["person_type"] == "external" and p["first_seen_at"] and p["first_seen_at"] <= cut]
    regs = [r for r in T["registrations"] if r["person_id"] in ext and r["registered_at"] and r["registered_at"] <= cut]
    status = latest_status(ds, cut)
    reg_status = {r["registration_id"]: status.get(r["registration_id"], "no_status") for r in regs}
    vis = visitors_set(ds, cut, ext)
    return {"ext": ext, "ident": ident, "regs": regs, "reg_status": reg_status, "visitors": vis, "ptype": pt}


def campaign_names(ds):
    return {c["campaign_id"]: c["campaign_name"] for c in ds["tables"]["campaigns"]}
