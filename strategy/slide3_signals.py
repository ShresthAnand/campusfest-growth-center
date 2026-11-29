"""Slide 3: which early signals predict attendance, and where are the
scale / change / stop lines?  Run: python3 strategy/slide3_signals.py

Part A mines the 2025 data for leading indicators (signals visible before the
event that predict verified attendance).
Part B uses the calibrated model to find each bet's break-even point: the
lever strength at which its cost per extra visitor equals the return on the
fallback use of money (putting it back into Paid Social at the margin).
"""
import json, os, collections as C
from datetime import datetime, timedelta
from common import load, ts, pct
import target_model as t

HERE = os.path.dirname(os.path.abspath(__file__))
EVENT = datetime(2025, 4, 12)

people, _, _ = load("attendee__people", "person_id")
inter, _, _ = load("attendee__interest_and_engagement", "interaction_id")
regs, _, _ = load("attendee__registrations", "registration_id")
hist, _, _ = load("attendee__registration_history", "history_id")
chk, _, _ = load("attendee__check_ins", "event_id")
ext = {p["person_id"] for p in people if p["person_type"] == "external"}
visitors = {c["person_id"] for c in chk if c["result"] == "admitted" and c["verification"] == "verified"} & ext
reg_ext = [r for r in regs if r["person_id"] in ext]
reg_by_person = {r["person_id"]: r for r in reg_ext}

print("=" * 76, "\nA1. Attendance rate of REGISTERED people by pre-event engagement signal")
acts = C.defaultdict(set)
for i in inter:
    if ts(i["occurred_at"]) < EVENT:
        acts[i["event_type"]].add(i["person_id"])
regset = set(reg_by_person)
base_rate = len(visitors & regset) / len(regset)
sig = []
for e in ["nurture_email_sent", "nurture_email_opened", "nurture_email_clicked", "brochure_download",
          "event_question_submitted", "page_visit", "opted_out"]:
    have = acts[e] & regset
    if not have or not (regset - have):
        continue
    r_have = len(have & visitors) / len(have)
    no = regset - have
    r_no = len(no & visitors) / len(no)
    sig.append(dict(signal=e, n=len(have), attend=r_have, attend_without=r_no, lift=r_have - r_no))
    print(f"  {e:26s} n={len(have):5d}  attend {r_have:5.1%}  without {r_no:5.1%}  lift {100*(r_have-r_no):+5.1f}pp")
print(f"  (all registered: {base_rate:.1%})")

print("\nA2. Email engagement among people who received nurture email")
sent = acts["nurture_email_sent"]
for lab, s in [("opened", acts["nurture_email_opened"]), ("clicked", acts["nurture_email_clicked"]),
               ("opted out", acts["opted_out"])]:
    print(f"  {lab:10s} {pct(len(s & sent), len(sent))} of {len(sent)} recipients")
for lab, grp in [("sent, not opened", sent - acts["nurture_email_opened"]),
                 ("opened, not clicked", acts["nurture_email_opened"] - acts["nurture_email_clicked"]),
                 ("clicked", acts["nurture_email_clicked"])]:
    g = grp & sent
    gr = g & regset
    print(f"  {lab:20s} n={len(g):4d}  registered {pct(len(gr), len(g)):>6s}  attended {pct(len(g & visitors), len(g)):>6s}")

print("\nA3. Attendance by time from registration to confirmation (latest pre-event history)")
first_conf = {}
for h in sorted(hist, key=lambda h: ts(h["effective_at"])):
    if h["status"] == "confirmed" and h["registration_id"] not in first_conf:
        first_conf[h["registration_id"]] = ts(h["effective_at"])
buckets = C.defaultdict(lambda: [0, 0])
for r in reg_ext:
    fc = first_conf.get(r["registration_id"])
    if fc is None or fc >= EVENT:
        b = "never confirmed pre-event"
    else:
        d = (fc - ts(r["registered_at"])).total_seconds() / 3600
        b = "≤24h" if d <= 24 else "24–72h" if d <= 72 else ">72h"
    buckets[b][0] += 1
    buckets[b][1] += r["person_id"] in visitors
conf_speed = []
for b in ["≤24h", "24–72h", ">72h", "never confirmed pre-event"]:
    n, a = buckets[b]
    conf_speed.append(dict(bucket=b, n=n, attend=a / n if n else None))
    print(f"  {b:26s} n={n:5d}  attended {pct(a, n)}")

print("\nA4. Attendance by registration lead time (weeks before event)")
lead = C.defaultdict(lambda: [0, 0])
for r in reg_ext:
    w = (EVENT - ts(r["registered_at"])).days // 7
    k = "0-1 wk" if w < 1 else "1-2 wk" if w < 2 else "2-4 wk" if w < 4 else "4-8 wk" if w < 8 else "8+ wk"
    lead[k][0] += 1
    lead[k][1] += r["person_id"] in visitors
for k in ["0-1 wk", "1-2 wk", "2-4 wk", "4-8 wk", "8+ wk"]:
    n, a = lead[k]
    print(f"  {k:8s} n={n:5d}  attended {pct(a, n)}")

