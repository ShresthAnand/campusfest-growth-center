# Slide 2: Where will we place our bets?

**The bet:** move ₹1L out of cold paid reach and into five ideas that work on peers, groups and follow-through.
Same ₹3.0L budget: **2,050 → 2,749 verified visitors** (the Slide 1 stretch case).

Reproduce: `python3 strategy/slide2_bets.py`. Contributions come from the calibrated model in `target_model.py`, so each one is a model output, not a guess.

## Prioritisation framework: cost-adjusted ICE

**Score = Impact × Confidence ÷ Cost**
- **Impact** = extra verified visitors when the idea runs *alone* on top of the 2025 mix (model output).
- **Confidence** (0–1) = how directly the 2025 data supports the mechanism.
- **Cost** = extra ₹ in thousands.

Ease (1–5) and launch time break ties. Dependencies decide the *order of launch*, not the rank.

| Rank | Idea | Extra visitors (alone) | Extra visitors (in plan)¹ | Extra ₹ | ₹ per extra visitor | Conf. | Ease | Launch | **Score** |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|
| 1 | **Lifecycle conversion engine** | +321 | +175 | ₹20k | **₹62** | 0.7 | 5 | 2 wks | **11.2** |
| 2 | **Referral Flywheel** | +238 | +252 | ₹29k | ₹122 | 0.8 | 4 | 2 wks | **6.6** |
| 3 | **College Squad Passes** | +302 | +305 | ₹40k | ₹132 | 0.8 | 3 | 4 wks | **6.0** |
| 4 | Day-of walk-in capture | +68 | +81 | ₹8k | ₹119 | 0.5 | 4 | 1 wk | 4.2 |
| 5 | Ambassador League | +185 | +207 | ₹29k | ₹157 | 0.6 | 3 | 3 wks | 3.8 |
| | **Funding move:** Paid Social ₹93k→₹40k, Creators ₹59k→₹10k (Organic ₹14k→₹16k) | | −322 | **−₹100k** | ₹311 given up per visitor lost | | | | |

¹ Added in rank order after the funding move. The steps sum exactly to the stretch plan:
- 2,050 → 1,728 after the funding move.
- +175 → 1,903 (Lifecycle) → +252 → 2,156 (Referral) → +305 → 2,461 (Squad) → +81 → 2,542 (Walk-in) → +207 → **2,749** (Ambassador).

The ideas overlap. Adding up each idea's stand-alone uplift plus the funding move gives +792. Running everything together gives +699. The −93 gap is shared down-funnel effects, so the plan counts the combined figure.

**Why the trade works:** each visitor given up in paid reach cost ₹311. Each visitor the five ideas add costs ₹62–₹157.

---

## The five bets

### 1. Lifecycle conversion engine ★ double down
- **Concept:**
  - **Registration rescue:** identified people who haven't registered get a WhatsApp message with a pre-filled, one-tap form, and up to two nudges.
  - **Show-up sequence:** a "confirm your spot" message right after sign-up, then a QR ticket in the phone wallet, then reminders at D-7, D-1 and the morning of, with the lineup and train route.
  - **Deposit test:** a ₹49 deposit, refunded at the gate, tested only on Paid Social and Creator registrants.
- **Why it works [S]:**
  - 575 people confirmed but didn't come.
  - 0% of unconfirmed registrants attended.
  - Confirmed→attended is 59–60% on Paid Social and Creators, against 92% on College Partnerships.
  - In 2025, 825 identified people never registered.
- **Contribution:** +321 visitors alone, +175 in the plan. That is the cheapest extra visitor of all five, at ₹62.
- **Budget and team:** ₹20k (WhatsApp Business API messages, QR ticketing, deposit admin). 1 growth-ops owner plus 1 developer. Build in 2 weeks, live from T-8 weeks.
- **Test:** keep 10% of registrants as a no-message holdout and compare their confirmation and attendance with everyone else.
- **KPIs:**
  - Identified→registered: target 77% → 83%.
  - Confirmation within 48h of sign-up.
  - Rate of "I'm coming" replies to reminders.
  - Confirmed→attended: target 77% → 85%.

### 2. Referral Flywheel ★ double down
- **Concept:** every confirmed registrant gets a personal invite link. Rewards unlock only when an invited friend **checks in at the gate**, not when they sign up:
  - 1 friend: fast-lane entry.
  - 3 friends: merch.
  - 5 friends: entry into a front-zone draw.
- **Why it works [S]:**
  - Cheapest channel in 2025: ₹69 per visitor, 78.6% show-up.
  - Its pool grows with every registrant that Squads and Ambassadors bring in.
- **Contribution:** +238 alone, +252 in the plan. It gains in the plan because the other ideas grow the registrant base it draws from.
- **Budget and team:** channel spend ₹19k → ₹48k (rewards and link tooling). 1 owner. Launch in 2 weeks.
- **Test:** turn it on for the first 500 registrants and compare with registrants who don't have links yet.
- **KPIs:**
  - Share of registrants who use their link.
  - Referred friends per registrant (k-factor).
  - Referred-friend confirmed→attended.
  - Cost per verified referred visitor.

