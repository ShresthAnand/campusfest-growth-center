"""Copilot tools: provider-neutral specs (JSON Schema) + executors that read
live application data. Write tools never write: they register a proposal the
user must confirm in the UI."""
import ast, json, operator, uuid
from .app_state import get_state, build_dataset
from .dashboard import compute
from .query import run_query
from .model import scenario
from .initiatives import evaluate as eval_initiatives
from . import dictionary

AS_OF = {"type": "string", "description": "Snapshot date YYYY-MM-DD (end of day IST). Omit to use the date selected in the app."}


def _obj(props, required=()):
    return {"type": "object", "properties": props, "required": list(required), "additionalProperties": False}


SPECS = [
    {"name": "get_overview", "description": "Headline funnel vs targets for a date: identified, registered, confirmed, verified visitors, spend vs budget, conversion rates, projection and its method, phase (pre/during/post event).",
     "input_schema": _obj({"as_of": AS_OF})},
    {"name": "get_campaign_performance", "description": "Per-campaign metrics (spend, clicks, identified, registered, confirmed, visitors, conversion rates, cost per registration/confirmed/visitor, opt-outs, budget, status, owner) and the rule-based scale/change/stop recommendation with its reason.",
     "input_schema": _obj({"as_of": AS_OF, "campaign_id": {"type": "string", "description": "C01..C07; omit for all"}})},
    {"name": "get_diagnosis", "description": "Bottleneck stage (largest people loss), stage losses, week-over-week registration change by campaign (drivers), and alerts (pacing, budget, campaigns to stop/scale).",
     "input_schema": _obj({"as_of": AS_OF})},
    {"name": "get_timeseries", "description": "Daily or weekly series up to the date: spend, identified, registered (+ cumulative); weekly also has registrations by campaign.",
     "input_schema": _obj({"as_of": AS_OF, "granularity": {"type": "string", "enum": ["day", "week"]},
                           "last_n": {"type": "integer", "description": "Only the last N periods"}})},
    {"name": "query_data", "description": "Flexible aggregation over source tables for questions no other tool answers. Tables: daily_marketing, people, interactions, registrations (adds status_as_of, attended), registration_history, check_ins, campaigns, targets. Every row gets campaign_name, person_type, date, week, month, hour where applicable. Remember: count people with count_distinct on person_id and filter person_type=external.",
     "input_schema": _obj({
         "as_of": AS_OF, "table": {"type": "string"},
         "filters": {"type": "array", "items": _obj({"field": {"type": "string"},
                     "op": {"type": "string", "enum": ["eq", "ne", "in", "not_in", "gt", "gte", "lt", "lte", "contains", "is_empty", "not_empty"]},
                     "value": {}}, ["field", "op"])},
         "group_by": {"type": "array", "items": {"type": "string"}},
         "metrics": {"type": "array", "items": _obj({"op": {"type": "string", "enum": ["count", "count_distinct", "sum", "avg", "min", "max"]},
                     "field": {"type": "string"}, "as": {"type": "string"}}, ["op"])},
         "sort": _obj({"by": {"type": "string"}, "desc": {"type": "boolean"}}, ["by"]),
         "limit": {"type": "integer"}}, ["table"])},
    {"name": "get_data_dictionary", "description": "Table descriptions, metric definitions, and the list of things the data does NOT contain. Check this before answering questions about demographics, revenue, capacity, geography or causality.",
     "input_schema": _obj({})},
    {"name": "get_plan", "description": "The five strategic bets (initiatives) with KPI, live value, thresholds, status (scale/change/stop) and next action; plus campaign budgets and settings thresholds.",
     "input_schema": _obj({"as_of": AS_OF})},
    {"name": "run_budget_scenario", "description": "What-if model: projected identified/registered/visitors by campaign for a budget allocation, or the optimal mix for a total budget. Calibrated on current data; projections are model assumptions, not data.",
     "input_schema": _obj({"allocations": {"type": "object", "description": "campaign_id -> rupees; omitted campaigns keep actual spend", "additionalProperties": {"type": "number"}},
                           "optimise_total_budget": {"type": "number", "description": "If set, ignore allocations and find the best mix for this total"},
                           "reg_gap_close": {"type": "number", "description": "0-1 lever: close this share of the gap to the best campaign's registration rate"},
                           "show_gap_close": {"type": "number", "description": "0-1 lever for show-up rate"}})},
    {"name": "list_tasks", "description": "Tasks with owner, due date, status, linked campaign/initiative. Overdue = not done and due before the selected date.",
     "input_schema": _obj({"status": {"type": "string"}, "owner": {"type": "string"}, "campaign_id": {"type": "string"},
                           "initiative_id": {"type": "string"}, "overdue_only": {"type": "boolean"}, "as_of": AS_OF})},
    {"name": "calculate", "description": "Evaluate arithmetic exactly (+ - * / ** % parentheses, round, min, max, abs). Put ALL the numbers you need in ONE call via 'expressions' (a list). Use for every derived number you state.",
     "input_schema": _obj({"expressions": {"type": "array", "items": {"type": "string"}, "description": "e.g. [\"125/2050*100\", \"93000/340\"]"},
                           "expression": {"type": "string", "description": "single expression (legacy)"}})},
    {"name": "propose_task", "description": "Propose creating a task. Does NOT create it: the user sees a confirmation card and decides. Say that it is awaiting confirmation.",
     "input_schema": _obj({"title": {"type": "string"}, "owner": {"type": "string"}, "due": {"type": "string", "description": "YYYY-MM-DD"},
                           "priority": {"type": "string", "enum": ["low", "medium", "high"]}, "campaign_id": {"type": "string"},
                           "initiative_id": {"type": "string"}, "rationale": {"type": "string", "description": "Evidence behind the task, with numbers"}},
                          ["title", "rationale"])},
    {"name": "propose_task_update", "description": "Propose changing an existing task (status, owner, due). Requires user confirmation.",
     "input_schema": _obj({"id": {"type": "string"}, "status": {"type": "string", "enum": ["todo", "in_progress", "blocked", "done"]},
                           "owner": {"type": "string"}, "due": {"type": "string"}, "rationale": {"type": "string"}}, ["id", "rationale"])},
    {"name": "propose_campaign_change", "description": "Propose changing a campaign's status (active/paused/stopped), budget or owner. Requires user confirmation.",
     "input_schema": _obj({"campaign_id": {"type": "string"}, "status": {"type": "string", "enum": ["active", "paused", "stopped"]},
                           "budget_inr": {"type": "number"}, "owner_name": {"type": "string"}, "rationale": {"type": "string"}},
                          ["campaign_id", "rationale"])},
]

_BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow, ast.Mod: operator.mod, ast.FloorDiv: operator.floordiv}
_FN = {"round": round, "min": min, "max": max, "abs": abs}


def safe_eval(expr):
    def ev(n):
        if isinstance(n, ast.Expression): return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _BIN:
            if isinstance(n.op, ast.Pow) and abs(ev(n.right)) > 100: raise ValueError("exponent too large")
            return _BIN[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            return -ev(n.operand) if isinstance(n.op, ast.USub) else ev(n.operand)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in _FN:
            return _FN[n.func.id](*[ev(a) for a in n.args])
        raise ValueError("only arithmetic is allowed")
    return ev(ast.parse(expr.replace(",", "").replace("₹", ""), mode="eval"))


class ToolContext:
    def __init__(self, as_of):
        self.state = get_state()
        self.ds = build_dataset(self.state)
        self.as_of = as_of
        self.proposals = []
        self.trace = []
        self._dash = {}

    def dash(self, as_of=None):
        a = (as_of or self.as_of)[:10]
        if a not in self._dash:
            self._dash[a] = compute(self.ds, a, self.state["settings"], self.state["campaign_meta"])
        return self._dash[a]

    def snapshot(self):
        """Compact live numbers given to the model up front, so simple questions need no tool round-trip."""
        D = self.dash()
        t, tg, r = D["totals"], D["targets"], D["rates"]
        camps = [{k: (round(c[k], 3) if isinstance(c[k], float) else c[k]) for k in
                  ("campaign_id", "campaign", "owner", "status", "spend", "budget", "identified", "registered", "confirmed",
                   "visitors", "ident_to_reg", "reg_to_conf", "conf_to_visit", "cost_per_reg", "cost_per_confirmed",
                   "cost_per_visitor", "opt_outs")} | {"recommendation": c["recommendation"]["action"]} for c in D["campaigns"]]
        return json.dumps({"as_of": D["as_of"], "phase": D["phase"], "days_to_event": D["days_to_event"],
                           "targets": {k: tg[k] for k in ("version", "identified", "registered", "visitors", "budget")},
                           "totals": {k: t[k] for k in ("identified", "registered", "confirmed", "visitors", "visitors_registered",
                                                         "walkins", "marketing_spend_inr", "opt_outs", "status")},
                           "rates": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()},
                           "projection": {k: D["projection"].get(k) for k in ("registered", "visitors", "spend", "kind")},
                           "campaigns": camps}, default=str, separators=(",", ":"))

    def run(self, name, args):
        args = args or {}
        try:
            out = getattr(self, "t_" + name)(**args)
        except TypeError as e:
            out = {"error": f"bad arguments: {e}"}
        except Exception as e:  # tool errors go back to the model
            out = {"error": str(e)}
        self.trace.append({"tool": name, "args": args, "ok": "error" not in out})
        return json.dumps(out, default=str)[:24000]

    # ---- read tools
    def t_get_overview(self, as_of=None):
        D = self.dash(as_of)
        return {k: D[k] for k in ("as_of", "phase", "days_to_event", "event", "targets", "totals", "rates", "projection", "data_source")}

    def t_get_campaign_performance(self, as_of=None, campaign_id=None):
        D = self.dash(as_of)
        rows = [c for c in D["campaigns"] if not campaign_id or c["campaign_id"] == campaign_id]
        return {"as_of": D["as_of"], "phase": D["phase"], "portfolio": D["portfolio"], "campaigns": rows}

    def t_get_diagnosis(self, as_of=None):
        D = self.dash(as_of)
        return {"as_of": D["as_of"], "phase": D["phase"], **D["diagnosis"]}

    def t_get_timeseries(self, as_of=None, granularity="week", last_n=None):
        D = self.dash(as_of)
        rows = D["weekly"] if granularity == "week" else D["daily"]
        return {"as_of": D["as_of"], "granularity": granularity, "rows": rows[-last_n:] if last_n else rows}

    def t_query_data(self, table, as_of=None, filters=None, group_by=None, metrics=None, sort=None, limit=50):
        return run_query(self.ds, (as_of or self.as_of)[:10], table, filters, group_by, metrics, sort, limit)

    def t_get_data_dictionary(self):
        return dictionary.describe()

    def t_get_plan(self, as_of=None):
        D = self.dash(as_of)
        from .rules import DEFAULTS
        return {"initiatives": eval_initiatives(self.state["initiatives"], D),
                "campaign_budgets": {c["campaign_id"]: {"campaign": c["campaign"], "budget": c["budget"], "spend": c["spend"], "status": c["status"]} for c in D["campaigns"]},
                "thresholds": {**DEFAULTS, **self.state["settings"].get("thresholds", {})}}

    def t_run_budget_scenario(self, allocations=None, optimise_total_budget=None, reg_gap_close=0, show_gap_close=0):
        latest = self.ds["tables"]["event"][0]["history_end"][:10]
        D = self.dash(max(self.as_of[:10], latest) if self.as_of else latest)
        levers = {"reg_gap_close": reg_gap_close or 0, "show_gap_close": show_gap_close or 0}
        return scenario(D, allocations=allocations, budget=optimise_total_budget, levers=levers,
                        optimise_mix=bool(optimise_total_budget))

    def t_list_tasks(self, status=None, owner=None, campaign_id=None, initiative_id=None, overdue_only=False, as_of=None):
        a = (as_of or self.as_of)[:10]
        out = []
        for t in self.state["tasks"]:
            od = t.get("status") != "done" and t.get("due") and t["due"] < a
            if (status and t.get("status") != status) or (owner and owner.lower() not in (t.get("owner") or "").lower()) \
                    or (campaign_id and t.get("campaign_id") != campaign_id) or (initiative_id and t.get("initiative_id") != initiative_id) \
                    or (overdue_only and not od):
                continue
            out.append({**t, "overdue": bool(od)})
        return {"as_of": a, "count": len(out), "tasks": out}

    def t_calculate(self, expressions=None, expression=None):
        exprs = list(expressions or []) + ([expression] if expression else [])
        if not exprs:
            return {"error": "give 'expressions'"}
        out = []
        for e in exprs[:30]:
            try:
                out.append({"expression": e, "result": safe_eval(e)})
            except Exception as ex:
                out.append({"expression": e, "error": str(ex)})
        return {"results": out, "result": out[0].get("result") if len(out) == 1 else None}

    # ---- proposals (need confirmation)
    def _propose(self, kind, op, payload, rationale):
        pid = "P-" + uuid.uuid4().hex[:6]
        self.proposals.append({"id": pid, "kind": kind, "op": op, "payload": payload, "rationale": rationale})
        return {"proposal_id": pid, "status": "awaiting user confirmation in the app", "payload": payload}

    def t_propose_task(self, title, rationale, owner="", due="", priority="medium", campaign_id="", initiative_id=""):
        return self._propose("Create task", "upsert_task", {"title": title, "owner": owner, "due": due, "priority": priority,
                             "campaign_id": campaign_id, "initiative_id": initiative_id, "notes": rationale}, rationale)

    def t_propose_task_update(self, id, rationale, status=None, owner=None, due=None):
        if not any(t["id"] == id for t in self.state["tasks"]):
            return {"error": f"no task {id}"}
        payload = {"id": id, **{k: v for k, v in (("status", status), ("owner", owner), ("due", due)) if v}}
        return self._propose("Update task", "upsert_task", payload, rationale)

    def t_propose_campaign_change(self, campaign_id, rationale, status=None, budget_inr=None, owner_name=None):
        if campaign_id not in {c["campaign_id"] for c in self.ds["tables"]["campaigns"]}:
            return {"error": f"unknown campaign {campaign_id}"}
        payload = {"campaign_id": campaign_id, **{k: v for k, v in (("status", status), ("budget_inr", budget_inr), ("owner_name", owner_name)) if v is not None}}
        return self._propose("Change campaign", "update_campaign", payload, rationale)
