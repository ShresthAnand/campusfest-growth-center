"""Dataset loading: bundled original data + saved overrides -> clean tables.

Cleaning rules come straight from the dataset's Read-me:
  * exact repeats of a stable ID are import retries -> count once
  * names are display labels; joins use IDs
  * timestamps are IST wall-clock strings, so 'YYYY-MM-DD HH:MM:SS' strings
    compare correctly as text
"""
import copy, json, os
from functools import lru_cache

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGINAL_PATH = os.path.join(ROOT, "data", "original.json")

# table -> stable id column used for de-duplication (None = no id)
ID_COL = {
    "event": None, "targets": "effective_at", "campaigns": "campaign_id",
    "daily_marketing": "activity_id", "people": "person_id",
    "interactions": "interaction_id", "registrations": "registration_id",
    "registration_history": "history_id", "check_ins": "event_id",
}
TABLES = list(ID_COL)
NUMERIC = {
    "targets": ["identified_external_people_goal", "registration_goal", "unique_external_visitors_goal", "marketing_budget_inr"],
    "daily_marketing": ["impressions", "clicks", "reported_reach", "landing_page_sessions", "registration_starts", "marketing_spend_inr"],
}

TEAM = {"T01": "Riya Kapoor", "T02": "Kabir Shah", "T03": "Meera Iyer", "T04": "Arjun Verma",
        "T05": "Nisha Rao", "T06": "Dev Malhotra"}


@lru_cache(maxsize=1)
def original_raw():
    with open(ORIGINAL_PATH) as fh:
        raw = json.load(fh)
    return {t: [dict(zip(v["columns"], r)) for r in v["rows"]] for t, v in raw.items()}


def original_columns(table):
    rows = original_raw()[table]
    return list(rows[0].keys()) if rows else []


def _num(v):
    if v in (None, ""):
        return 0.0
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _norm_ts(v):
    """Accept 'YYYY-MM-DD', 'YYYY-MM-DDTHH:MM:SS(+05:30)' etc. -> 'YYYY-MM-DD HH:MM:SS'."""
    if v is None:
        return None
    s = str(v).strip().replace("T", " ")
    for tz in ("+05:30", "Z"):
        if s.endswith(tz):
            s = s[: -len(tz)]
    if len(s) == 10:
        s += " 00:00:00"
    return s[:19]


TS_COLS = {"effective_at", "created_at", "planned_start_at", "planned_end_at", "activity_date", "first_seen_at",
           "occurred_at", "registered_at", "history_start", "history_end", "event_starts_at", "event_ends_at"}


def clean_table(table, rows):
    """De-duplicate by stable ID, normalise timestamps and numbers. Returns (rows, stats)."""
    idc = ID_COL.get(table)
    seen, out, dups, conflicts = {}, [], 0, 0
    for r in rows:
        r = dict(r)
        for k in list(r):
            if k in TS_COLS:
                r[k] = _norm_ts(r[k])
        for k in NUMERIC.get(table, []):
            r[k] = _num(r.get(k))
        for k, v in list(r.items()):
            if v is None and k not in TS_COLS:
                r[k] = ""
        if idc:
            key = r.get(idc)
            if key in seen:
                dups += 1
                if seen[key] != r:
                    conflicts += 1
                continue
            seen[key] = r
        out.append(r)
    return out, {"rows_in": len(rows), "duplicates_dropped": dups, "conflicting_duplicates": conflicts}


@lru_cache(maxsize=None)
def _clean_original(table):
    return clean_table(table, original_raw()[table])


def build_dataset(state):
    """Merge original tables with saved overrides. Returns dict with tables + quality stats.
    Returned rows must be treated as read-only (originals are cached)."""
    overrides = (state or {}).get("tables") or {}
    ds, quality, source = {}, {}, {}
    for t in TABLES:
        rows = overrides.get(t)
        if rows is None:
            source[t] = "original"
            ds[t], quality[t] = _clean_original(t)
        else:
            source[t] = "edited"
            ds[t], quality[t] = clean_table(t, rows)
    return {"tables": ds, "quality": quality, "source": source}
