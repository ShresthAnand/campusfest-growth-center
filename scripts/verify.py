"""Regression checks: metrics match the independent analysis scripts, the
model reproduces Slide 1, tools and the change path work. No AI key needed.
Run: python scripts/verify.py"""
import os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.pop("SUPABASE_URL", None)

from core import store  # noqa: E402
tmp = tempfile.mkdtemp()
store._file_path = lambda: os.path.join(tmp, "state.json")  # isolate from real saved state

from core.data import build_dataset  # noqa: E402
from core.dashboard import compute  # noqa: E402
from core.model import scenario  # noqa: E402
from core.tools import ToolContext  # noqa: E402
from core import app_state  # noqa: E402
import json  # noqa: E402

fails = 0


def check(name, got, want):
    global fails
    ok = got == want
    fails += not ok
    print(("PASS " if ok else "FAIL ") + f"{name}: {got}" + ("" if ok else f" (expected {want})"))


ds = build_dataset({})
d = compute(ds, "2025-04-20")
t = d["totals"]
check("identified external", t["identified"], 3625)
check("registered", t["registered"], 2800)
check("confirmed on eve", t["confirmed"], 2500)
check("verified external visitors", t["visitors"], 2050)
check("walk-ins", t["walkins"], 125)
check("spend", t["marketing_spend_inr"], 274000)
check("duplicate check-ins dropped", ds["quality"]["check_ins"]["duplicates_dropped"], 20)
camp = {c["campaign_id"]: c for c in d["campaigns"]}
check("Paid Social cost per visitor", round(camp["C02"]["cost_per_visitor"]), 274)
check("Paid Social recommendation", camp["C02"]["recommendation"]["action"], "stop")
early = compute(ds, "2025-03-01")
check("snapshot excludes later registrations", early["totals"]["registered"] < 2800, True)
check("snapshot has no visitors before event", early["totals"]["visitors"], 0)
check("launch targets before revision", early["targets"]["version"], "Attendee launch plan")

base = scenario(d, optimise_mix=True, budget=300000)
check("model replays 2025 mix", base["baseline_totals"]["visitors"], 2050)
check("optimised base case (Slide 1)", base["totals"]["visitors"], 2438)

ctx = ToolContext("2025-04-20")
q = json.loads(ctx.run("query_data", {"table": "check_ins", "filters": [
    {"field": "result", "op": "eq", "value": "admitted"}, {"field": "verification", "op": "eq", "value": "verified"},
    {"field": "person_type", "op": "eq", "value": "external"}], "metrics": [{"op": "count_distinct", "field": "person_id"}]}))
check("query tool reproduces visitors", q["result"][0]["count_distinct_person_id"], 2050)
check("calculator", json.loads(ctx.run("calculate", {"expression": "2050/2200"}))["result"], 2050 / 2200)
check("bad table is reported, not crashed", "error" in json.loads(ctx.run("query_data", {"table": "sponsors"})), True)
ctx.run("propose_task", {"title": "x", "rationale": "y"})
check("proposals never write", len(app_state.get_state()["tasks"]), 9)

app_state.mutate("upsert_row", {"table": "daily_marketing", "row": {"activity_id": "AD-C06-0120", "marketing_spend_inr": 60000}})
d2, _, _ = app_state.dashboard("2025-04-20")
check("edit flows into analytics", d2["totals"]["marketing_spend_inr"], 274000 - 1400 + 60000)
app_state.mutate("reset_all", {})
d3, _, _ = app_state.dashboard("2025-04-20")
check("reset restores original", d3["totals"]["marketing_spend_inr"], 274000)

print("\nALL PASSED" if not fails else f"\n{fails} FAILED")
sys.exit(1 if fails else 0)
