# CampusFest Growth Center: RISA Growth APM assignment

**Challenge A: Attendee Growth** · **City: Mumbai** · Author: Shresth Anand

| Deliverable | Where |
|---|---|
| 3-slide strategy (PDF) | [`submission/Shresth_Anand_RISA_Growth_APM_Challenge_A.pdf`](submission/Shresth_Anand_RISA_Growth_APM_Challenge_A.pdf); workings in [`strategy/`](strategy/), slide source in `strategy/deck/` |
| Working product | **https://campusfest-growth-center-flax-ten.vercel.app** (dashboard, campaign and task management, AI analyst) |
| Code | this repository |

**Commitment: 2,400 verified visitors (base 2,438). Stretch: 2,750 on the same ₹3.0L budget (3,290 with ₹4.0L).** In 2025 the event had 2,050 visitors against a revised goal of 2,200.

Every number below can be reproduced. Run `python strategy/*.py` for the strategy and `python scripts/verify.py` for the product (20 checks, no AI key needed).

---

## 1. Research and data sources

| Source | Used for | Label |
|---|---|---|
| Provided *Attendee Dataset.xlsx* (CampusFest 2025, synthetic) | Funnel rates, costs, attendance, targets and budget. Also the app's live data | [S] |
| Provided *Sponsor Dataset.xlsx* | Profiled to choose the challenge ([FINDINGS.md](strategy/FINDINGS.md)) | [S] |
| University of Mumbai: [Wikipedia](https://en.wikipedia.org/wiki/University_of_Mumbai), [Times Higher Education](https://www.timeshighereducation.com/world-university-rankings/university-mumbai), [affiliated college list](https://mu.ac.in/old/wp-content/uploads/2022/05/all-affidated-college-list-25-05-2022-pdf.pdf) | ~5.5–7 lakh students, ~700–800 colleges: market sizing for Mumbai | [E] |
| [AISHE reporting](https://www.freepressjournal.in/amp/education/aishe-report-uttar-pradesh-leads-nation-in-college-density-maharashtra-and-karnataka-follow) | Maharashtra's college density (context) | [E] |
| My assumptions | Channel headroom, venue capacity (4,000), stretch lever strengths, reachable share of students | [A] |

**Why Challenge A.** The attendee data has spend, a budget and verified attendance, so the cost per visitor and the full funnel can be measured. The sponsor data has no outreach cost and no cash-collected field, and only 58 opportunities, so a target for "cash collected" would rest mostly on assumptions.

**Why Mumbai.**
- The largest student base in a single metro.
- One suburban rail network reaches a single venue.
- Proven inter-college fest culture (Mood Indigo, Malhar, Umang).
- Market size isn't the constraint: the stretch plan needs about 1.3% of the roughly 2.75 lakh reachable students [A].

## 2. Cleaning rules (from the dataset's Read-me)

- **Duplicates:** repeated stable IDs are import retries and count once (2 daily rows, 4 status versions, 20 check-ins).
- **Visitor:** a distinct **external** `person_id` with an **admitted and verified** check-in. This excludes 20 internal, 10 staff and 10 test people, and counts re-entries once.
- **Status:** the latest version on or before the cutoff. Registered and confirmed are counted as at the eve of the event.
- **Reach:** reach and impressions are events, not unique people. Attribution is the recorded source, not proof of cause.

## 3. Detailed calculations

### 3.1 The 2025 funnel [S] ([FINDINGS.md](strategy/FINDINGS.md))

| Stage | Actual | Goal (revised) | Rate |
|---|---:|---:|---|
| Identified external people | 3,625 | 3,600 | |
| Registered | 2,800 | 3,200 | 77.2% of identified |
| Confirmed on the eve of the event | 2,500 | | 89.3% of registered |
| Verified visitors | 2,050 (1,925 registered + 125 walk-ins) | 2,200 | 77.0% of confirmed attended |
| Spend | ₹2,74,000 | ₹3,00,000 | ₹134 per visitor, ₹98 per registration |

- **Biggest losses:** 825 identified people never registered, and 575 confirmed registrants didn't show up.
- **Paid Social + Creators:** 55% of spend but only 25% of visitors, at ₹274 and ₹337 per visitor.
- **Referrals, Organic, College and Community:** ₹69–₹97 per visitor.

### 3.2 Target model ([SLIDE1_MODEL.md](strategy/SLIDE1_MODEL.md), `target_model.py`)

- **Acquisition curve per channel:** `identified(s) = P · (1 − e^(−s / (P·c₀)))`.
  - The pool P = headroom × 2025 identified [A].
  - c₀ is solved so each curve passes through that channel's 2025 point: c₀ = s₂₀₂₅ / (P · −ln(1 − I₂₀₂₅/P)).
- **Down-funnel:** each channel's 2025 rates (identified→registered, registered→confirmed, confirmed→attended), plus walk-ins at 6.5% of registered visitors [S].
- **Allocation:** ₹1,000 steps, each going to the channel with the highest marginal visitors per rupee, within floors and caps. This greedy method is optimal for concave curves.
- **Validation:** the 2025 spend mix reproduces 2025 exactly: 3,500 identified, 2,800 registered, 2,050 visitors.

| Step | Visitors |
|---|---:|
| 2025 actual mix | 2,050 |
| Same ₹3.0L, reallocated → **base** | **2,438** |
| −₹28k from media for levers | 2,328 |
| + no-show reduction (close half the gap to the best channel's 91.7%) | 2,456 |
| + registration completion (half the gap to the best, 90%) | 2,548 |
| + 25% wider referral, college, community and ambassador pools [A] | 2,661 |
| + walk-ins at 10% [A] | **2,749 stretch** |

- **Sensitivity, one input at a time:**
  - acquisition cost ±20%: 2,237–2,701;
  - pool headroom ±25%: 2,260–2,615;
  - confirmed→attended ±5pp: 2,290–2,586.
- **Monte Carlo** (3,000 runs, ranges skewed pessimistic): P10 2,079 · P50 2,304 · P90 2,576. 93% of runs beat 2,050, and 71% beat 2,200.

### 3.3 Prioritisation framework ([SLIDE2_BETS.md](strategy/SLIDE2_BETS.md), `slide2_bets.py`)

**Cost-adjusted ICE:** score = extra visitors when the idea runs alone (model output) × confidence ÷ extra cost in ₹k. Ease and launch time break ties, and dependencies set the launch order.

| Rank | Bet | Alone / in plan | Extra ₹ | ₹ per extra visitor | Score |
|---|---|---:|---:|---:|---:|
| 1 | Lifecycle conversion engine (WhatsApp rescue, QR ticket, reminders) | +321 / +175 | 20k | 62 | 11.2 |
| 2 | Referral Flywheel (rewarded on the friend's check-in) | +238 / +252 | 29k | 122 | 6.6 |
| 3 | College Squad Passes | +302 / +305 | 40k | 132 | 6.0 |
| 4 | Day-of walk-in capture | +68 / +81 | 8k | 119 | 4.2 |
| 5 | Ambassador League | +185 / +207 | 29k | 157 | 3.8 |
| | Funding: Paid Social ₹93k→₹40k, Creators ₹59k→₹10k | −322 | −100k | 311 given up | |

- **The "in plan" column adds up:** in rank order, it sums exactly to 2,749.
- **The ideas overlap:** their stand-alone uplifts sum to +792, while running them together adds +699. The −93 difference is shared down-funnel effects.
- **Rejected:** scaling Paid Social, macro creators, sign-up freebies, a celebrity headliner, and outdoor or radio ads. Reasons are in the notes.

### 3.4 Experimentation thresholds ([SLIDE3_SIGNALS.md](strategy/SLIDE3_SIGNALS.md), `slide3_signals.py`)

- **Leading indicators in 2025 [S]:**
  - Downloading the brochure: +12.8pp attendance.
  - Asking an event question: +11.4pp.
  - Never confirming: 0% attendance.
  - Nurture email: +0.3pp, i.e. no lift. That's why the Lifecycle bet carries a holdout group.
- **Break-even:** the marginal return of putting money back into Paid Social, ₹184 per visitor. For example, the Lifecycle bet must lift confirmed→attended from 77.0% to 79.6% to pay back.
- **Pacing gate:** registrations of 1,250 by T-6, 1,690 by T-4 and 2,460 by T-2. Below 90% at T-4, fall back to the base case.

---

## 4. The product: Growth Center

| Brief requirement | How the app meets it |
|---|---|
| **Measure performance** | **Overview:** funnel vs targets, spend vs budget, cost per registration and per visitor, cumulative registrations vs goal, weekly trend, **projected** registrations, visitors and spend (method shown). An **as-of date slider** recomputes everything as at any day, and later records never leak into earlier days. |
| **Diagnose** | Automatic **bottleneck** (stage losing the most people, with the weakest and best campaign at that stage), **week-over-week drivers** by campaign, and rule-based **alerts** (pacing, budget, campaigns to stop or scale). |
| **Support decisions** | Per-campaign **scale / change / stop** with the reason. Before the event it uses cost per confirmed registration and quality guards; after the event, cost per verified visitor. Thresholds are editable. **Plan & bets** shows the five bets with live KPIs against their lines. The **budget planner** has sliders, an "Optimise mix" button and conversion levers, using the same model as Slide 1. |
| **Manage execution** | Campaigns: status, budget, owner, notes. **Tasks** board: owners, deadlines, priorities, overdue flags, links to campaigns and bets, drag and drop. A "Create task from next action" button on each bet. **Data** page: edit, add or delete source rows, export CSV and re-upload to replace a table, reset. Every change is saved (Supabase) and **recomputes all analytics**. The **Activity** log records every change. |
| **AI analyst** | A panel on every page. Details below. |

### 4.1 AI growth analyst

- **Grounded in live data.** It works through 13 tools over the same engine as the dashboard: overview, campaign performance, diagnosis, time series, a safe generic `query_data` aggregation over any table, the data dictionary, the plan, budget scenarios, tasks and a calculator. It also gets a compact live snapshot for the selected date.
- **Reliable calculations.** Every derived number goes through `calculate`, an exact arithmetic evaluator, and the formula is shown. Answers say which date they are "as of".
- **Honest about uncertainty.** A data dictionary lists what the data does *not* contain: demographics, college, revenue, venue capacity, geography, unique reach and causal impact. The analyst labels its statements *Data*, *Model/assumption* or *Unknown*.
- **Connected to execution, with confirmation.** `propose_task`, `propose_task_update` and `propose_campaign_change` only create a **confirmation card**. Nothing is written until the user clicks *Confirm*, which goes through the same mutation path as the UI and is logged as "copilot (confirmed by user)".
- **Follow-ups.** The conversation history is sent with each turn. Confirmed and dismissed actions are fed back into the conversation.
- **Models.** It uses Claude (`claude-opus-5-5` through the Anthropic SDK, with server-side refusal fallback) or Gemini (`gemini-flash-latest` through REST, with Flash fallbacks when busy), whichever key the server has. With both keys, the panel offers a choice.
- **Transparency.** Each answer shows the data lookups it made.

### 4.2 One complete workflow (demo script)

1. **Overview:** the Alerts panel flags *Paid Social: stop or rework* (₹274 per verified visitor, against a stop line of ₹220).
2. **Ask the analyst** "Why is Paid Social flagged and what should we do?". It fetches campaign performance, computes the cost per visitor and show-up rate against Referrals and College, and recommends cutting spend toward the referral and college channels.
3. **Follow up** with "How many extra visitors if we move ₹40k from Paid Social to Student Referrals?". It runs `run_budget_scenario` and labels the result as a model projection.
4. **Ask it to create a task** for the owner. A confirmation card appears; click **Confirm**. The task appears on **Tasks** with an "from analyst" tag, and in **Activity**.
5. **Ask something the data can't answer**, such as "Which college do most attendees come from?". It says the dataset has no college field and offers the closest supported answer.

## 5. Testing

- **`scripts/verify.py`** runs 20 checks:
  - the headline numbers match the independent analysis scripts;
  - date snapshots exclude later data;
  - the planner reproduces Slide 1 (2,050 → 2,438);
  - the query tool reproduces the visitor count;
  - proposals never write;
  - edits flow into the analytics, and reset restores the original data.
- **`scripts/chat_eval.py <url>`** runs live analyst cases: grounded answers with arithmetic, diagnosis, follow-up, a question the data can't answer, date discipline, and a task proposal.
- **Verified on the live deployment:**
  - data loads from Supabase, and a created task persists across reloads;
  - the analyst gave correct grounded answers: walk-in share 6.10% = 125/2,050; Paid Social ₹273.53 vs Referrals ₹69.09 per visitor;
  - before the event (as of 1 March), it correctly reported 0 attendees and labelled the 1,877 visitors as a projection.

## 6. Setup

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env                 # ANTHROPIC_API_KEY and/or GEMINI_API_KEY
.venv/bin/python scripts/dev.py      # http://localhost:5050 (saves to .data/state.json)
.venv/bin/python scripts/verify.py
```

**Deploy (free tiers):**
1. **Supabase:** run [`supabase/schema.sql`](supabase/schema.sql), including the `grant` line.
2. **Vercel:** import the repo, keep the "Other" preset, and set:
   - `SUPABASE_URL`
   - `SUPABASE_SERVICE_ROLE_KEY` (either an `sb_secret_…` key or the legacy `service_role` key)
   - `ANTHROPIC_API_KEY` and/or `GEMINI_API_KEY`

   `vercel.json` routes `/api/*` to the Flask function and serves `public/`. Without Supabase, the app runs on temporary storage, and the sidebar says so.

**Architecture:**

```
public/   no-build frontend (Preact + htm, Chart.js, vendored)   api/index.py  Flask API
core/     data.py (load + dedupe) · metrics.py · dashboard.py · projection.py · rules.py · diagnosis.py
          model.py (planner) · query.py · tools.py · agent.py (Claude/Gemini loop) · app_state.py · store.py
strategy/ analysis scripts + notes behind the deck          scripts/  build_data, dev server, verify, chat_eval
```

## 7. Tools used

| Tool | Plan | Used for |
|---|---|---|
| Claude Code (Claude Opus 5.5) in the Claude desktop app | Claude subscription | Pair-programming the analysis, the model, the app and the deck. I reviewed every number against the scripts |
| Python 3.12, Flask, httpx, openpyxl | Open source | Analysis, API, data conversion |
| Anthropic API / Google Gemini API | Pay-as-you-go / free tier | The embedded analyst |
| Supabase | Free | Persistent state (one JSON table) |
| Vercel | Hobby (free) | Hosting |
| Preact + htm 3.1.1, Chart.js 4.4.6 | Open source, vendored in `public/vendor` | UI and charts (reused unmodified) |
| Claude Slides artifact | Claude | The 3-slide deck |

**Reused, modified and verified.**
- **Libraries:** used as is.
- **Written for this project:** all metrics, model, rules and tool code.
- **Verified:** the app's metrics are checked against the separate analysis scripts (`verify.py`). The model reproduces 2025 exactly before projecting.

## 8. Known limitations

- **Pre-event projection uses the 2025 curve.** Before the event date, projections use the 2025 registration curve as a prior. Replaying 2025 against its own curve matches by construction; for a 2026 campaign it would be a genuine prior.
- **Pre-event show-up is a prior.** Show-up before the event uses the 2025 rate (77% of confirmed), because attendance isn't observed yet.
- **Planner assumptions.** Planner headroom, venue capacity and stretch lever strengths are assumptions [A]. The dataset is synthetic and not city-specific, so Mumbai sizing is external context.
- **Attribution is not causation.** Rules use recorded sources. A holdout test is the planned way to measure the Lifecycle bet's real lift.
- **Analyst speed and quota.** On Gemini's free tier, answers take about 30–60 seconds and can hit the quota. A Claude key or a billed Gemini key avoids this.
- **No accounts.** There's no login, last write wins, and edits are shared by everyone using the link. "Reset everything" restores the original state.
