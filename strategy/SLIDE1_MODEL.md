# Slide 1: How high can we aim?

**Commit: 2,400 verified external visitors (base). Stretch: 2,750 on the same ₹3.0L budget, or 3,290 with ₹4.0L.**
That compares with 2,050 in 2025 and the revised 2025 goal of 2,200.

Reproduce everything with `python3 strategy/attendee_funnel.py && python3 strategy/target_model.py`.
Labels: **[S]** = sourced from the 2025 dataset · **[E]** = external public source · **[A]** = my assumption.

---

## 1. City: Mumbai

- **The largest student base in one metro.** The University of Mumbai alone has an estimated 5.5–7 lakh students across ~700–800 affiliated colleges [E]. IIT Bombay, ICT and the deemed universities come on top of that, and I don't count them here.
- **Low travel friction.** Colleges cluster along the suburban rail lines, so a student can reach one venue from most of the city on a single train line [A].
- **Proven fest demand.** Mumbai already runs large inter-college fests (for example Mood Indigo, Malhar and Umang), so students know the format and clubs know how to send groups [E].
- **Market size isn't the constraint.** Assume half of MU students can realistically reach the venue: ~2.75L [A]. The stretch plan identifies ~3,600 of them, about 1.3%. The real limits are channel saturation, conversion and venue capacity, so that's what the model is built on.

## 2. Target audiences, ranked by cost per verified visitor in 2025 [S]

| # | Audience → channel | 2025 ₹/visitor | Reg→visit | Why prioritise |
|---|---|---:|---:|---|
| 1 | Friends of registrants → **Student Referrals** | ₹69 | 78.6% | Cheapest. The pool grows with every registrant |
| 2 | Students actively searching → **Organic Search** | ₹72 | 78.0% | High intent, but a small pool (capped) |
| 3 | Clubs and groups at partner colleges → **College Partnerships** | ₹81 | **85.6%** | Best show-up rate, because groups travel together |
| 4 | Interest communities → **Community Groups** | ₹97 | 82.5% | Loyal, but a small pool |
| 5 | Peers at ambassador campuses → **Campus Ambassadors** | ₹108 | 75.0% | Brings the most volume |
| 6 | Cold discovery → **Paid Social** / **Creators** | ₹274 / ₹337 | 50% / 50% | Huge reach, but half don't show. Kept small, for testing and reach only |

## 3. Funnel: reach → registration → attendance

| Stage | 2025 actual [S] | **Base** | **Stretch** | Conversion basis |
|---|---:|---:|---:|---|
| Budget | ₹2.74L | ₹3.00L | ₹3.00L (₹28k on levers) | ₹3.0L = 2025 approved budget [S] |
| Reach (clicks) | 32,070 | 34,500 | 34,400 | 2025 clicks per identified person, by channel [S] |
| Identified people | 3,500* | 3,658 | 3,613 | Saturation curve per channel (§4) |
| Registered | 2,800 | 3,056 | 3,144 | Channel rate 71–90% [S]. Stretch closes half the gap to the best channel |
| Confirmed | 2,500 | 2,780 | 2,864 | Channel rate 83–93% [S] |
| Registered visitors | 1,925 | 2,289 | 2,499 | Confirmed→attended 59–92% [S]. Stretch closes half the gap to College's 91.7% |
| Walk-ins | 125 | 149 | 250 | 6.5% of registered visitors [S]. Stretch assumes 10% [A] |
| **Verified visitors** | **2,050** | **2,438** | **2,749** | Capacity cap of 4,000 unique over 2 days [A] doesn't bind |
| ₹ per visitor | ₹134 | ₹123 | ₹109 | |

\*Campaign-attributed. 3,625 including walk-ins.

**Model check:** feeding the actual 2025 spend mix through the model reproduces 2025 exactly: 3,500 identified, 2,800 registered, 2,050 visitors. Every channel curve is calibrated to pass through its own 2025 point.

## 4. How the model works

- **Saturating acquisition per channel:** `identified(spend) = Pool × (1 − e^(−spend / (Pool × c₀)))`.
  - Pool = headroom × 2025 identified [A]: 2.0× for Ambassadors, College, Referrals and Creators; 1.3× for Organic (it follows demand); 1.5× for Community; 3.0× for Paid Social.
  - c₀ is solved from the 2025 data point, so the cost of each *next* person rises as a channel fills up. That captures diminishing returns.
- **Allocation:** spend goes out in ₹1,000 steps, each to the channel with the most extra visitors per rupee. Every channel has a floor (keep testing, keep reach) and a cap. Result for the base case:
  - Raise Ambassadors (₹42k → ₹78k), College (₹31k → ₹70k) and Referrals (₹19k → ₹47k).
  - Cut Paid Social (₹93k → ₹51k) and Creators (₹59k → ₹12k).
  - Every channel ends at about 3.5 visitors per extra ₹1k, which shows the budget is balanced at the margin.
- **Capacity:** 4,000 unique visitors over 2 days [A]. Venue size isn't in the data, so this needs confirming once a venue is chosen.

## 5. Bridge: where the extra visitors come from

| Step | Visitors | Δ |
|---|---:|---:|
| 2025 actual mix | 2,050 | |
| Move the same budget to efficient channels → **base** | 2,438 | +388 |
| Take ₹28k from media for the levers (₹20k conversion messaging, ₹8k walk-in desk) | 2,328 | −110 |
| Cut no-shows (reminders, QR tickets, group check-in) | 2,456 | +128 |
| Raise registration completion (shorter form, nudges) | 2,548 | +92 |
| Widen the referral, college, community and ambassador pools by 25% (incentives, more colleges and campuses signed) | 2,661 | +113 |
| On-ground walk-in activations (day passes) | **2,749** | +88 |
| *Same stretch plan with ₹4.0L* | *3,290* | |

## 6. Why the number is believable

- **Sensitivity (base, one input at a time):**
  - Acquisition cost ±20%: 2,237–2,701 (the biggest swing).
  - Pool headroom ±25%: 2,260–2,615.
  - Confirmed→attended ±5pp: 2,290–2,586.
  - Identified→registered ±5pp: 2,294–2,582.
  - Walk-ins ±50%: 2,364–2,512.
- **Monte Carlo** (3,000 runs, all inputs varied at once, ranges skewed pessimistic): P10 **2,079** · P50 **2,304** · P90 **2,576**.
  - 93% chance of beating 2025's 2,050.
  - 71% chance of beating the 2,200 goal.
- **Why commit to 2,400:** it is above the median. It depends on a reallocation the 2025 data supports, not on any new channel. The early signal is identified→registered and confirmed→attended by channel, which Slide 3 watches weekly.

## Open assumptions to confirm
1. Venue capacity: 4,000 unique over 2 days.
2. Pool headroom per channel. This is the least evidenced input, so test it early (Slide 3).
3. Whether the 2025 conversion rates carry over to a Mumbai audience. The dataset is synthetic and not city-specific.
4. Whether the ₹3.0L budget is still approved.

Sources [E]: [University of Mumbai (Wikipedia)](https://en.wikipedia.com/wiki/Bombay_University) · [Times Higher Education profile](https://resouces-cms.prd.timeshighereducation.com/world-university-rankings/university-mumbai) · [MU affiliated college list](https://mu.ac.in/old/wp-content/uploads/2022/05/all-affidated-college-list-25-05-2022-pdf.pdf) · [CollegeDekho](https://www.collegedekho.com:443/university/mu-mumbai-university)
