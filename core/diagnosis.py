"""Automatic diagnosis: bottleneck stage, week-over-week drivers, alerts."""
from collections import Counter


def diagnose(totals, rates, camps, days, tg, proj, phase, as_of):
    out = {"alerts": [], "bottleneck": None, "drivers": [], "stage_losses": []}
    # --- stage losses (people who dropped at each step)
    losses = [
        ("identified → registered", totals["identified"] - totals["registered"],
         "Identified people who never completed a registration."),
        ("registered → confirmed", totals["registered"] - totals["confirmed"],
         "Registrations not in confirmed status (cancelled, waitlisted or still interested)."),
    ]
    if phase != "pre":
        losses.append(("confirmed → attended", totals["confirmed"] - (totals["visitors_registered"]),
                       "Confirmed registrants with no verified admission."))
    out["stage_losses"] = [{"stage": s, "lost": n, "meaning": m} for s, n, m in losses]
    if losses:
        b = max(losses, key=lambda x: x[1])
        worst = None
        key = {"identified → registered": "ident_to_reg", "registered → confirmed": "reg_to_conf",
               "confirmed → attended": "conf_to_visit"}[b[0]]
        rated = [c for c in camps if c.get(key) is not None and c["registered"] >= 30]
        if rated:
            worst = min(rated, key=lambda c: c[key])
            best = max(rated, key=lambda c: c[key])
        out["bottleneck"] = {"stage": b[0], "lost": b[1], "meaning": b[2],
                             "worst_campaign": worst and {"campaign": worst["campaign"], "rate": worst[key]},
                             "best_campaign": worst and {"campaign": best["campaign"], "rate": best[key]}}

    # --- week-over-week drivers (registrations, last 7 days vs prior 7)
    last7 = {x["date"] for x in days[-7:]}
    prev7 = {x["date"] for x in days[-14:-7]}
    # campaign-level weekly counts come from the caller's camps? recompute from daily isn't per campaign,
    # so drivers are attached by dashboard via 'weekly_by_campaign' when available.
    out["_windows"] = {"last7": sorted(last7), "prev7": sorted(prev7)}

    # --- alerts
    A = out["alerts"]
    vt = proj.get("vs_target", {})
    if phase == "pre" and vt.get("registered") is not None:
        lvl = "risk" if vt["registered"] < 0.9 else ("watch" if vt["registered"] < 1.0 else "ok")
        A.append({"level": lvl, "title": f"Registrations projected at {vt['registered']:.0%} of target",
                  "detail": f"Projected {proj['registered']:,} vs goal {tg['registered']:,.0f}. "
                            f"Need {proj.get('needed_per_day', 0)} per day; last 14 days averaged {proj.get('current_per_day', 0)}.",
                  "evidence": "projection"})
    if phase != "pre":
        r = totals["visitors"] / tg["visitors"] if tg["visitors"] else 0
        A.append({"level": "ok" if r >= 1 else "risk", "title": f"Verified visitors {totals['visitors']:,} = {r:.0%} of goal",
                  "detail": f"Goal {tg['visitors']:,.0f}. Walk-ins {totals['walkins']}.", "evidence": "actual"})
    if vt.get("spend") and vt["spend"] > 1.0:
        A.append({"level": "risk", "title": f"Spend projected at {vt['spend']:.0%} of budget",
                  "detail": f"Projected ₹{proj['spend']:,} vs budget ₹{tg['budget']:,.0f}.", "evidence": "projection"})
    for c in camps:
        rec = c["recommendation"]
        if rec["action"] == "stop":
            A.append({"level": "risk", "title": f"{c['campaign']}: stop or rework", "detail": rec["why"], "evidence": rec["evidence"]})
        elif rec["action"] == "scale":
            A.append({"level": "ok", "title": f"{c['campaign']}: candidate to scale", "detail": rec["why"], "evidence": rec["evidence"]})
        if c.get("budget") and c["spend"] > c["budget"]:
            A.append({"level": "watch", "title": f"{c['campaign']} over its budget",
                      "detail": f"Spent ₹{c['spend']:,.0f} of ₹{c['budget']:,.0f}.", "evidence": "actual"})
    return out
