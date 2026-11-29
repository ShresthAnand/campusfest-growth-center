"""Safe, generic aggregation over the (cleaned, enriched) source tables.
Used by the copilot to answer questions no pre-built view covers."""
from collections import defaultdict
from datetime import datetime, timedelta
from .metrics import cutoff_of, latest_status, campaign_names

TIME_COL = {"daily_marketing": "activity_date", "people": "first_seen_at", "interactions": "occurred_at",
            "registrations": "registered_at", "registration_history": "effective_at", "check_ins": "occurred_at",
            "targets": "effective_at", "campaigns": "created_at"}
OPS = {"eq", "ne", "in", "not_in", "gt", "gte", "lt", "lte", "contains", "is_empty", "not_empty"}
AGGS = {"count", "count_distinct", "sum", "avg", "min", "max"}


def enriched(ds, table, cut):
    T = ds["tables"]
    if table not in T:
        raise ValueError(f"unknown table '{table}'. Tables: {', '.join(T)}")
    names = campaign_names(ds)
    pt = {p["person_id"]: p["person_type"] for p in T["people"]}
    tc = TIME_COL.get(table)
    rows = [r for r in T[table] if not tc or (r.get(tc) and r[tc] <= cut)]
    extra = {}
    if table == "registrations":
        st = latest_status(ds, cut)
        vis = {c["person_id"] for c in T["check_ins"] if c["occurred_at"] <= cut and c["result"] == "admitted"
               and c["verification"] == "verified"}
        extra = lambda r: {"status_as_of": st.get(r["registration_id"], "no_status"), "attended": r["person_id"] in vis}
    out = []
    for r in rows:
        x = dict(r)
        if "campaign_id" in x or "first_campaign_id" in x:
            x["campaign_name"] = names.get(x.get("campaign_id") or x.get("first_campaign_id"), "")
        if "person_id" in x and table != "people":
            x["person_type"] = pt.get(x["person_id"], "unknown")
        if tc and x.get(tc):
            dt = datetime.strptime(x[tc][:10], "%Y-%m-%d")
            x["date"] = x[tc][:10]
            x["week"] = (dt - timedelta(days=dt.weekday())).strftime("%Y-%m-%d")
            x["month"] = x[tc][:7]
            x["hour"] = int(x[tc][11:13]) if len(x[tc]) >= 13 else None
        if extra:
            x.update(extra(r))
        out.append(x)
    return out


def _match(v, op, val):
    if op == "is_empty":
        return v in (None, "")
    if op == "not_empty":
        return v not in (None, "")
    if op in ("in", "not_in"):
        vals = val if isinstance(val, list) else [val]
        hit = v in vals or str(v) in [str(a) for a in vals]
        return hit if op == "in" else not hit
    if op == "contains":
        return str(val).lower() in str(v).lower()
    if isinstance(v, bool):
        a, b = v, (str(val).lower() in ("true", "1", "yes"))
    else:
        try:
            a, b = float(v), float(val)
        except (TypeError, ValueError):
            a, b = str(v), str(val)
    return {"eq": a == b, "ne": a != b, "gt": a > b, "gte": a >= b, "lt": a < b, "lte": a <= b}[op]


def run_query(ds, as_of, table, filters=None, group_by=None, metrics=None, sort=None, limit=50):
    cut = cutoff_of(as_of)
    rows = enriched(ds, table, cut)
    cols = sorted({k for r in rows[:200] for k in r})
    for f in filters or []:
        if f.get("op") not in OPS:
            raise ValueError(f"bad op {f.get('op')}; allowed {sorted(OPS)}")
        if rows and f["field"] not in rows[0] and f["field"] not in cols:
            raise ValueError(f"unknown field '{f['field']}' on {table}. Fields: {cols}")
        rows = [r for r in rows if _match(r.get(f["field"]), f["op"], f.get("value"))]
    metrics = metrics or [{"op": "count"}]
    for m in metrics:
        if m.get("op") not in AGGS:
            raise ValueError(f"bad aggregation {m.get('op')}; allowed {sorted(AGGS)}")
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r.get(g) for g in (group_by or []))].append(r)
    result = []
    for key, rs in groups.items():
        row = dict(zip(group_by or [], key))
        for m in metrics:
            f, op = m.get("field"), m["op"]
            alias = m.get("as") or (op if not f else f"{op}_{f}")
            vals = [r.get(f) for r in rs] if f else rs
            if op == "count":
                row[alias] = len(rs)
            elif op == "count_distinct":
                row[alias] = len({v for v in vals if v not in (None, "")})
            else:
                nums = [float(v) for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)]
                if op == "sum": row[alias] = round(sum(nums), 2)
                elif op == "avg": row[alias] = round(sum(nums) / len(nums), 4) if nums else None
                elif op == "min": row[alias] = min(nums) if nums else None
                elif op == "max": row[alias] = max(nums) if nums else None
        result.append(row)
    if sort:
        key, desc = sort.get("by"), sort.get("desc", True)
        result.sort(key=lambda r: (r.get(key) is None, r.get(key)), reverse=desc)
    elif group_by:
        result.sort(key=lambda r: tuple(str(r.get(g)) for g in group_by))
    limit = max(1, min(int(limit or 50), 500))
    return {"table": table, "as_of": as_of, "rows_matched": len(rows), "groups": len(result),
            "result": result[:limit], "truncated": len(result) > limit, "fields": cols}
