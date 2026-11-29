"""CampusFest 2025 attendee funnel (Challenge A). Run: python3 strategy/attendee_funnel.py
Prints data-quality checks, the end-to-end funnel, per-campaign economics and a
weekly timeline, and writes strategy/out/attendee_metrics.json."""
import json, os, collections as C
from datetime import datetime, timedelta
from common import load, ts, num, latest_by, pct, inr

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
CUTOFF = datetime(2025, 4, 20, 23, 59, 59)          # history_end, end of day IST
EVENT_START, EVENT_END = datetime(2025, 4, 12, 0, 0), datetime(2025, 4, 13, 23, 59, 59)

camps, _, _ = load("attendee__campaigns")
targets, _, _ = load("attendee__targets")
daily, d_dup, d_cf = load("attendee__daily_marketing", "activity_id")
people, p_dup, p_cf = load("attendee__people", "person_id")
inter, i_dup, i_cf = load("attendee__interest_and_engagement", "interaction_id")
regs, r_dup, r_cf = load("attendee__registrations", "registration_id")
hist, h_dup, h_cf = load("attendee__registration_history", "history_id")
chk, c_dup, c_cf = load("attendee__check_ins", "event_id")

CNAME = {c["campaign_id"]: c["campaign_name"] for c in camps}
CIDS = [c["campaign_id"] for c in camps]
ptype = {p["person_id"]: p["person_type"] for p in people}
ext = {pid for pid, t in ptype.items() if t == "external"}

print("=" * 72, "\nDATA QUALITY")
for n, d, cf in [("daily_marketing", d_dup, d_cf), ("people", p_dup, p_cf),
                 ("interactions", i_dup, i_cf), ("registrations", r_dup, r_cf),
                 ("registration_history", h_dup, h_cf), ("check_ins", c_dup, c_cf)]:
    print(f"  {n:22s} duplicate IDs dropped: {d:4d}  (conflicting payloads: {cf})")
names = C.Counter(p["person_name"] for p in people)
print(f"  person names shared by >1 person_id: {sum(1 for v in names.values() if v > 1)} names")
print(f"  person types: {dict(C.Counter(ptype.values()))}")
neg = [r for r in daily if num(r["marketing_spend_inr"]) < 0]
print(f"  negative spend rows (vendor credits): {len(neg)} totalling {inr(sum(num(r['marketing_spend_inr']) for r in neg))}")
adj = [r for r in daily if r["platform"] == "marketing ledger adjustment"]
for r in adj:
    print(f"    ledger adj: {r['campaign_name']} {r['activity_date'][:10]} spend {r['marketing_spend_inr']}")
orphan_hist = {h["registration_id"] for h in hist} - {r["registration_id"] for r in regs}
print(f"  history rows whose registration_id is missing from registrations: {len(orphan_hist)}")
regs_per_person = C.Counter(r["person_id"] for r in regs)
print(f"  people with >1 registration: {sum(1 for v in regs_per_person.values() if v > 1)}")
nonext_regs = [r for r in regs if ptype.get(r["person_id"]) != "external"]
print(f"  registrations by non-external people: {len(nonext_regs)} {dict(C.Counter(ptype.get(r['person_id'],'?') for r in nonext_regs))}")
regs_no_camp = [r for r in regs if not r["campaign_id"]]
print(f"  registrations with no campaign: {len(regs_no_camp)}")
out_window = [c for c in chk if not (EVENT_START <= ts(c["occurred_at"]) <= EVENT_END)]
print(f"  check-ins outside 12-13 Apr: {len(out_window)}")
late_regs = [r for r in regs if ts(r["registered_at"]) > EVENT_END]
print(f"  registrations after event end: {len(late_regs)}")

# ---------------------------------------------------------------- funnel
print("=" * 72, "\nTARGETS (latest version)")
tgt = sorted(targets, key=lambda t: ts(t["effective_at"]))[-1]
for t in targets:
    print(f"  {t['target_version']:24s} from {t['effective_at'][:10]}: identified {t['identified_external_people_goal']}, "
          f"registered {t['registration_goal']}, visitors {t['unique_external_visitors_goal']}, budget {inr(num(t['marketing_budget_inr']))}")

cut = lambda rows, col, c=EVENT_END: [r for r in rows if ts(r[col]) <= c]
ext_people = [p for p in people if p["person_type"] == "external" and ts(p["first_seen_at"]) <= CUTOFF]
ext_people_pre = [p for p in ext_people if ts(p["first_seen_at"]) < EVENT_START]
reg_ext = [r for r in regs if r["person_id"] in ext]
reg_people = {r["person_id"] for r in reg_ext}

