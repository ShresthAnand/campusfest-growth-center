"""Projected outcomes.

Pacing prior: the share of final registrations reached N days before the
event in the ORIGINAL CampusFest 2025 data (computed once from the bundled
file, not from edits). In a live campaign this curve would come from the
previous edition; replaying 2025 against its own curve is a known, documented
limitation (README).
"""
from datetime import datetime, timedelta
from functools import lru_cache
from .data import original_raw

PRIOR_REG_TO_CONF = 2500 / 2800        # 2025 confirmed on eve / registered
PRIOR_CONFIRMED_SHOW = 1925 / 2500     # 2025 confirmed -> verified attendance
PRIOR_WALKIN_RATE = 125 / 1925         # walk-ins per registered visitor


@lru_cache(maxsize=1)
def _curve():
    raw = original_raw()
    ext = {p["person_id"] for p in raw["people"] if p["person_type"] == "external"}
    seen, dates = set(), []
    for r in raw["registrations"]:
        if r["person_id"] in ext and r["registration_id"] not in seen:
            seen.add(r["registration_id"])
            dates.append(r["registered_at"][:10])
    ev = datetime.strptime(raw["event"][0]["event_starts_at"][:10], "%Y-%m-%d")
    n = len(dates)
    curve = {}
    for dte in range(0, 120):
        cut = (ev - timedelta(days=dte)).strftime("%Y-%m-%d")
        curve[dte] = sum(1 for x in dates if x <= cut) / n
    return curve


def pacing_share(days_to_event):
    c = _curve()
    if days_to_event <= 0:
        return 1.0
    return max(c.get(min(days_to_event, 119), 0.0), 0.01)


def project(totals, tg, days, dte, phase, ev, as_of):
    reg, conf = totals["registered"], totals["confirmed"]
    spend = totals["marketing_spend_inr"]
    last14 = days[-14:] if days else []
    rr_reg = sum(x["registered"] for x in last14) / max(len(last14), 1)
    rr_spend = sum(x["spend"] for x in last14) / max(len(last14), 1)
    if phase == "pre":
        share = pacing_share(dte)
        reg_pacing = reg / share
        reg_runrate = reg + rr_reg * dte
        conf_rate = conf / reg if reg else PRIOR_REG_TO_CONF
        vis = reg_pacing * conf_rate * PRIOR_CONFIRMED_SHOW * (1 + PRIOR_WALKIN_RATE)
        spend_proj = spend + rr_spend * (dte + 2)
        method = (f"Pacing: {reg:,} registered is {share:.0%} of the final count at T-{dte} days on the 2025 curve. "
                  f"Visitors = projected registrations x current confirm rate {conf_rate:.0%} x 2025 show-up "
                  f"{PRIOR_CONFIRMED_SHOW:.0%} x (1 + {PRIOR_WALKIN_RATE:.1%} walk-ins).")
        out = {"registered": round(reg_pacing), "registered_runrate": round(reg_runrate), "visitors": round(vis),
               "spend": round(spend_proj), "pacing_share": round(share, 4), "method": method, "kind": "projection"}
    else:
        out = {"registered": reg, "registered_runrate": reg, "visitors": totals["visitors"], "spend": round(spend),
               "pacing_share": 1.0, "method": "Event has started: actuals shown, no projection.", "kind": "actual"}
    out["vs_target"] = {
        "registered": round(out["registered"] / tg["registered"], 4) if tg["registered"] else None,
        "visitors": round(out["visitors"] / tg["visitors"], 4) if tg["visitors"] else None,
        "spend": round(out["spend"] / tg["budget"], 4) if tg["budget"] else None,
    }
    # registrations needed per remaining day to hit target
    if phase == "pre" and dte > 0:
        out["needed_per_day"] = max(0, round((tg["registered"] - reg) / dte, 1))
        out["current_per_day"] = round(rr_reg, 1)
    return out
