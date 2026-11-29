"""Slide 1 target model for CampusFest (Challenge A, Mumbai).
Run after attendee_funnel.py:  python3 strategy/target_model.py

Method
------
1. Each channel gets a saturating response curve calibrated so it passes exactly
   through its 2025 (spend, identified people) point:
       identified(s) = P * (1 - exp(-s / (P * c0)))
   P = pool = headroom multiplier x 2025 identified (ASSUMPTION per channel);
   c0 (marginal cost of the first person) is solved from the 2025 point.
2. Down-funnel rates per channel come from the 2025 data (SOURCED):
   identified -> registered -> confirmed -> verified visitor.
3. Walk-ins are added as a share of registered visitors (2025: 125 / 1,925).
4. The budget is allocated in Rs1,000 steps to the channel with the highest
   marginal visitors per rupee, subject to floors/caps (greedy is optimal for
   concave curves).
5. Visitors are capped at venue capacity (ASSUMPTION).
Prints validation (2025 mix reproduces 2025), base, stretch, sensitivity and a
Monte Carlo range; writes strategy/out/target_model.json.
"""
import json, math, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(HERE, "out", "attendee_metrics.json")))
STEP = 1000

# ---------------------------------------------------------------- assumptions
# headroom = how many times last year's identified people the channel could
# reach at very high spend.  floor/cap in Rs.  Rationale lives in MODEL.md.
ASSUME = {
    "Campus Ambassadors":   dict(headroom=2.0, floor=20000, cap=90000),
    "Paid Social":          dict(headroom=3.0, floor=25000, cap=120000),
    "Creator Partners":     dict(headroom=2.0, floor=10000, cap=80000),
    "College Partnerships": dict(headroom=2.0, floor=20000, cap=90000),
    "Student Referrals":    dict(headroom=2.0, floor=10000, cap=70000),
    "Organic Search":       dict(headroom=1.3, floor=8000,  cap=25000),
    "Community Groups":     dict(headroom=1.5, floor=8000,  cap=40000),
}
BUDGET = 300000                   # 2025 revised approved budget (sourced)
CAPACITY = 4000                   # unique external visitors over 2 days (assumption)
WALKIN_RATE = 125 / 1925          # sourced: walk-ins per registered visitor

# stretch levers (assumptions, each anchored to the best 2025 channel)
STRETCH = dict(
    lever_cost=28000,             # 20k lifecycle (WhatsApp reminders, QR tickets, deposit admin) + 8k day-of walk-in desk
    show_gap_close=0.5,           # close half the gap to best confirmed->attended (College 91.7%)
    reg_gap_close=0.5,            # close half the gap to best identified->registered (College 90%)
    headroom_mult=1.25,           # squad passes / referral rewards / ambassador league widen these pools 25%
    widen=("College Partnerships", "Community Groups", "Student Referrals", "Campus Ambassadors"),
    walkin_rate=0.10,             # on-ground day passes / campus activations
)


def channels(stretch=False, over=None, levers=None):
    """levers (dict) overrides STRETCH keys; used by slide2_bets.py to switch ideas on one at a time."""
    over = over or {}
    L = dict(STRETCH, **(levers or {})) if (stretch or levers) else None
    out = []
    best_reg = max(c["registered"] / c["identified"] for c in M["campaigns"])
    best_show = max(c["visitors"] / c["confirmed"] for c in M["campaigns"])
    for c in M["campaigns"]:
        a = dict(ASSUME[c["campaign"]])
        I, s = c["identified"], c["spend"]
        reg = c["registered"] / I
        conf = c["confirmed"] / c["registered"]
        show = c["visitors"] / c["confirmed"]
        h = a["headroom"] * over.get("headroom_mult", 1.0)
        if L:
            reg += L["reg_gap_close"] * (best_reg - reg)
            show += L["show_gap_close"] * (best_show - show)
            if c["campaign"] in L["widen"]:
                h *= L["headroom_mult"]
        reg = min(0.97, reg + over.get("reg_pp", 0))
        show = min(0.97, show + over.get("show_pp", 0))
        P = max(h, 1.05) * I          # a pool can't be smaller than what 2025 already reached
        c0 = s / (P * -math.log(1 - I / P)) * over.get("cost_mult", 1.0)
        out.append(dict(name=c["campaign"], P=P, c0=c0, reg=reg, conf=conf, show=show,
                        floor=a["floor"], cap=a["cap"], spend25=s, ident25=I,
                        clicks_per_ident=c["clicks"] / I))
    return out