### 3. College Squad Passes ★ double down
- **Concept:** cultural committees and clubs register groups of 10 or more under one squad lead. Squad perks:
  - A reserved squad zone at the venue.
  - Slots in the inter-college competitions.
  - A meet-up point at the station.
  - A college leaderboard.
- **Why it works [S]:** College Partnerships had the best show-up rate (85.6% registered→attended) and 90% identified→registered, because groups travel together.
- **Contribution:** +302 alone, +305 in the plan.
- **Budget and team:** College Partnerships ₹31k → ₹65k and Community ₹16k → ₹22k. 2 owners do partnership outreach. Signing colleges takes 4 weeks, which is why this starts first.
- **Test:** pilot with 5 colleges for 2 weeks, then scale if squads hold at 10+ people and at least 80% confirm.
- **KPIs:**
  - Colleges signed per week.
  - Squads formed and average squad size.
  - Squad confirmation rate.
  - Squad show-up rate.

### 4. Day-of walk-in capture: cheap option, run only if there's room
- **Concept:**
  - An instant-registration QR desk at the gate.
  - Day passes pushed at the 5 nearest colleges and stations on the evening of day 1.
  - Day-1 attendees invite friends for day 2.
- **Why it works [S]:** 125 walk-ins (6% of visitors) turned up in 2025 with no effort at all.
- **Contribution:** +68 alone, +81 in the plan.
- **Budget and team:** ₹8k for the desk, standees and volunteers. Set up in 1 week.
- **Trigger:** run only if day-1 occupancy is below 80% of capacity. It also carries a security and queueing risk.
- **KPIs:** walk-ins per hour, gate queue time, and day-2 visitors invited by day-1 attendees.

### 5. Ambassador League: fund it, but it's the first to cut
- **Concept:**
  - Extend ambassadors to more campuses.
  - Pay **per verified attendee** instead of a flat stipend.
  - Run a weekly leaderboard.
- **Why it works [S]:** Campus Ambassadors brought the most visitors in 2025 (390) at a mid cost of ₹108. But extra visitors here are the most expensive of the five (₹157), and ambassador quality varies.
- **Contribution:** +185 alone, +207 in the plan.
- **Budget and team:** ₹42k → ₹71k. 1 ambassador manager. 3 weeks to recruit.
- **Test:** try two payout structures (flat vs per-attendee) on two groups of ambassadors.
- **KPIs:**
  - Registrations per ambassador per week.
  - Show-up rate of ambassador-sourced registrants.
  - Share of ambassadors still active.

---

## Dependencies, overlap and risks

- **Lifecycle engine first.** It is the plumbing for the others: referral links and squad confirmations are both sent through it.
- **Referral needs a registrant base.** It compounds on what Squads and Ambassadors bring in, so it starts a week later than they do.
- **Squad and Ambassador can collide on the same campus.**
  - Rule: **one owner per college**.
  - Each registration is credited to the link it came through, so nobody is counted twice.
- **Walk-ins depend on capacity headroom.** If the venue is closer to full, this idea is dropped.
- **If the budget is cut to ₹2.5L:** remove ideas from the bottom of the ranking (Ambassador League first) and keep the top three intact.

## Timeline (T = festival day)

| Weeks | Activity |
|---|---|
| T-10 to T-8 | Build the Lifecycle engine. Pilot Squad Passes with 5 colleges. Recruit ambassadors. |
| T-8 | Lifecycle engine live. Referral links switched on for all confirmed registrants. |
| T-8 to T-4 | Scale Squad Passes to all signed colleges. Weekly scale / change / stop reviews (Slide 3). |
| T-4 to T-0 | Lifecycle reminder sequence at full volume. Shift budget to whatever is winning at the margin. |
| Day 1 evening | Walk-in trigger decision. |

## What we deprioritise or reject, and why

| Idea | Decision | Reason [S] = from 2025 data |
|---|---|---|
| Scaling Paid Social | **Cut to ₹40k** (retargeting and lookalike tests only) | ₹274 per visitor, 50% registered→attended, and 117 of 229 opt-outs [S]. Lowest marginal return in the model |
| Macro creators / influencer blitz | **Cut to ₹10k**, testing micro-creators paid per verified attendee | ₹337 per visitor, the worst channel, with 50% no-shows [S] |
| Freebies or discounts for signing up | **Reject** | Inflates registrations, not attendance. Paid Social already shows the pattern: 71% register but only 50% attend [S] |
| Celebrity headliner as a growth lever | **Reject for the marketing budget** | Can't fit in ₹3L. It's a programming and sponsorship decision, and it adds capacity risk |
| Mass outdoor / radio | **Reject** | No attribution, and it can't be tested and adjusted inside a 10-week window |
