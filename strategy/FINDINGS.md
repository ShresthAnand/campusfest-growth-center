# CampusFest 2025: data analysis and challenge choice

Source: the two provided workbooks (synthetic, 15 Jan – 20 Apr 2025, event 12–13 Apr).
Numbers below come from `analysis/attendee_funnel.py` and `analysis/sponsor_funnel.py`. Rerun them to reproduce.

## Recommendation: Challenge A (Attendee Growth)

| | A: Attendee | B: Sponsor |
|---|---|---|
| Size | 3,625 people, 2,800 registrations, 3,370 check-ins, 483 campaign-days | 180 brands, 58 opportunities, 24 wins |
| Cost data | Daily spend per campaign plus a budget (₹300k), so CAC and ROI can be computed | **None.** No outreach cost, so efficiency can't be measured |
| Outcome the brief asks for | Actual attendance is measured directly (verified check-ins) | "Cash collected" is **not in the data**. `confirmed_value_inr` is explicitly "not proof of bank receipt" |
| Statistical weight | Campaign-level rates on 200–680 registrations each | Win rates on 7–12 opps per campaign |
| Chatbot testability | Many joins, traps and recalculations to get right, which plays well against "tested on changed data" | Small tables, so fewer interesting questions |

Sponsor data does hold one striking insight: warm channels convert and cold ones don't (see the end of this file). But with no cost data, no cash field and n=58, a Slide-1 target model would rest mostly on assumptions. Attendee data supports the full reach → registration → attendance model with real CAC.

---

## Challenge A: what the data says

### Data cleaning rules applied (per the dataset's Read-me)
- Repeated stable IDs dropped: 2 daily-marketing rows, 4 status-history rows, 20 check-ins. All were exact copies.
- **Attendance = distinct external `person_id` with `result=admitted` AND `verification=verified`.** 3,370 check-in rows become 2,090 people, then **2,050 external** (20 internal, 10 staff and 10 test people are excluded).
- 725 visitors have more than one admission record (re-entry, or scanner plus manual). 165 were seen *only* by manual entry.
- 40 registrations belong to internal people and are excluded from the registration count.
- 4 negative spend rows (vendor credits, −₹6,500) are netted. Two of them are post-event ledger adjustments.
- Registration status is taken as the latest version before the event opens (12 Apr 00:00).

### Funnel vs revised target (15 Mar plan)

| Stage | Actual | Goal | % of goal |
|---|---:|---:|---:|
| Identified external people | 3,625 | 3,600 | **100.7%** |
| Registered (distinct external people) | 2,800 | 3,200 | **87.5%** |
| Verified external visitors | 2,050 | 2,200 | **93.2%** |
| Marketing spend | ₹274,000 | ₹300,000 | 91.3% (₹26k unspent) |

Conversion: identified → registered **77.2%** · registration start → registered 91.1% · registered → attended **68.8%** · confirmed-at-event → attended **77.0%**.
Blended cost: **₹98 per registration, ₹134 per verified visitor.**

Status on the eve of the event: 2,500 confirmed, 183 cancelled, 88 waitlisted, 29 still "interested".
**All 1,925 registered attendees were in confirmed status.** None of the interested, waitlisted or cancelled showed up. The other 125 visitors (6%) were walk-ins with no registration.

**Diagnosis:** awareness was never the constraint, since the identified target was met. The losses came at two steps:
1. 825 identified people never registered.
2. **575 confirmed registrants did not show up.** This is the single largest recoverable pool.

### Campaign economics (attribution = `registrations.campaign_id`)

| Campaign | Spend | Ident. | Reg. | Visitors | Ident→Reg | Reg→Visit | ₹/reg | ₹/visitor | Opt-outs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Student Referrals | ₹19,000 | 410 | 350 | 275 | 85.4% | 78.6% | ₹54 | **₹69** | 14 |
| Organic Search | ₹14,000 | 290 | 250 | 195 | 86.2% | 78.0% | ₹56 | **₹72** | 11 |
| College Partnerships | ₹31,000 | 500 | 450 | 385 | 90.0% | **85.6%** | ₹69 | **₹81** | 16 |
| Community Groups | ₹16,000 | 250 | 200 | 165 | 80.0% | 82.5% | ₹80 | ₹97 | 10 |
| Campus Ambassadors | ₹42,000 | 600 | 520 | 390 | 86.7% | 75.0% | ₹81 | ₹108 | 18 |
| Paid Social | ₹93,000 | 960 | 680 | 340 | 70.8% | **50.0%** | ₹137 | **₹274** | **117** |
| Creator Partners | ₹59,000 | 490 | 350 | 175 | 71.4% | **50.0%** | ₹169 | **₹337** | 43 |

- **Paid Social and Creator Partners took 55% of spend (₹152k) but produced 25% of visitors (515).** Half their registrants didn't show, and Paid Social alone caused 51% of all opt-outs (117 of 229).
- **Peer and group channels win.** College Partnerships, Referrals, Organic and Community cost ₹69–97 per visitor and 78–86% of their registrants showed up. Group sign-ups through college clubs had the best show-up rate.
- Campus Ambassadors is the volume workhorse with the most visitors (390) at a mid cost of ₹108.

### Timeline signals
- The peak spend week (3 Mar, ₹37.4k) produced the **lowest** registrations of mid-season (174). Spend was not the driver.
- Registrations peaked in the last three weeks before the event (324, 354 and 346 a week) on lower spend. That is urgency, plus referral and group effects compounding.
- Targets were raised on 15 Mar (registrations 2,800 → 3,200, visitors 1,800 → 2,200) with ₹60k more budget. Registrations ended at 2,800, which hit the *original* goal but missed the revised one.

### What this means for the strategy (inputs to Slides 1–3)
- **Model inputs grounded in data:** 77% identified → registered, 77% confirmed → attended, ₹69–₹337 per visitor by channel, 6% walk-in uplift.
- **Biggest levers:** (1) cut confirmed no-shows, worth up to 575 people; (2) shift budget from Paid Social and Creators to referral and college-group channels; (3) convert the 825 identified people who never registered.
- **Naive reallocation check:** ₹152k at the efficient channels' blended ~₹80/visitor would be ~1,900 visitors instead of 515. That is an *upper bound*. Referral and college pools saturate, so the slide model needs diminishing returns and a capacity cap (venue size is not in the data and has to be an assumption).

---

## Challenge B: summary (for the record)
- 180 brands touched, 109 replied (60.6%), 74 replied positively, 60 had a meeting, 60 qualified (goal 55 ✔), 58 opportunities, **24 confirmed (goal 28 ✘)**, all before the event.
- Reported confirmed value ₹22.4L (cash-type ₹20.0L). Deals ranged ₹35k–₹2L, median ₹95k. Open pipeline at the cutoff: 26 opps, ₹14.4L proposed.
- **Channel split is stark:** Warm Intros (8/9), Creator Referrals (9/9) and Partner Interest Form (7/7) produced every win. Cold Email (224 touches), LinkedIn (54) and Revival (44) produced **0 wins from 33 opportunities**.
- Missing for a cash-collected model: payment terms, invoicing and receipts, and outreach cost.