def ident(ch, s):
    return ch["P"] * (1 - math.exp(-s / (ch["P"] * ch["c0"])))


def visitors_from(ch, s):
    return ident(ch, s) * ch["reg"] * ch["conf"] * ch["show"]


def allocate(chs, budget):
    alloc = {c["name"]: c["floor"] for c in chs}
    left = budget - sum(alloc.values())
    assert left >= 0, "floors exceed budget"
    while left >= STEP:
        best, gain = None, 0
        for c in chs:
            s = alloc[c["name"]]
            if s + STEP > c["cap"]:
                continue
            g = visitors_from(c, s + STEP) - visitors_from(c, s)
            if g > gain:
                best, gain = c, g
        if not best:
            break
        alloc[best["name"]] += STEP
        left -= STEP
    return alloc


def evaluate(chs, alloc, walkin_rate):
    rows, T = [], dict(spend=0, reach_clicks=0, identified=0, registered=0, confirmed=0, reg_visitors=0)
    for c in chs:
        s = alloc[c["name"]]
        i = ident(c, s); r = i * c["reg"]; cf = r * c["conf"]; v = cf * c["show"]
        marg = (visitors_from(c, s + STEP) - visitors_from(c, s)) / STEP * 1000
        rows.append(dict(channel=c["name"], spend=s, identified=i, registered=r, confirmed=cf, visitors=v,
                         cost_per_visitor=s / v if v else None, marginal_visitors_per_1k=marg,
                         pool_used=i / c["P"]))
        for k, x in (("spend", s), ("reach_clicks", i * c["clicks_per_ident"]), ("identified", i),
                     ("registered", r), ("confirmed", cf), ("reg_visitors", v)):
            T[k] += x
    T["walkins"] = T["reg_visitors"] * walkin_rate
    T["visitors_uncapped"] = T["reg_visitors"] + T["walkins"]
    T["visitors"] = min(CAPACITY, T["visitors_uncapped"])
    T["cost_per_visitor"] = T["spend"] / T["visitors"]
    return rows, T


def run(stretch=False, budget=BUDGET, over=None, alloc=None, levers=None, floors=None, caps=None):
    """floors/caps: optional {channel: rs} overrides, e.g. to lock a channel at its 2025 spend."""
    chs = channels(stretch, over, levers)
    for c in chs:
        c["floor"] = (floors or {}).get(c["name"], c["floor"])
        c["cap"] = (caps or {}).get(c["name"], c["cap"])
    L = dict(STRETCH, **(levers or {})) if (stretch or levers) else None
    lever_cost = L["lever_cost"] if L else 0
    alloc = alloc or allocate(chs, budget - lever_cost)
    wr = L["walkin_rate"] if L else WALKIN_RATE
    rows, T = evaluate(chs, alloc, wr * (over or {}).get("walkin_mult", 1.0))
    T["spend"] += lever_cost
    T["cost_per_visitor"] = T["spend"] / T["visitors"]
    return rows, T


def show(title, rows, T):
    print("=" * 78, f"\n{title}")
    print(f"  {'channel':22s}{'spend':>9s}{'ident':>7s}{'reg':>7s}{'visit':>7s}{'₹/visit':>9s}{'marg/₹1k':>10s}{'pool':>7s}")
    for r in rows:
        print(f"  {r['channel']:22s}{r['spend']:>9,.0f}{r['identified']:>7,.0f}{r['registered']:>7,.0f}{r['visitors']:>7,.0f}"
              f"{r['cost_per_visitor']:>9,.0f}{r['marginal_visitors_per_1k']:>10.2f}{r['pool_used']:>7.0%}")
    print(f"  TOTAL spend ₹{T['spend']:,.0f} | clicks {T['reach_clicks']:,.0f} -> identified {T['identified']:,.0f} -> "
          f"registered {T['registered']:,.0f} -> confirmed {T['confirmed']:,.0f} -> reg visitors {T['reg_visitors']:,.0f} "
          f"+ walk-ins {T['walkins']:,.0f} = VISITORS {T['visitors']:,.0f}  (₹{T['cost_per_visitor']:,.0f}/visitor)")