latest = latest_by(hist, "registration_id", "effective_at", EVENT_START - timedelta(seconds=1))
status_at_event = C.Counter(latest[r["registration_id"]]["status"] if r["registration_id"] in latest else "no_history"
                            for r in reg_ext)
latest_final = latest_by(hist, "registration_id", "effective_at", CUTOFF)

# verified attendance: admitted + verified, external, distinct person
adm = [c for c in chk if c["result"] == "admitted" and c["verification"] == "verified"]
visitors = {c["person_id"] for c in adm if c["person_id"] in ext}
visitors_all = {c["person_id"] for c in adm}
print(f"\n  check-in records {len(chk)} -> admitted+verified {len(adm)} -> distinct people {len(visitors_all)} "
      f"-> distinct EXTERNAL {len(visitors)}")
print(f"  admitted+verified non-external people excluded: {dict(C.Counter(ptype.get(p,'?') for p in visitors_all - visitors))}")
multi = C.Counter(c["person_id"] for c in adm)
print(f"  visitors with >1 admission record (re-entry / scanner+manual): {sum(1 for v in multi.values() if v > 1)}")
src = C.Counter()
for p in visitors:
    s = {c['source'] for c in adm if c['person_id'] == p}
    src["scanner only" if s == {"scanner"} else "manual only" if s == {"manual"} else "both"] += 1
print(f"  visitor evidence source: {dict(src)}")

visitor_reg = {}
for c in adm:
    if c["person_id"] in visitors and c["registration_id"]:
        visitor_reg[c["person_id"]] = c["registration_id"]
walkins = visitors - reg_people
print(f"  visitors with a registration: {len(visitors & reg_people)} | without (walk-ins / event access): {len(walkins)}")

print("=" * 72, "\nFUNNEL (external people only)")
starters = {i["person_id"] for i in inter if i["event_type"] == "registration_start" and i["person_id"] in ext}
engaged = {i["person_id"] for i in inter if i["event_type"] in ("brochure_download", "event_question_submitted", "nurture_email_clicked") and i["person_id"] in ext}
confirmed_at_event = {r["person_id"] for r in reg_ext if latest.get(r["registration_id"], {}).get("status") == "confirmed"}
reg_visitors = visitors & reg_people
conf_visitors = visitors & confirmed_at_event
spend_total = sum(num(r["marketing_spend_inr"]) for r in daily)
F = [
    ("Daily impressions (events, not people)", sum(num(r["impressions"]) for r in daily)),
    ("Daily clicks (events)", sum(num(r["clicks"]) for r in daily)),
    ("Landing-page sessions (anon)", sum(num(r["landing_page_sessions"]) for r in daily)),
    ("Anonymous registration starts", sum(num(r["registration_starts"]) for r in daily)),
    ("Identified external people", len(ext_people)),
    ("  of which identified before event", len(ext_people_pre)),
    ("Identified people who started a registration", len(starters)),
    ("External people with a registration", len(reg_people)),
    ("Registrations confirmed on eve of event", len(confirmed_at_event)),
    ("Verified external visitors (distinct)", len(visitors)),
    ("  registered visitors", len(reg_visitors)),
    ("  of which confirmed at event", len(conf_visitors)),
    ("  walk-ins / no registration", len(walkins)),
]
for k, v in F:
    print(f"  {k:46s} {v:>12,.0f}")
print(f"\n  identified -> registered      {pct(len(reg_people), len(ext_people))}")
print(f"  started -> registered         {pct(len(reg_people & starters), len(starters))}  (registered w/o identified start: {len(reg_people - starters)})")
print(f"  registered -> attended        {pct(len(reg_visitors), len(reg_people))}")
print(f"  confirmed -> attended         {pct(len(conf_visitors), len(confirmed_at_event))}")
print(f"  status at event start: {dict(status_at_event)}")
att_by_status = C.Counter()
for r in reg_ext:
    s = latest.get(r["registration_id"], {}).get("status", "no_history")
    att_by_status[(s, r["person_id"] in visitors)] += 1
for s in ["confirmed", "interested", "waitlisted", "cancelled"]:
    a, n = att_by_status[(s, True)], att_by_status[(s, True)] + att_by_status[(s, False)]
    print(f"    show-up | {s:10s}: {a}/{n} = {pct(a, n)}")

