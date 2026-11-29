"""HTTP API (Flask). Vercel runs this file as one Python function; locally
`python scripts/dev.py` serves it together with the static frontend."""
import csv, io, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, jsonify, request, Response  # noqa: E402
from core import app_state, store, agent  # noqa: E402
from core.app_state import MutationError  # noqa: E402
from core.initiatives import evaluate as eval_initiatives  # noqa: E402
from core.model import scenario  # noqa: E402
from core.rules import DEFAULTS as RULE_DEFAULTS  # noqa: E402
from core.data import TABLES  # noqa: E402

app = Flask(__name__)


@app.errorhandler(MutationError)
def _bad(e):
    return jsonify({"ok": False, "error": str(e)}), 400


@app.errorhandler(Exception)
def _err(e):
    code = getattr(e, "code", 500)
    return jsonify({"ok": False, "error": str(e)}), code if isinstance(code, int) else 500


@app.get("/api/config")
def config():
    st = app_state.get_state()
    ds = app_state.dataset(st)
    ev = ds["tables"]["event"][0]
    return jsonify({"providers": agent.providers(), "storage": store.backend(),
                    "default_as_of": st["settings"].get("default_as_of"),
                    "history_start": ev["history_start"][:10], "history_end": ev["history_end"][:10],
                    "event_start": ev["event_starts_at"], "event_end": ev["event_ends_at"], "event_name": ev["event_name"],
                    "tables": TABLES})


@app.get("/api/ai-status")
def ai_status():
    """Model names only (no keys): which Gemini models this key can call."""
    return jsonify({"providers": agent.providers(), "gemini_models": agent.gemini_models(),
                    "gemini_default": os.environ.get("GEMINI_MODEL") or agent.GEMINI_DEFAULT})


@app.get("/api/dashboard")
def dashboard():
    dash, ds, st = app_state.dashboard(request.args.get("as_of"))
    return jsonify({"dash": dash, "initiatives": eval_initiatives(st["initiatives"], dash), "tasks": st["tasks"],
                    "log": st["log"][-40:][::-1], "settings": st["settings"],
                    "thresholds": {**RULE_DEFAULTS, **st["settings"].get("thresholds", {})}})


@app.get("/api/table/<name>")
def table(name):
    if name not in TABLES:
        return jsonify({"ok": False, "error": "unknown table"}), 404
    ds = app_state.dataset()
    rows = ds["tables"][name]
    q = (request.args.get("q") or "").lower()
    if q:
        rows = [r for r in rows if q in " ".join(str(v) for v in r.values()).lower()]
    off, lim = int(request.args.get("offset", 0)), min(int(request.args.get("limit", 100)), 1000)
    cols = list(rows[0].keys()) if rows else []
    return jsonify({"table": name, "total": len(rows), "columns": cols, "rows": rows[off:off + lim],
                    "source": ds["source"][name], "quality": ds["quality"][name]})


@app.get("/api/export/<name>")
def export(name):
    if name not in TABLES:
        return jsonify({"ok": False, "error": "unknown table"}), 404
    rows = app_state.dataset()["tables"][name]
    buf = io.StringIO()
    if rows:
        w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={name}.csv"})


@app.post("/api/mutate")
def mutate():
    body = request.get_json(force=True) or {}
    return jsonify(app_state.mutate(body.get("op"), body.get("payload"), actor=body.get("actor") or "user"))


@app.post("/api/confirm")
def confirm():
    """Execute a copilot proposal the user confirmed."""
    p = (request.get_json(force=True) or {}).get("proposal") or {}
    if p.get("op") not in ("upsert_task", "update_campaign"):
        return jsonify({"ok": False, "error": "this proposal type cannot be executed"}), 400
    return jsonify(app_state.mutate(p["op"], p.get("payload"), actor="copilot (confirmed by user)"))


@app.post("/api/scenario")
def run_scenario():
    b = request.get_json(force=True) or {}
    st = app_state.get_state()
    end = app_state.dataset(st)["tables"]["event"][0]["history_end"][:10]
    dash, _, _ = app_state.dashboard(b.get("as_of") or end, st)
    return jsonify(scenario(dash, allocations=b.get("allocations"), budget=b.get("budget"),
                            levers=b.get("levers"), optimise_mix=bool(b.get("optimise"))))


@app.post("/api/chat")
def chat():
    b = request.get_json(force=True) or {}
    st = app_state.get_state()
    as_of = b.get("as_of") or st["settings"].get("default_as_of")
    return jsonify(agent.chat(b.get("history") or [], as_of, b.get("provider")))
