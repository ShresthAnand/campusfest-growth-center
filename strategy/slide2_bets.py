"""Slide 2: score and rank the five bets with the calibrated model.
Run: python3 strategy/slide2_bets.py   (needs strategy/out/attendee_metrics.json)

For each idea:
  * isolated uplift  = idea alone on top of the 2025 spend mix
  * cumulative uplift = ideas added in rank order (ends at the stretch plan)
Score = isolated visitors x confidence / cost (Rs k), i.e. confidence-weighted
visitors per Rs1k ("cost-adjusted ICE"); ease and dependencies break ties.
"""
import json, os
import target_model as t

HERE = os.path.dirname(os.path.abspath(__file__))
S25 = {c["campaign"]: c["spend"] for c in t.M["campaigns"]}
ST_ROWS, ST = t.run(stretch=True)
ST_ALLOC = {r["channel"]: r["spend"] for r in ST_ROWS}
OFF = dict(show_gap_close=0, reg_gap_close=0, widen=(), walkin_rate=t.WALKIN_RATE, lever_cost=0)

# idea -> (lever settings, channels it scales to stretch spend, confidence, ease 1-5, launch weeks)
IDEAS = {
    "Lifecycle conversion engine": dict(levers=dict(show_gap_close=0.5, reg_gap_close=0.5, lever_cost=20000),
                                        scale=(), conf=0.7, ease=5, weeks=2),
    "College Squad Passes": dict(levers=dict(widen=("College Partnerships", "Community Groups")),
                                 scale=("College Partnerships", "Community Groups"), conf=0.8, ease=3, weeks=4),
    "Referral Flywheel": dict(levers=dict(widen=("Student Referrals",)),
                              scale=("Student Referrals",), conf=0.8, ease=4, weeks=2),
    "Ambassador League": dict(levers=dict(widen=("Campus Ambassadors",)),
                              scale=("Campus Ambassadors",), conf=0.6, ease=3, weeks=3),
    "Day-of walk-in capture": dict(levers=dict(walkin_rate=t.STRETCH["walkin_rate"], lever_cost=8000),
                                   scale=(), conf=0.5, ease=4, weeks=1),
}
CUT = ("Paid Social", "Creator Partners", "Organic Search")   # funded by trimming these to stretch level


def scenario(active):
    """Visitors and spend with a set of ideas switched on; other channels stay at 2025 spend."""
    lev = dict(OFF)
    lev["widen"] = ()
    alloc = dict(S25)
    for name in active:
        if name == "_fund":
            for ch in CUT:
                alloc[ch] = ST_ALLOC[ch]
            continue
        i = IDEAS[name]
        for k, v in i["levers"].items():
            if k == "widen":
                lev["widen"] = tuple(lev["widen"]) + v
            elif k == "lever_cost":
                lev["lever_cost"] += v
            else:
                lev[k] = v
        for ch in i["scale"]:
            alloc[ch] = ST_ALLOC[ch]
    _, T = t.run(alloc=alloc, levers=lev)
    return T


base = scenario([])
print(f"2025 mix: {base['visitors']:,.0f} visitors on ₹{base['spend']:,.0f}\n")
rows = []
for name, i in IDEAS.items():
    T = scenario([name])
    dv, dc = T["visitors"] - base["visitors"], T["spend"] - base["spend"]
    score = dv * i["conf"] / (dc / 1000)
    rows.append(dict(idea=name, d_visitors=dv, d_cost=dc, per_1k=dv / dc * 1000, conf=i["conf"],
                     ease=i["ease"], weeks=i["weeks"], score=score,
                     marginal_cpv=dc / dv if dv else None))
fund = scenario(["_fund"])
print(f"Funding move (trim {', '.join(CUT)} to stretch level): {fund['visitors']-base['visitors']:+,.0f} visitors, "
      f"{fund['spend']-base['spend']:+,.0f} ₹\n")

rows.sort(key=lambda r: (-r["score"], -r["ease"]))
print(f"{'rank':4s} {'idea':30s}{'Δvisit':>8s}{'Δ₹':>9s}{'vis/₹1k':>9s}{'₹/extra':>9s}{'conf':>6s}{'ease':>5s}{'wks':>4s}{'score':>7s}")
for k, r in enumerate(rows, 1):
    r["rank"] = k
    print(f"{k:<4d} {r['idea']:30s}{r['d_visitors']:>+8,.0f}{r['d_cost']:>+9,.0f}{r['per_1k']:>9.2f}{r['marginal_cpv']:>9,.0f}"
          f"{r['conf']:>6.1f}{r['ease']:>5d}{r['weeks']:>4d}{r['score']:>7.2f}")

print("\nCUMULATIVE in rank order (+ funding move first, so spend stays ≤ ₹3.0L)")
active, prev = ["_fund"], fund
print(f"  start: 2025 mix {base['visitors']:,.0f} -> after funding cut {fund['visitors']:,.0f} (₹{fund['spend']:,.0f})")
cum = []
for r in rows:
    active.append(r["idea"])
    T = scenario(active)
    cum.append(dict(idea=r["idea"], visitors=T["visitors"], spend=T["spend"], delta=T["visitors"] - prev["visitors"]))
    print(f"  + {r['idea']:30s} {T['visitors']:>6,.0f} ({T['visitors']-prev['visitors']:+,.0f})  spend ₹{T['spend']:,.0f}")
    prev = T
print(f"  stretch plan check: {ST['visitors']:,.0f} visitors on ₹{ST['spend']:,.0f}")

# overlap check: ideas are not additive because they share the down-funnel levers
iso_sum = sum(r["d_visitors"] for r in rows) + fund["visitors"] - base["visitors"]
print(f"\nsum of isolated uplifts + funding {iso_sum:+,.0f} vs combined {prev['visitors']-base['visitors']:+,.0f} "
      f"-> interaction {prev['visitors']-base['visitors']-iso_sum:+,.0f}")

json.dump(dict(base=base, funding=fund, ranked=rows, cumulative=cum, stretch=ST),
          open(os.path.join(HERE, "out", "slide2_bets.json"), "w"), indent=2)