if __name__ == "__main__":
    # 1) validation: 2025 allocation must reproduce 2025 actuals
    actual25 = {c["campaign"]: c["spend"] for c in M["campaigns"]}
    rows, T = run(alloc=actual25)
    show("VALIDATION: 2025 spend mix through the model (actual 2025 = 2,050 visitors, 2,800 registered)", rows, T)

    base_rows, B = run()
    show(f"BASE CASE: same ₹{BUDGET:,} budget, 2025 conversion rates, reallocated mix", base_rows, B)

    st_rows, S = run(stretch=True)
    show(f"STRETCH: same ₹{BUDGET:,} (₹{STRETCH['lever_cost']:,} on conversion levers) + pools x{STRETCH['headroom_mult']}", st_rows, S)

    # bridge: decompose stretch uplift lever by lever (cumulative)
    print("=" * 78, "\nBRIDGE 2025 -> base -> stretch (cumulative, visitors)")
    print(f"  2025 actual mix                       {T['visitors']:>7,.0f}")
    print(f"  + reallocate same budget (base)       {B['visitors']:>7,.0f}  (+{B['visitors']-T['visitors']:,.0f})")
    saved = dict(STRETCH)
    prev = B["visitors"]
    steps = [("+ ₹28k to levers (less media)", dict(show_gap_close=0, reg_gap_close=0, headroom_mult=1.0, walkin_rate=WALKIN_RATE)),
             ("+ no-show reduction", dict(reg_gap_close=0, headroom_mult=1.0, walkin_rate=WALKIN_RATE)),
             ("+ registration completion", dict(headroom_mult=1.0, walkin_rate=WALKIN_RATE)),
             ("+ wider referral/college pools", dict(walkin_rate=WALKIN_RATE)),
             ("+ walk-in activations", dict())]
    for lab, ov in steps:
        STRETCH.update(saved); STRETCH.update(ov)
        _, X = run(stretch=True)
        print(f"  {lab:38s}{X['visitors']:>7,.0f}  ({X['visitors']-prev:+,.0f})")
        prev = X["visitors"]
    STRETCH.update(saved)

    # sensitivity on base
    print("=" * 78, "\nSENSITIVITY (base case visitors, one input at a time)")
    sens = []
    for lab, lo, hi in [("Pool headroom ±25%", dict(headroom_mult=0.75), dict(headroom_mult=1.25)),
                        ("Acquisition cost ±20%", dict(cost_mult=1.2), dict(cost_mult=0.8)),
                        ("Identified→registered ±5pp", dict(reg_pp=-0.05), dict(reg_pp=0.05)),
                        ("Confirmed→attended ±5pp", dict(show_pp=-0.05), dict(show_pp=0.05)),
                        ("Walk-ins ±50%", dict(walkin_mult=0.5), dict(walkin_mult=1.5))]:
        l = run(over=lo)[1]["visitors"]; h = run(over=hi)[1]["visitors"]
        sens.append(dict(input=lab, low=l, high=h))
        print(f"  {lab:30s} {l:>6,.0f} .. {h:>6,.0f}   (swing {h-l:,.0f})")
    for b in (250000, 350000, 400000):
        print(f"  budget ₹{b:,}: {run(budget=b)[1]['visitors']:,.0f} visitors")

    # Monte Carlo on base: all uncertain inputs at once
    random.seed(7)
    sims = []
    for _ in range(3000):
        ov = dict(headroom_mult=random.uniform(0.75, 1.25), cost_mult=random.uniform(0.85, 1.25),
                  reg_pp=random.uniform(-0.05, 0.03), show_pp=random.uniform(-0.06, 0.03),
                  walkin_mult=random.uniform(0.5, 1.5))
        sims.append(run(over=ov)[1]["visitors"])
    sims.sort()
    q = lambda p: sims[int(p * len(sims))]
    print(f"\nMONTE CARLO (base, 3,000 runs): P10 {q(.10):,.0f} | P50 {q(.50):,.0f} | P90 {q(.90):,.0f}")
    print(f"  probability base beats 2025 actual (2,050): {sum(x > 2050 for x in sims)/len(sims):.0%}")
    print(f"  probability base beats 2025 revised goal (2,200): {sum(x > 2200 for x in sims)/len(sims):.0%}")

    json.dump(dict(assumptions=dict(channels=ASSUME, budget=BUDGET, capacity=CAPACITY, walkin_rate=WALKIN_RATE, stretch=STRETCH),
                   validation=dict(rows=rows, total=T), base=dict(rows=base_rows, total=B),
                   stretch=dict(rows=st_rows, total=S), sensitivity=sens,
                   monte_carlo=dict(p10=q(.1), p50=q(.5), p90=q(.9))),
              open(os.path.join(HERE, "out", "target_model.json"), "w"), indent=2)
    print("wrote strategy/out/target_model.json")
