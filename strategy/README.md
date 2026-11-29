# Strategy workings

Every number in the 3-slide deck comes from the scripts in this folder, run on the provided data (`data/*.csv`, exported unchanged from the two workbooks).

```bash
cd strategy
../.venv/bin/python attendee_funnel.py   # cleaned 2025 funnel + campaign economics  -> out/attendee_metrics.json
../.venv/bin/python sponsor_funnel.py    # Challenge B profile (why we didn't pick it)
../.venv/bin/python target_model.py      # Slide 1: base / stretch / sensitivity / Monte Carlo
../.venv/bin/python slide2_bets.py       # Slide 2: isolated + cumulative uplift per bet, ranking
../.venv/bin/python slide3_signals.py    # Slide 3: leading indicators, break-even thresholds
```

| File | What it holds |
|---|---|
| [FINDINGS.md](FINDINGS.md) | Data cleaning rules, the 2025 funnel against targets, campaign economics, and why we chose Challenge A over B |
| [SLIDE1_MODEL.md](SLIDE1_MODEL.md) | City choice, audiences, the funnel model, base and stretch cases, the bridge, sensitivity, Monte Carlo, and every assumption tagged [S]/[E]/[A] |
| [SLIDE2_BETS.md](SLIDE2_BETS.md) | The five bets, the prioritisation framework, contributions, budgets, tests and KPIs, dependencies, and what we reject |
| [SLIDE3_SIGNALS.md](SLIDE3_SIGNALS.md) | Early signals mined from 2025, scale/change/stop thresholds, the pacing gate, and how the dashboard and AI support decisions |

Labels used throughout: **[S]** = sourced from the dataset, **[E]** = external public source, **[A]** = assumption.
