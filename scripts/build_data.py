"""Convert the provided 'Attendee Dataset.xlsx' into data/original.json.

Usage: python scripts/build_data.py path/to/"Attendee Dataset.xlsx"

Keeps every source row (duplicates included - the app de-duplicates at load
time, exactly as the dataset's Read-me instructs) and drops only redundant
display columns that can be re-joined from IDs (campaign/owner names on fact
tables, free-text interaction detail) to keep the bundle small.
"""
import json, os, sys
from datetime import datetime
import openpyxl

SHEETS = {
    "Event": ("event", None),
    "Targets": ("targets", None),
    "Campaigns": ("campaigns", None),
    "Daily Marketing": ("daily_marketing", ["campaign_name", "owner_name"]),
    "People": ("people", ["first_campaign_name", "owner_name"]),
    "Interest and Engagement": ("interactions", ["person_name", "campaign_name", "owner_name", "detail"]),
    "Registrations": ("registrations", ["person_name", "campaign_name", "owner_name"]),
    "Registration History": ("registration_history", ["person_name", "campaign_name", "owner_name"]),
    "Check-ins": ("check_ins", ["person_name", "campaign_name", "owner_name"]),
}


def cell(v):
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return v


def main(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out = {}
    for sheet, (name, drop) in SHEETS.items():
        rows = [r for r in wb[sheet].iter_rows(values_only=True) if r and any(c is not None for c in r)]
        hdr = [h for h in rows[0] if h is not None]
        keep = [i for i, h in enumerate(hdr) if not drop or h not in drop]
        out[name] = {"columns": [hdr[i] for i in keep],
                     "rows": [[cell(r[i]) if i < len(r) else None for i in keep] for r in rows[1:]]}
        print(f"{name:22s} {len(out[name]['rows']):6d} rows  cols={out[name]['columns']}")
    dest = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "original.json")
    with open(dest, "w") as fh:
        json.dump(out, fh, separators=(",", ":"))
    print("wrote", dest, os.path.getsize(dest) // 1024, "KB")


if __name__ == "__main__":
    main(sys.argv[1])