print("\nA5. 2025 pacing curve: share of final registrations reached by T-minus week")
final = len(reg_ext)
pacing = []
for w in [10, 8, 6, 5, 4, 3, 2, 1, 0]:
    cutoff = EVENT - timedelta(weeks=w)
    n = sum(1 for r in reg_ext if ts(r["registered_at"]) < cutoff)
    pacing.append(dict(t_minus_weeks=w, cum_reg=n, share=n / final))
    print(f"  T-{w:<2d} {n:5d}  {n/final:5.1%}")

print("\nA6. Cancellations and waitlist before event (status at event start)")

from common import latest_by
lat = latest_by(hist, "registration_id", "effective_at", EVENT - timedelta(seconds=1))
st = C.Counter(lat[r["registration_id"]]["status"] for r in reg_ext if r["registration_id"] in lat)
print(f"  {dict(st)}  cancel rate {pct(st['cancelled'], final)}")

# ---------------------------------------------------------------- Part B
print("=" * 76, "\nB. Break-even thresholds (model)")
ST_ROWS, ST = t.run(stretch=True)
ps = next(r for r in ST_ROWS if r["channel"] == "Paid Social")
fallback = 1000 / ps["marginal_visitors_per_1k"]
print(f"  fallback = marginal Paid Social at stretch spend: {ps['marginal_visitors_per_1k']:.2f} visitors/₹1k = ₹{fallback:,.0f} per visitor")

# Lifecycle: what show/reg gap-closure makes ₹20k pay back at the fallback rate?
S25 = {c["campaign"]: c["spend"] for c in t.M["campaigns"]}
OFF = dict(show_gap_close=0, reg_gap_close=0, widen=(), walkin_rate=t.WALKIN_RATE, lever_cost=0)
b0 = t.run(alloc=S25, levers=OFF)[1]["visitors"]
need = 20000 / fallback
lo, hi = 0.0, 0.5
for _ in range(40):
    mid = (lo + hi) / 2
    v = t.run(alloc=S25, levers=dict(OFF, show_gap_close=mid, reg_gap_close=mid, lever_cost=20000))[1]["visitors"]
    lo, hi = (mid, hi) if v - b0 < need else (lo, mid)
chs = t.channels(False)
best_show = max(c["show"] for c in chs)
best_reg = max(c["reg"] for c in chs)
w_show = sum(c["ident25"] * c["reg"] * c["conf"] * (c["show"] + hi * (best_show - c["show"])) for c in chs) / \
         sum(c["ident25"] * c["reg"] * c["conf"] for c in chs)
w_show0 = sum(c["ident25"] * c["reg"] * c["conf"] * c["show"] for c in chs) / sum(c["ident25"] * c["reg"] * c["conf"] for c in chs)
w_show_plan = sum(c["ident25"] * c["reg"] * c["conf"] * (c["show"] + 0.5 * (best_show - c["show"])) for c in chs) / \
              sum(c["ident25"] * c["reg"] * c["conf"] for c in chs)
print(f"  Lifecycle: needs +{need:.0f} visitors -> gap closure {hi:.0%} (plan 50%)."
      f"  Confirmed->attended {w_show0:.1%} -> break-even {w_show:.1%} | plan {w_show_plan:.1%}")

# Referral: implied referred-identified per registrant in plan; break-even on cost
ref = next(r for r in ST_ROWS if r["channel"] == "Student Referrals")
k_plan = ref["identified"] / ST["registered"]
ref25 = next(c for c in t.M["campaigns"] if c["campaign"] == "Student Referrals")
k25 = ref25["identified"] / 2800
print(f"  Referral: referred people per registrant 2025 {k25:.3f} | plan {k_plan:.3f} | ₹/referred visitor plan ₹{ref['cost_per_visitor']:,.0f}")

# Squad: identified per signed college assumption
sq = [r for r in ST_ROWS if r["channel"] in ("College Partnerships", "Community Groups")]
sq_ident = sum(r["identified"] for r in sq)
sq_vis = sum(r["visitors"] for r in sq)
print(f"  Squad: plan identified {sq_ident:,.0f}, visitors {sq_vis:,.0f} -> at 40 colleges = {sq_ident/40:.0f} people/college, "
      f"~{sq_ident/40/10:.1f} squads of 10 per college")

amb = next(r for r in ST_ROWS if r["channel"] == "Campus Ambassadors")
print(f"  Ambassador: plan registrations {amb['registered']:,.0f} over 8 weeks; ₹/visitor {amb['cost_per_visitor']:,.0f}; "
      f"marginal ₹/visitor {1000/amb['marginal_visitors_per_1k']:,.0f}")

json.dump(dict(signals=sig, confirm_speed=conf_speed, pacing=pacing, fallback_cpv=fallback,
               lifecycle=dict(break_even_gap=hi, show_now=w_show0, show_break_even=w_show, show_plan=w_show_plan),
               referral=dict(k2025=k25, k_plan=k_plan), squad=dict(ident=sq_ident, visitors=sq_vis)),
          open(os.path.join(HERE, "out", "slide3_signals.json"), "w"), indent=2)
