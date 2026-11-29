"""Live KPI values and scale/change/stop status for the five bets."""


def kpi_value(key, dash):
    camps = {c["campaign_id"]: c for c in dash["campaigns"]}
    t = dash["totals"]
    if key == "confirm_rate":
        return dash["rates"]["confirm_rate_7d"]
    if key == "referral_k":
        c = camps.get("C05")
        return round(c["identified"] / t["registered"], 4) if c and t["registered"] else None
    if key == "college_confirm_rate":
        c = camps.get("C04")
        return c and c["reg_to_conf"]
    if key == "ambassador_cpc":
        c = camps.get("C01")
        return c and (round(c["cost_per_confirmed"]) if c["cost_per_confirmed"] else None)
    return None


def evaluate(initiatives, dash):
    out = []
    for i in initiatives:
        k = i.get("kpi", {})
        val = kpi_value(k.get("key"), dash) if k.get("type") == "auto" else i.get("manual_value")
        status = "no data"
        if val is not None:
            val = float(val)
            hi = i["direction"] == "higher"
            if (val >= i["scale"]) if hi else (val <= i["scale"]):
                status = "scale"
            elif (val < i["stop"]) if hi else (val >= i["stop"]):
                status = "stop"
            else:
                status = "change"
        if i.get("status_override"):
            status = i["status_override"]
        out.append({**i, "kpi_value": val, "status": status,
                    "next_action": i["actions"].get(status, "Enter or wait for KPI data.")})
    return out
