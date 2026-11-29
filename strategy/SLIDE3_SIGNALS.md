# Slide 3: How will we know what's working?

**Principle:** attendance can only be seen on festival day. So every bet is steered by a **leading indicator that the 2025 data shows predicts attendance**, against a **break-even line computed by the model**.

Reproduce: `python3 strategy/slide3_signals.py`.

## What the 2025 data says about early signals [S]

| Signal (before the event) | Attendance of registrants with the signal | Without it | Use it as |
|---|---:|---:|---|
| Downloaded the brochure | 74.7% | 61.9% | **+12.8pp**: intent signal |
| Submitted an event question | 79.4% | 68.0% | **+11.4pp**: intent signal |
| Confirmed before the event | 77.0% | **0%** (117 never confirmed) | Hard gate. Confirmation is the KPI that matters, not how fast it happens (24–72h: 71.1%, >72h: 72.4%) |
| Received / opened / clicked nurture email | 69.0 / 68.9 / 69.1% | 68.7% | **No lift (+0.2 to +0.4pp)**. 2025 email nurture did not move attendance |
| Registered 4+ weeks early | 65–66% | 72–74% (last 4 weeks) | Early sign-ups decay, so they need the most reminders |

**Pacing curve.** The share of final registrations reached by each point in 2025:

| T-8 | T-6 | T-4 | T-2 | T-1 |
|---:|---:|---:|---:|---:|
| 19% | 40% | 54% | 78% | 90% |

Pre-event cancellations ran at 6.5%.

**Fallback line.** The marginal return of putting money back into Paid Social is **₹184 per visitor**. Any bet costing more than that per extra visitor gets stopped.

---

## Per-bet control table

| Bet | Critical variable and biggest risk | Early signal (by when) | **Scale** | **Change** | **Stop** | Action when it moves |
|---|---|---|---|---|---|---|
| **1. Lifecycle engine** | Confirmed→attended (77% now; 84% in plan). **Risk: 2025 email showed zero lift.** Messaging alone may not move people | Holdout vs treated: confirmation rate and intent actions (brochure, questions), 10 days after go-live | Treated − holdout ≥ **+5pp** | +2.6 to +5pp | < **+2.6pp**. Below that, ₹20k doesn't beat ₹184 per visitor (model break-even = 79.6% show-up) | Scale: extend the deposit test to all paid registrants. Change: swap copy, move to WhatsApp-only, put the reminders on the T-1 week. Stop: keep only the QR ticket and the D-1 reminder, and move ₹15k to Squads |
| **2. Referral Flywheel** | Referred people per registrant (2025: 0.146; plan **0.236**). Risk: fake sign-ups (controlled by rewarding check-ins only) | Link-share rate and referred sign-ups in the first 14 days after launch | k ≥ **0.20** and referred registrants confirming ≥ 85% | k between 0.12 and 0.20 | k < **0.12** after the change: no better than 2025 without incentives | Scale: add a "squad of 3" tier and raise the reward cap. Change: move the reward earlier (fast lane at 1 friend) and push the link inside the confirmation message. Stop: return to organic referrals and move the money to Squads |
| **3. College Squad Passes** | Colleges signed and average squad size. Plan: 1,126 people ≈ 28 per college across 40 colleges. Risk: slow committee approvals | 5-college pilot, 2 weeks: squads formed, squad size, confirmation | Average squad ≥ **10** and ≥ **80%** confirmed, with ≥ 4 colleges signing a week | Squad size 6–10 or 65–80% confirmed | Squad size < 6 or < 2 colleges a week after the perk change | Scale: add a second partnerships owner and widen to Community groups. Change: better perks (competition slots, transport meet-up). Stop expanding: serve signed colleges only and move money to Referral |
| **4. Day-of walk-in capture** | Day-1 occupancy. Risk: queues and security | Day-1 head-count by 6 pm, walk-ins per hour | Occupancy < **70%**: push day passes to 5 nearby colleges and stations | 70–80%: run the gate desk only | ≥ **80%**, or gate queue > 15 min: switch it off | Decided live on day 1 evening |
| **5. Ambassador League** | Cost per verified registrant per ambassador. **Risk: already at break-even at the margin** (₹186 vs ₹184 marginal) | Registrations per ambassador per week, by week 2 | Top-quartile ambassadors: add campuses | Middle ambassadors: coach them, switch to per-attendee pay | Bottom quartile after 2 weeks, or anyone above **₹184 per verified registrant** | First budget to cut if pacing is ahead or funds shrink |

## Plan-level guardrail: weekly pacing gate
- **Pacing targets.** The stretch plan aims for 3,144 registrations. Applying the 2025 pacing curve, it must reach:
  - **1,250** by T-6
  - **1,690** by T-4
  - **2,460** by T-2
- **Ahead of pace (≥ 100%):** keep the mix, and bring the Ambassador cut forward to bank savings.
- **90–100% of pace:** reallocate ₹10–20k towards the channel with the highest marginal visitors per ₹1k (from the model).
- **Below 90% at T-4:** drop back to the base target (2,438), switch on the walk-in plan early, and cut every bet sitting below its stop line.

## How the dashboard and AI copilot drive these decisions

**Dashboard (the Growth Center)**
- **Pacing view:** registrations, confirmations and identified people, drawn against the pacing curve and the target.
- **Funnel by channel:** each channel's funnel, with ₹ per visitor and the *marginal* visitors per ₹1k from the model.
- **Bet scorecard:**
  - One traffic light per bet: scale, change or stop, set against the thresholds above.
  - The treated-vs-holdout panel for the Lifecycle engine.
- **Attendance-risk list:** registrants who are unconfirmed, signed up early, or showed no intent action. They are the cohort the next reminder targets.
- **Live updates:** editing a campaign's spend, a task, or a registrant's status recalculates every view.

**AI copilot**
- **Answers from live data:**
  - Example: "Is Referral above its stop line?" It computes k, compares it with 0.12 and 0.20, and cites the rows it used.
  - When the data can't answer, it says so. Example: "No holdout readout yet, only 4 days live."
- **Diagnoses changes:** for example, "registrations are 8% behind pace at T-4, and 70% of the gap is Squad Passes, where college sign-ups slowed."
- **Recommends a move against a threshold**, e.g. "move ₹15k from Ambassadors (₹191 per verified registrant) to Referral (₹91)".
- **Drafts the task:** owner, deadline and KPI. The task is created only after the user confirms.
- **Weekly brief:** every week it produces a scale / change / stop list per bet, and separates measured evidence from model assumptions.
