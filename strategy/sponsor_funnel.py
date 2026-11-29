"""CampusFest 2025 sponsor funnel (Challenge B). Run: python3 strategy/sponsor_funnel.py
Writes strategy/out/sponsor_metrics.json."""
import json, os, collections as C
from datetime import datetime, timedelta
from common import load, ts, num, latest_by, pct, inr

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
CUTOFF = datetime(2025, 4, 20, 23, 59, 59)
PRE_EVENT = datetime(2025, 4, 11, 23, 59, 59)

brands, _, _ = load("sponsor__brands", "brand_id")
contacts, _, _ = load("sponsor__sponsor_contacts", "contact_id")
camps, _, _ = load("sponsor__sponsor_campaigns")
targets, _, _ = load("sponsor__targets")
inter, i_dup, i_cf = load("sponsor__sponsor_interactions", "interaction_id")
qual, q_dup, q_cf = load("sponsor__brand_qualification", "history_id")
opps, o_dup, _ = load("sponsor__partner_opportunities", "opportunity_id")
ohist, oh_dup, oh_cf = load("sponsor__opportunity_history", "history_id")
acts, _, _ = load("sponsor__sponsor_activations")
CN = {c["sponsor_campaign_id"]: c["campaign_name"] for c in camps}

print("=" * 72, "\nDATA QUALITY")
for n, d, cf in [("interactions", i_dup, i_cf), ("qualification", q_dup, q_cf),
                 ("opportunities", o_dup, 0), ("opportunity_history", oh_dup, oh_cf)]:
    print(f"  {n:20s} duplicate IDs dropped: {d:3d} (conflicting: {cf})")
bn = C.Counter(b["brand_name"] for b in brands)
print(f"  brand names shared by >1 brand_id: {[k for k, v in bn.items() if v > 1]}")
print(f"  brands {len(brands)}, contacts {len(contacts)}, opportunities {len(opps)}")

tgt = sorted(targets, key=lambda t: ts(t["effective_at"]))[-1]
lq = latest_by(qual, "brand_id", "effective_at", CUTOFF)
lo = latest_by(ohist, "opportunity_id", "effective_at", CUTOFF)
lo_pre = latest_by(ohist, "opportunity_id", "effective_at", PRE_EVENT)

ev = C.defaultdict(set)   # event_type -> brands
for i in inter:
    if ts(i["occurred_at"]) <= CUTOFF:
        ev[i["event_type"]].add(i["brand_id"])
pos = {i["brand_id"] for i in inter if i["event_type"] == "replied" and i["outcome"] == "positive"}
attempts = {i["attempt_id"] for i in inter if i["event_type"] in ("outreach_sent", "introduction_received", "web_inbound")}
touched = ev["outreach_sent"] | ev["introduction_received"] | ev["web_inbound"]

qstat = C.Counter(r["qualification_status"] for r in lq.values())
stage = C.Counter(r["stage"] for r in lo.values())
conf = [r for r in lo.values() if r["stage"] == "partner_confirmed"]
conf_pre = [r for r in lo_pre.values() if r["stage"] == "partner_confirmed"]
otype = {o["opportunity_id"]: o["support_type"] for o in opps}
ocamp = {o["opportunity_id"]: o["sponsor_campaign_id"] for o in opps}
conf_val = sum(num(r["confirmed_value_inr"]) for r in conf)
conf_cash = sum(num(r["confirmed_value_inr"]) for r in conf if otype[r["opportunity_id"]] == "cash")
open_pipe = [r for r in lo.values() if r["stage"] in ("prospecting", "contacted", "proposal_sent", "negotiating")]

print("=" * 72, "\nFUNNEL (brands unless stated)")
F = [("Brands in universe", len(brands)), ("Contacts", len(contacts)),
     ("Outreach/intro/inbound attempts", len(attempts)), ("Brands touched", len(touched)),
     ("Brands replied", len(ev["replied"])), ("Brands with positive reply", len(pos)),
     ("Brands with meeting held", len(ev["meeting_held"])),
     ("Brands qualified (latest)", qstat["qualified"]), ("Opportunities", len(opps)),
     ("Opportunities partner_confirmed", len(conf)),
     ("  confirmed before event (11 Apr EOD)", len(conf_pre)),
     ("Confirmed brands (distinct)", len({r['brand_id'] for r in conf}))]
for k, v in F:
    print(f"  {k:42s} {v:>6}")
print(f"  latest qualification: {dict(qstat)}")
print(f"  latest opp stage:     {dict(stage)}")
print(f"  confirmed value total {inr(conf_val)}  (cash-type {inr(conf_cash)}) - reported, not bank receipt")
vals = sorted(num(r["confirmed_value_inr"]) for r in conf)
if vals:
    print(f"  confirmed deal size min {inr(vals[0])} median {inr(vals[len(vals)//2])} max {inr(vals[-1])} avg {inr(sum(vals)/len(vals))}")
print(f"  open pipeline: {len(open_pipe)} opps, proposed {inr(sum(num(r['proposed_value_inr']) for r in open_pipe))}")
print(f"  vs targets: qualified {qstat['qualified']}/{tgt['qualified_brands_goal']}  confirmed {len(conf)}/{tgt['confirmed_partnerships_goal']}")
print(f"  touched->replied {pct(len(ev['replied']), len(touched))}, replied->meeting {pct(len(ev['meeting_held']), len(ev['replied']))}, "
      f"opps->confirmed {pct(len(conf), len(opps))}")

print("=" * 72, "\nPER-CAMPAIGN")
A = {c: C.Counter() for c in CN}
for i in inter:
    a = A[i["sponsor_campaign_id"]]
    if i["event_type"] in ("outreach_sent", "introduction_received", "web_inbound"): a["touches"] += 1
    if i["event_type"] == "replied": a["replies"] += 1
    if i["event_type"] == "replied" and i["outcome"] == "positive": a["positive"] += 1
    if i["event_type"] == "meeting_held": a["meetings"] += 1
for o in opps:
    A[o["sponsor_campaign_id"]]["opps"] += 1
for r in conf:
    A[ocamp[r["opportunity_id"]]]["won"] += 1
    A[ocamp[r["opportunity_id"]]]["won_val"] += num(r["confirmed_value_inr"])
camp_rows = []
print(f"  {'campaign':28s}{'touch':>6}{'reply':>6}{'pos':>5}{'meet':>5}{'opps':>5}{'won':>4}{'value':>11}{'win%':>7}")
for c, n in CN.items():
    a = A[c]
    camp_rows.append(dict(campaign_id=c, campaign=n, **a))
    print(f"  {n:28s}{a['touches']:>6}{a['replies']:>6}{a['positive']:>5}{a['meetings']:>5}{a['opps']:>5}{a['won']:>4}{inr(a['won_val']):>11}{pct(a['won'], a['opps']):>7}")
print(f"\n  activations linked to attendee campaigns: {len(acts)}")

json.dump(dict(funnel=dict(F), qualification=dict(qstat), stages=dict(stage), confirmed_value=conf_val,
               confirmed_cash=conf_cash, campaigns=camp_rows, targets=tgt),
          open(os.path.join(OUT, "sponsor_metrics.json"), "w"), indent=2, default=str)
print("wrote strategy/out/sponsor_metrics.json")