print("\n  vs latest targets:")
for lab, act, goal in [("identified", len(ext_people), num(tgt["identified_external_people_goal"])),
                       ("registered", len(reg_people), num(tgt["registration_goal"])),
                       ("visitors", len(visitors), num(tgt["unique_external_visitors_goal"])),
                       ("spend", spend_total, num(tgt["marketing_budget_inr"]))]:
    print(f"    {lab:11s} actual {act:>10,.0f}  goal {goal:>10,.0f}  -> {pct(act, goal)}")
print(f"  cost per verified visitor (all spend / visitors): {inr(spend_total/len(visitors))}")
print(f"  cost per registration: {inr(spend_total/len(reg_people))}")

# ---------------------------------------------------------------- per campaign
print("=" * 72, "\nPER-CAMPAIGN (registration attribution = registrations.campaign_id)")
agg = {c: C.Counter() for c in CIDS}
for r in daily:
    a = agg[r["campaign_id"]]
    for f in ("impressions", "clicks", "landing_page_sessions", "registration_starts", "marketing_spend_inr"):
        a[f] += num(r[f])
for p in ext_people:
    if p["first_campaign_id"]:
        agg[p["first_campaign_id"]]["identified"] += 1
reg_camp = {}
for r in reg_ext:
    reg_camp[r["person_id"]] = r["campaign_id"]
    agg[r["campaign_id"]]["registered"] += 1
    s = latest.get(r["registration_id"], {}).get("status")
    if s == "confirmed":
        agg[r["campaign_id"]]["confirmed"] += 1
    if s == "cancelled":
        agg[r["campaign_id"]]["cancelled"] += 1
for p in reg_visitors:
    agg[reg_camp[p]]["visitors"] += 1
for i in inter:
    if i["event_type"] == "opted_out" and i["campaign_id"]:
        agg[i["campaign_id"]]["opt_outs"] += 1
hdr = f"  {'campaign':22s}{'spend':>10s}{'clicks':>8s}{'ident':>7s}{'reg':>6s}{'conf':>6s}{'visit':>6s}{'id>reg':>8s}{'reg>vis':>8s}{'₹/reg':>8s}{'₹/visit':>9s}{'optout':>7s}"
print(hdr)
camp_rows = []
for c in CIDS:
    a = agg[c]
    sp = a["marketing_spend_inr"]
    row = dict(campaign_id=c, campaign=CNAME[c], spend=sp, impressions=a["impressions"], clicks=a["clicks"],
               sessions=a["landing_page_sessions"], anon_starts=a["registration_starts"],
               identified=a["identified"], registered=a["registered"], confirmed=a["confirmed"],
               cancelled=a["cancelled"], visitors=a["visitors"], opt_outs=a["opt_outs"])
    camp_rows.append(row)
    print(f"  {CNAME[c]:22s}{inr(sp):>10s}{a['clicks']:>8,.0f}{a['identified']:>7}{a['registered']:>6}{a['confirmed']:>6}{a['visitors']:>6}"
          f"{pct(a['registered'], a['identified']):>8s}{pct(a['visitors'], a['registered']):>8s}"
          f"{(inr(sp/a['registered']) if a['registered'] else '-'):>8s}{(inr(sp/a['visitors']) if a['visitors'] else '-'):>9s}{a['opt_outs']:>7}")
print(f"  {'TOTAL':22s}{inr(spend_total):>10s}")

# ---------------------------------------------------------------- timeline
print("=" * 72, "\nWEEKLY (week starting Monday)")
wk = lambda t: (t - timedelta(days=t.weekday())).date()
W = C.defaultdict(C.Counter)
for r in daily:
    W[wk(ts(r["activity_date"]))]["spend"] += num(r["marketing_spend_inr"])
for p in ext_people:
    W[wk(ts(p["first_seen_at"]))]["identified"] += 1
for r in reg_ext:
    W[wk(ts(r["registered_at"]))]["registered"] += 1
cum = C.Counter()
weekly = []
for w in sorted(W):
    for k in ("spend", "identified", "registered"):
        cum[k] += W[w][k]
    weekly.append(dict(week=str(w), **W[w], cum_registered=cum["registered"], cum_spend=cum["spend"]))
    print(f"  {w}  spend {inr(W[w]['spend']):>9s}  identified {W[w]['identified']:>5}  registered {W[w]['registered']:>5}  cum reg {cum['registered']:>5}")

json.dump(dict(targets=tgt, funnel=dict(F), campaigns=camp_rows, weekly=weekly,
               status_at_event=dict(status_at_event), spend_total=spend_total,
               visitors=len(visitors), registered=len(reg_people), walkins=len(walkins)),
          open(os.path.join(OUT, "attendee_metrics.json"), "w"), indent=2, default=str)
print("\nwrote strategy/out/attendee_metrics.json")
