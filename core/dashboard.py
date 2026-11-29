"""Builds the full analytics payload for one 'as of' date."""
from collections import Counter, defaultdict
from datetime import timedelta
from .metrics import (d, cutoff_of, event_info, active_targets, core_sets, campaign_names)
from .projection import pacing_share, PRIOR_CONFIRMED_SHOW
from .rules import recommend

DAILY_FIELDS = ["impressions", "clicks", "reported_reach", "landing_page_sessions", "registration_starts", "marketing_spend_inr"]


def pct(a, b):
    return round(a / b, 4) if b else None


def compute(ds, as_of, settings=None, campaign_meta=None):
    settings = settings or {}
    campaign_meta = campaign_meta or {}
    T = ds["tables"]
    cut = cutoff_of(as_of)
    ev = event_info(ds)
    tg = active_targets(ds, cut)
    S = core_sets(ds, cut)
    names = campaign_names(ds)
    a, es, ee = as_of[:10], ev["start"][:10], ev["end"][:10]
    phase = "pre" if a < es else ("during" if a <= ee else "post")
    days_to_event = (d(ev["start"]) - d(as_of)).days

    daily = [r for r in T["daily_marketing"] if r["activity_date"] and r["activity_date"] <= cut]
    reg_people = {r["person_id"] for r in S["regs"]}
    status_count = Counter(S["reg_status"].values())
    confirmed_people = {r["person_id"] for r in S["regs"] if S["reg_status"][r["registration_id"]] == "confirmed"}
    vis = S["visitors"]
    inter = [i for i in T["interactions"] if i["occurred_at"] and i["occurred_at"] <= cut and i["person_id"] in S["ext"]]
    starters = {i["person_id"] for i in inter if i["event_type"] == "registration_start"}
    optouts = Counter(i["campaign_id"] for i in inter if i["event_type"] == "opted_out")

    totals = {f: sum(r[f] for r in daily) for f in DAILY_FIELDS}
    totals.update({
        "identified": len(S["ident"]),
        "identified_attributed": sum(1 for p in S["ident"] if p["first_campaign_id"]),
        "reg_started": len(starters),
        "registered": len(reg_people),
        "confirmed": len(confirmed_people),
        "status": dict(status_count),
        "visitors": len(vis),
        "visitors_registered": len(vis & reg_people),
        "walkins": len(vis - reg_people),
        "opt_outs": sum(optouts.values()),
    })
    mature_cut = (d(as_of) - timedelta(days=7)).strftime("%Y-%m-%d 23:59:59")
    mature = [r for r in S["regs"] if r["registered_at"] <= mature_cut]
    totals["mature_registrations"] = len(mature)
    totals["mature_confirmed"] = sum(1 for r in mature if S["reg_status"][r["registration_id"]] == "confirmed")
    spend = totals["marketing_spend_inr"]
    rates = {
        "identified_to_registered": pct(totals["registered"], totals["identified"]),
        "registered_to_confirmed": pct(totals["confirmed"], totals["registered"]),
        "confirmed_to_attended": pct(len(vis & confirmed_people), totals["confirmed"]) if phase != "pre" else None,
        "registered_to_attended": pct(totals["visitors_registered"], totals["registered"]) if phase != "pre" else None,
        "click_through": pct(totals["clicks"], totals["impressions"]),
        "confirm_rate_7d": pct(totals["mature_confirmed"], totals["mature_registrations"]),
        "cost_per_registration": spend / totals["registered"] if totals["registered"] else None,
        "cost_per_visitor": spend / totals["visitors"] if totals["visitors"] else None,
    }

    # ---- per campaign
    camps = []
    by = defaultdict(Counter)
    for r in daily:
        for f in DAILY_FIELDS:
            by[r["campaign_id"]][f] += r[f]
    for p in S["ident"]:
        by[p["first_campaign_id"] or "_none"]["identified"] += 1
    reg_camp = {}
    for r in S["regs"]:
        c = r["campaign_id"]
        reg_camp[r["person_id"]] = c
        by[c]["registered"] += 1
        st = S["reg_status"][r["registration_id"]]
        by[c][st] += 1
    for p in vis & reg_people:
        by[reg_camp[p]]["visitors"] += 1
    for i in inter:
        if i["event_type"] in ("brochure_download", "event_question_submitted"):
            by[i["campaign_id"]]["intent_actions"] += 1
    for c in T["campaigns"]:
        cid = c["campaign_id"]
        a = by[cid]
        meta = campaign_meta.get(cid, {})
        row = {
            "campaign_id": cid, "campaign": c["campaign_name"], "channel": c.get("channel", ""),
            "owner": meta.get("owner_name") or c.get("owner_name", ""), "status": meta.get("status", "active"),
            "budget": meta.get("budget_inr"), "notes": meta.get("notes", ""),
            "planned_start": c.get("planned_start_at"), "planned_end": c.get("planned_end_at"),
            "spend": a["marketing_spend_inr"], "impressions": a["impressions"], "clicks": a["clicks"],
            "sessions": a["landing_page_sessions"], "anon_starts": a["registration_starts"],
            "identified": a["identified"], "registered": a["registered"], "confirmed": a["confirmed"],
            "cancelled": a["cancelled"], "waitlisted": a["waitlisted"], "interested": a["interested"],
            "visitors": a["visitors"], "opt_outs": optouts.get(cid, 0), "intent_actions": a["intent_actions"],
        }
        row["ident_to_reg"] = pct(row["registered"], row["identified"])
        row["reg_to_conf"] = pct(row["confirmed"], row["registered"])
        row["conf_to_visit"] = pct(row["visitors"], row["confirmed"]) if phase != "pre" else None
        row["cost_per_reg"] = row["spend"] / row["registered"] if row["registered"] else None
        row["cost_per_confirmed"] = row["spend"] / row["confirmed"] if row["confirmed"] else None
        row["cost_per_visitor"] = row["spend"] / row["visitors"] if row["visitors"] and phase != "pre" else None
        row["opt_out_rate"] = pct(row["opt_outs"], row["identified"])
        row["budget_used"] = pct(row["spend"], row["budget"]) if row["budget"] else None
        camps.append(row)
    portfolio = {"cost_per_confirmed": spend / totals["confirmed"] if totals["confirmed"] else None,
                 "cost_per_visitor": rates["cost_per_visitor"], "reg_to_conf": rates["registered_to_confirmed"],
                 "opt_out_rate": pct(totals["opt_outs"], totals["identified"])}
    for row in camps:
        row["recommendation"] = recommend(row, portfolio, phase, settings)

    # ---- timeline
    start = d(ev["history_start"])
    end = min(d(as_of), d(ev["history_end"]))
    days = []
    dm = defaultdict(Counter)
    for r in daily:
        dm[r["activity_date"][:10]]["spend"] += r["marketing_spend_inr"]
        dm[r["activity_date"][:10]]["clicks"] += r["clicks"]
    for p in S["ident"]:
        dm[p["first_seen_at"][:10]]["identified"] += 1
    for r in S["regs"]:
        dm[r["registered_at"][:10]]["registered"] += 1
    cum = Counter()
    cur = start
    while cur <= end:
        k = cur.strftime("%Y-%m-%d")
        for f in ("spend", "identified", "registered", "clicks"):
            cum[f] += dm[k][f]
        days.append({"date": k, "spend": dm[k]["spend"], "identified": dm[k]["identified"], "registered": dm[k]["registered"],
                     "cum_spend": cum["spend"], "cum_identified": cum["identified"], "cum_registered": cum["registered"]})
        cur += timedelta(days=1)
    weekly = defaultdict(lambda: Counter())
    wk_camp = defaultdict(Counter)
    for r in S["regs"]:
        dt = d(r["registered_at"])
        w = (dt - timedelta(days=dt.weekday())).strftime("%Y-%m-%d")
        weekly[w]["registered"] += 1
        wk_camp[w][names.get(r["campaign_id"], r["campaign_id"])] += 1
    for r in daily:
        dt = d(r["activity_date"])
        w = (dt - timedelta(days=dt.weekday())).strftime("%Y-%m-%d")
        weekly[w]["spend"] += r["marketing_spend_inr"]
    weekly_rows = [{"week": w, "registered": weekly[w]["registered"], "spend": weekly[w]["spend"],
                    "by_campaign": dict(wk_camp[w])} for w in sorted(weekly)]

    projection = project(totals, tg, days, days_to_event, phase, ev, as_of)
    diagnosis = diagnose(totals, rates, camps, days, tg, projection, phase, as_of)
    w = diagnosis.pop("_windows")
    l7, p7 = set(w["last7"]), set(w["prev7"])
    dl, dp = Counter(), Counter()
    for r in S["regs"]:
        k = r["registered_at"][:10]
        if k in l7: dl[names.get(r["campaign_id"], r["campaign_id"])] += 1
        elif k in p7: dp[names.get(r["campaign_id"], r["campaign_id"])] += 1
    diagnosis["drivers"] = sorted(({"campaign": c, "last7": dl[c], "prev7": dp[c], "delta": dl[c] - dp[c]}
                                   for c in set(dl) | set(dp)), key=lambda x: x["delta"])
    diagnosis["wow"] = {"last7": sum(dl.values()), "prev7": sum(dp.values())}

    return {"as_of": as_of[:10], "cutoff": cut, "event": ev, "phase": phase, "days_to_event": days_to_event,
            "targets": tg, "totals": totals, "rates": rates, "portfolio": portfolio, "campaigns": camps,
            "daily": days, "weekly": weekly_rows, "projection": projection, "diagnosis": diagnosis,
            "data_quality": ds["quality"], "data_source": ds["source"]}


from .projection import project  # noqa: E402
from .diagnosis import diagnose  # noqa: E402
