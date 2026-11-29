# CampusFest Growth Center

Command center for **Challenge A: Attendee Growth**. It gives you an analytics dashboard, campaign and task management, a budget planner, and an embedded AI growth analyst. Everything works on the provided CampusFest 2025 attendee dataset and on any edits you save.

## What it does

| Area | What you can do |
|---|---|
| **Overview** | See the funnel against targets, spend against budget, cost per registration and per visitor, projected outcomes, alerts, the biggest bottleneck and this week's changes. Pick any **as-of date**: every number is recomputed as at the end of that day. |
| **Campaigns** | Compare per-campaign KPIs and conversion rates. Each campaign gets a scale / change / stop recommendation with its reason. You can edit status, budget, owner and notes. |
| **Plan & bets** | Track the five strategic bets: live KPIs against their thresholds, the next action, and one click to turn that action into a task. The budget planner runs a diminishing-returns model with an "Optimise mix" button. Decision thresholds are editable. |
| **Tasks** | Kanban board with owners, deadlines, priorities and overdue flags. Tasks link to campaigns and bets. |
| **Data** | Browse, edit, add or delete any source row. Export a table as CSV, re-upload it to replace the table, and reset to the original data. |
| **Activity** | Audit log of every saved change, including changes made through the analyst. |
| **AI analyst** | Answers from live app data through tools, does arithmetic with a calculator, shows the data lookups it made and says when the data can't answer. It proposes tasks and campaign changes that **you confirm** before anything is saved. |

## Run locally

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env        # add ANTHROPIC_API_KEY and/or GEMINI_API_KEY
.venv/bin/python scripts/dev.py   # http://localhost:5050
.venv/bin/python scripts/verify.py   # 20 regression checks, no AI key needed
```

Locally, changes are saved to `.data/state.json`.

## Deploy (Vercel + Supabase, free tiers)

1. **Supabase:** create a project, open the SQL editor and run `supabase/schema.sql`. Then copy the Project URL and the `service_role` key from Project Settings → API.
2. **GitHub:** push this folder to a repository.
3. **Vercel:** choose New Project, import the repository and keep the "Other" framework. Add these environment variables:
   - `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`
   - `ANTHROPIC_API_KEY` and/or `GEMINI_API_KEY`
   - optionally `CLAUDE_MODEL` (default `claude-opus-5-5`) and `GEMINI_MODEL` (default `gemini-3.8-flash`; if unavailable, the app picks the newest flash model)

   Then deploy. `vercel.json` routes `/api/*` to the Python function, and `public/` is served as static files.
4. Without Supabase the app still runs on Vercel, but changes live in temporary storage and can reset. The sidebar shows which storage is active.

## Architecture

```
public/            no-build frontend: Preact + htm, Chart.js (vendored)
api/index.py       Flask API (one Vercel Python function)
core/data.py       loads data/original.json + saved overrides; de-duplicates by stable ID
core/metrics.py    person-level sets for an as-of date (identified, registered, status, visitors)
core/dashboard.py  totals, rates, per-campaign KPIs, timeline, recommendations
core/projection.py pacing projection, run-rate, spend forecast
core/rules.py      scale / change / stop rules (thresholds in settings)
core/diagnosis.py  bottleneck, stage losses, week-over-week drivers, alerts
core/model.py      budget planner (saturating response curves, greedy optimiser)
core/query.py      safe generic aggregation used by the analyst
core/tools.py      analyst tools (read tools + confirm-first proposals)
core/agent.py      tool-use loop for Claude (Anthropic SDK) or Gemini (REST)
core/app_state.py  every allowed mutation, plus the change log
core/store.py      Supabase / local file / temporary storage
scripts/build_data.py  rebuilds data/original.json from the provided xlsx
```

## Metric definitions (from the dataset's Read-me)

- **Identified:** distinct *external* `person_id` with `first_seen_at` on or before the as-of date.
- **Registered:** distinct external people with a registration created on or before that date.
- **Confirmed:** registrations whose latest status version on that date is `confirmed`.
- **Verified visitor:** distinct external person with an `admitted` **and** `verified` check-in. Walk-ins are included. Internal, staff and test people are excluded.
- Repeated stable IDs are import retries and count once: 2 daily rows, 4 status versions and 20 check-ins.
- Reach and impressions are events, not unique people. Campaign attribution is a recorded source, not causation.

## Known limitations

- **The projection replays 2025 against its own curve.** Before the event date, projections use the 2025 registration curve as a prior. Replaying 2025 against its own curve makes the projection match by construction. In a live 2026 campaign the 2025 curve would be a genuine prior.
- **Pre-event show-up is a prior.** Before the event, show-up uses the 2025 rate (77% of confirmed), because attendance isn't observed yet.
- **The planner is a model, not data.** Channel headroom multipliers and the venue capacity are assumptions. See the strategy README.
- **Concurrent edits:** the last write wins, and there are no user accounts.
- **Chat history** is kept per browser in local storage, and the server is stateless.
