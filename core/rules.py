"""Scale / change / stop rules for campaigns. Thresholds live in settings so the
team (or a reviewer) can change them and watch recommendations move."""

DEFAULTS = {
    # after the event: cost per verified visitor, rupees
    "post_scale_cpv": 110, "post_stop_cpv": 220,
    # before the event: cost per confirmed registration vs portfolio average
    "pre_scale_ratio": 0.8, "pre_stop_ratio": 1.5,
    # quality guards
    "max_optout_ratio": 2.0,          # campaign opt-out rate vs portfolio
    "min_conf_gap_pp": 5,             # confirm rate may trail portfolio by at most this
    "min_registrations": 30,          # below this, evidence is too thin to judge
}


def recommend(row, portfolio, phase, settings):
    s = {**DEFAULTS, **(settings or {}).get("thresholds", {})}
    if row["status"] == "stopped":
        return {"action": "stopped", "why": "Campaign marked stopped by the team.", "evidence": "manual"}
    if row["registered"] < s["min_registrations"]:
        return {"action": "insufficient data",
                "why": f"Only {row['registered']} registrations; need {s['min_registrations']} before judging.",
                "evidence": "thin"}
    reasons = []
    opt_ratio = (row["opt_out_rate"] or 0) / portfolio["opt_out_rate"] if portfolio.get("opt_out_rate") else 0
    conf_gap = ((portfolio["reg_to_conf"] or 0) - (row["reg_to_conf"] or 0)) * 100
    quality_bad = opt_ratio > s["max_optout_ratio"] or conf_gap > s["min_conf_gap_pp"]
    if opt_ratio > s["max_optout_ratio"]:
        reasons.append(f"opt-out rate {row['opt_out_rate']:.1%} is {opt_ratio:.1f}x the portfolio")
    if conf_gap > s["min_conf_gap_pp"]:
        reasons.append(f"confirm rate trails portfolio by {conf_gap:.0f}pp")

    if phase != "pre" and row.get("cost_per_visitor"):
        cpv = row["cost_per_visitor"]
        basis = f"₹{cpv:,.0f} per verified visitor (scale ≤ ₹{s['post_scale_cpv']}, stop ≥ ₹{s['post_stop_cpv']})"
        if cpv >= s["post_stop_cpv"]:
            action = "stop"
        elif cpv <= s["post_scale_cpv"] and not quality_bad:
            action = "scale"
        else:
            action = "change"
    else:
        cpc, port = row.get("cost_per_confirmed"), portfolio.get("cost_per_confirmed")
        if not cpc or not port:
            return {"action": "insufficient data", "why": "No confirmed registrations or spend yet.", "evidence": "thin"}
        ratio = cpc / port
        basis = (f"₹{cpc:,.0f} per confirmed registration = {ratio:.2f}x portfolio ₹{port:,.0f} "
                 f"(scale ≤ {s['pre_scale_ratio']}x, stop ≥ {s['pre_stop_ratio']}x)")
        if ratio >= s["pre_stop_ratio"]:
            action = "stop"
        elif ratio <= s["pre_scale_ratio"] and not quality_bad:
            action = "scale"
        else:
            action = "change"
    why = basis + ("; " + "; ".join(reasons) if reasons else "")
    return {"action": action, "why": why, "evidence": "post-event outcome" if phase != "pre" else "leading indicators"}
