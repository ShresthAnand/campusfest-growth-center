"""Shared helpers: load CSVs, dedupe import retries by stable ID, snapshot cutoffs."""
import csv, os
from datetime import datetime

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def load(name, id_col=None):
    """Load data/<name>.csv. If id_col is given, drop exact repeats of that ID
    (the README says repeated IDs are import retries and count once).
    Returns (rows, n_duplicates_dropped, n_conflicting_duplicates)."""
    with open(os.path.join(DATA, name + ".csv"), newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not id_col:
        return rows, 0, 0
    seen, out, dup, conflict = {}, [], 0, 0
    for r in rows:
        k = r[id_col]
        if k in seen:
            dup += 1
            if seen[k] != r:
                conflict += 1
            continue
        seen[k] = r
        out.append(r)
    return out, dup, conflict


def ts(s):
    if not s:
        return None
    s = s.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    return datetime.fromisoformat(s)


def num(s):
    return float(s) if s not in ("", None) else 0.0


def latest_by(rows, key, time_col, cutoff=None):
    """Latest full-state version per entity at or before cutoff."""
    best = {}
    for r in rows:
        t = ts(r[time_col])
        if cutoff and t > cutoff:
            continue
        k = r[key]
        if k not in best or t >= ts(best[k][time_col]):
            best[k] = r
    return best


def pct(a, b):
    return f"{100*a/b:.1f}%" if b else "n/a"


def inr(x):
    return f"₹{x:,.0f}"
