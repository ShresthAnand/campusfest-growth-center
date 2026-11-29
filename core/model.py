"""Budget planner: saturating response curve per campaign, calibrated on the
current data (same method as analysis/target_model.py and Slide 1).

identified(s) = P * (1 - exp(-s / (P * c0)))   P = headroom x identified so far
c0 is solved so the curve passes through the campaign's actual (spend, identified).
Down-funnel rates are each campaign's own actuals. Before the event, show-up
uses the 2025 prior because attendance is not observed yet.
"""
import math
from .projection import PRIOR_CONFIRMED_SHOW, PRIOR_WALKIN_RATE

DEFAULT_HEADROOM = {"ambassadors": 2.0, "paid_social": 3.0, "creators": 2.0, "college_partners": 2.0,
                    "referrals": 2.0, "organic": 1.3, "community": 1.5}
STEP = 1000


def calibrate(dash, headroom=None, levers=None):
    headroom = {**DEFAULT_HEADROOM, **(headroom or {})}
    levers = levers or {}
    rows = [c for c in dash["campaigns"] if c["identified"] > 0 and c["spend"] > 0 and c["registered"] > 0]
    post = dash["phase"] != "pre"
    best_reg = max((c["registered"] / c["identified"] for c in rows), default=0)
    best_show = max((c["visitors"] / c["confirmed"] for c in rows if post and c["confirmed"]), default=PRIOR_CONFIRMED_SHOW)
    out = []
    for c in rows:
        I, s = c["identified"], c["spend"]
        reg = c["registered"] / I
        conf = c["confirmed"] / c["registered"] if c["registered"] else 0
        show = (c["visitors"] / c["confirmed"]) if post and c["confirmed"] else PRIOR_CONFIRMED_SHOW
        reg += levers.get("reg_gap_close", 0) * (best_reg - reg)
        show += levers.get("show_gap_close", 0) * (best_show - show)
        h = max(headroom.get(c["channel"], 2.0) * (levers.get("headroom_mult", 1.0) if c["channel"] in levers.get("widen", ()) else 1.0), 1.05)
        P = h * I
        c0 = s / (P * -math.log(1 - I / P))
        out.append({"campaign_id": c["campaign_id"], "campaign": c["campaign"], "channel": c["channel"],
                    "P": P, "c0": c0, "reg": min(reg, 0.97), "conf": conf, "show": min(show, 0.97),
                    "spend_actual": s, "identified_actual": I, "status": c["status"]})
    return out


def ident(ch, s):
    return ch["P"] * (1 - math.exp(-max(s, 0) / (ch["P"] * ch["c0"])))


def vis(ch, s):
    return ident(ch, s) * ch["reg"] * ch["conf"] * ch["show"]


def optimise(chs, budget, floors=None, caps=None):
    floors, caps = floors or {}, caps or {}
    alloc = {c["campaign_id"]: (0 if c["status"] == "stopped" else floors.get(c["campaign_id"], 0)) for c in chs}
    left = budget - sum(alloc.values())
    while left >= STEP:
        best, gain = None, 0
        for c in chs:
            cid = c["campaign_id"]
            if c["status"] == "stopped" or alloc[cid] + STEP > caps.get(cid, budget):
                continue
            g = vis(c, alloc[cid] + STEP) - vis(c, alloc[cid])
            if g > gain:
                best, gain = cid, g
        if not best:
            break
        alloc[best] += STEP
        left -= STEP
    return alloc


def evaluate(chs, alloc, walkin_rate=PRIOR_WALKIN_RATE):
    rows, tot = [], {"spend": 0, "identified": 0, "registered": 0, "confirmed": 0, "reg_visitors": 0}
    for c in chs:
        s = alloc.get(c["campaign_id"], 0)
        i = ident(c, s); r = i * c["reg"]; cf = r * c["conf"]; v = cf * c["show"]
        marg = (vis(c, s + STEP) - vis(c, s))
        rows.append({"campaign_id": c["campaign_id"], "campaign": c["campaign"], "spend": s, "identified": round(i),
                     "registered": round(r), "confirmed": round(cf), "visitors": round(v),
                     "cost_per_visitor": round(s / v) if v >= 1 else None,
                     "marginal_visitors_per_1k": round(marg, 2), "pool_used": round(i / c["P"], 3),
                     "spend_actual": c["spend_actual"]})
        for k, x in (("spend", s), ("identified", i), ("registered", r), ("confirmed", cf), ("reg_visitors", v)):
            tot[k] += x
    tot["walkins"] = tot["reg_visitors"] * walkin_rate
    tot["visitors"] = tot["reg_visitors"] + tot["walkins"]
    tot = {k: round(v) for k, v in tot.items()}
    tot["cost_per_visitor"] = round(tot["spend"] / tot["visitors"]) if tot["visitors"] else None
    return rows, tot


def scenario(dash, allocations=None, budget=None, levers=None, headroom=None, optimise_mix=False):
    """allocations: {campaign_id: rupees}. Missing campaigns keep their actual spend."""
    chs = calibrate(dash, headroom, levers)
    actual = {c["campaign_id"]: c["spend_actual"] for c in chs}
    if optimise_mix:
        floors = {k: round(v * 0.1 / STEP) * STEP for k, v in actual.items()}  # keep 10% of each live channel for testing
        alloc = optimise(chs, budget or sum(actual.values()), floors=floors)
    else:
        alloc = {**actual, **{k: float(v) for k, v in (allocations or {}).items()}}
    rows, tot = evaluate(chs, alloc, (levers or {}).get("walkin_rate", PRIOR_WALKIN_RATE))
    base_rows, base = evaluate(chs, actual)
    return {"allocation": alloc, "rows": rows, "totals": tot, "baseline_totals": base,
            "delta_visitors": tot["visitors"] - base["visitors"],
            "calibrated_on": dash["as_of"], "phase": dash["phase"],
            "note": ("Show-up uses each campaign's actual post-event rate." if dash["phase"] != "pre"
                     else "Before the event, show-up uses the 2025 prior (77% of confirmed).")}
