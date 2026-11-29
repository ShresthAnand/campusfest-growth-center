"""Application state: defaults + saved changes, and every allowed mutation.
All writes go through mutate() so the UI and the copilot share one path."""
import copy, uuid
from datetime import datetime, timezone
from . import store
from .defaults import defaults
from .data import TABLES, ID_COL, build_dataset
from .dashboard import compute

TASK_STATUS = {"todo", "in_progress", "blocked", "done"}
CAMPAIGN_STATUS = {"active", "paused", "stopped"}
EDITABLE_TABLES = set(TABLES)


def get_state():
    st = defaults()
    st.update({k: v for k, v in store.load_all().items() if k in store.KEYS})
    return st


def dataset(state=None):
    return build_dataset(state or get_state())


def dashboard(as_of=None, state=None):
    state = state or get_state()
    ds = build_dataset(state)
    as_of = as_of or state["settings"].get("default_as_of") or ds["tables"]["event"][0]["history_end"][:10]
    return compute(ds, as_of, state["settings"], state["campaign_meta"]), ds, state


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _log(state, actor, op, summary):
    log = (state.get("log") or [])[-199:]
    log.append({"at": _now(), "actor": actor, "op": op, "summary": summary})
    return log


class MutationError(ValueError):
    pass


def mutate(op, payload, actor="user"):
    """Apply one change and persist it. Returns {'ok': True, 'summary': ..., 'result': ...}."""
    st = get_state()
    p = payload or {}
    upd, summary, result = {}, "", None

    if op == "upsert_task":
        tasks = st["tasks"]
        t = {k: p.get(k) for k in ("id", "title", "owner", "due", "status", "priority", "initiative_id",
                                   "campaign_id", "notes", "kpi") if k in p}
        if t.get("status") and t["status"] not in TASK_STATUS:
            raise MutationError(f"status must be one of {sorted(TASK_STATUS)}")
        existing = next((x for x in tasks if x["id"] == t.get("id")), None) if t.get("id") else None
        if existing:
            existing.update({k: v for k, v in t.items() if v is not None})
            existing["updated_at"] = _now()
            result, summary = existing, f"Updated task {existing['id']}: {existing['title']}"
        else:
            if not t.get("title"):
                raise MutationError("a new task needs a title")
            n = max([int(x["id"][1:]) for x in tasks if x["id"][1:].isdigit()] + [0]) + 1
            t = {"status": "todo", "priority": "medium", "owner": "", "due": "", "initiative_id": "",
                 "campaign_id": "", **{k: v for k, v in t.items() if v is not None}, "id": f"T{n}",
                 "source": actor, "created_at": _now()}
            tasks.append(t)
            result, summary = t, f"Created task {t['id']}: {t['title']}"
        upd["tasks"] = tasks

    elif op == "delete_task":
        before = len(st["tasks"])
        st["tasks"] = [x for x in st["tasks"] if x["id"] != p.get("id")]
        if len(st["tasks"]) == before:
            raise MutationError(f"no task {p.get('id')}")
        upd["tasks"], summary = st["tasks"], f"Deleted task {p.get('id')}"

    elif op == "update_campaign":
        cid = p.get("campaign_id")
        ds = build_dataset(st)
        if cid not in {c["campaign_id"] for c in ds["tables"]["campaigns"]}:
            raise MutationError(f"unknown campaign {cid}")
        meta = st["campaign_meta"].setdefault(cid, {})
        if "status" in p:
            if p["status"] not in CAMPAIGN_STATUS:
                raise MutationError(f"status must be one of {sorted(CAMPAIGN_STATUS)}")
            meta["status"] = p["status"]
        if "budget_inr" in p:
            meta["budget_inr"] = None if p["budget_inr"] in (None, "") else float(p["budget_inr"])
        for k in ("owner_name", "notes"):
            if k in p:
                meta[k] = p[k]
        upd["campaign_meta"] = st["campaign_meta"]
        summary = f"Updated campaign {cid}: " + ", ".join(f"{k}={p[k]}" for k in p if k != "campaign_id")

    elif op == "update_initiative":
        ini = next((x for x in st["initiatives"] if x["id"] == p.get("id")), None)
        if not ini:
            raise MutationError(f"no initiative {p.get('id')}")
        for k in ("owner", "budget_inr", "scale", "stop", "manual_value", "status_override", "notes"):
            if k in p:
                ini[k] = p[k]
        upd["initiatives"] = st["initiatives"]
        summary = f"Updated initiative {ini['id']} ({ini['name']})"

    elif op in ("replace_table", "upsert_row", "delete_row", "reset_table"):
        table = p.get("table")
        if table not in EDITABLE_TABLES:
            raise MutationError(f"table must be one of {sorted(EDITABLE_TABLES)}")
        tables = st["tables"]
        if op == "reset_table":
            tables.pop(table, None)
            summary = f"Reset {table} to the original data"
        else:
            rows = tables.get(table)
            if rows is None:
                rows = copy.deepcopy(build_dataset({})["tables"][table])
            idc = ID_COL[table]
            if op == "replace_table":
                new = p.get("rows")
                if not isinstance(new, list) or not new:
                    raise MutationError("rows must be a non-empty list")
                missing = [c for c in _required(table) if c not in new[0]]
                if missing:
                    raise MutationError(f"uploaded {table} is missing columns: {missing}")
                rows, summary = new, f"Replaced {table} with {len(new)} uploaded rows"
            elif op == "upsert_row":
                row = p.get("row") or {}
                if not idc:
                    raise MutationError(f"{table} has no row id; edit it by uploading a replacement")
                if not row.get(idc):
                    row[idc] = f"{table[:2].upper()}-{uuid.uuid4().hex[:8]}"
                i = next((n for n, r in enumerate(rows) if r.get(idc) == row[idc]), None)
                if i is None:
                    rows.append(row); summary = f"Added row {row[idc]} to {table}"
                else:
                    rows[i] = {**rows[i], **row}; summary = f"Edited row {row[idc]} in {table}"
                result = row
            else:
                key = p.get("id")
                n0 = len(rows)
                rows = [r for r in rows if r.get(idc) != key]
                if len(rows) == n0:
                    raise MutationError(f"no row {key} in {table}")
                summary = f"Deleted row {key} from {table}"
            tables[table] = rows
        upd["tables"] = tables

    elif op == "update_settings":
        st["settings"].setdefault("thresholds", {}).update(p.get("thresholds") or {})
        if p.get("default_as_of"):
            st["settings"]["default_as_of"] = p["default_as_of"]
        upd["settings"], summary = st["settings"], "Updated settings"

    elif op == "reset_all":
        store.save({k: None for k in store.KEYS})
        return {"ok": True, "summary": "Reset everything to the original data and seed plan"}
    else:
        raise MutationError(f"unknown operation {op}")

    upd["log"] = _log(st, actor, op, summary)
    store.save(upd)
    return {"ok": True, "summary": summary, "result": result}


def _required(table):
    from .data import original_columns
    return [c for c in original_columns(table) if c.endswith("_id") or c in
            ("activity_date", "marketing_spend_inr", "status", "result", "verification", "person_type",
             "first_seen_at", "registered_at", "effective_at", "occurred_at", "event_type")]
