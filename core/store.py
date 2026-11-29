"""Key-value persistence.

Backends, picked from the environment:
  * Supabase (SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY): table app_state(key, value jsonb, updated_at)
  * local file (.data/state.json) for local development
  * /tmp file on serverless hosts without Supabase (ephemeral - the UI warns)
"""
import json, os, threading
import httpx

KEYS = ["tables", "campaign_meta", "tasks", "initiatives", "settings", "log"]
_lock = threading.Lock()


def backend():
    if os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_SERVICE_ROLE_KEY"):
        return "supabase"
    if os.environ.get("VERCEL"):
        return "ephemeral"
    return "file"


def _file_path():
    if backend() == "ephemeral":
        return "/tmp/growth_center_state.json"
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(os.path.join(root, ".data"), exist_ok=True)
    return os.path.join(root, ".data", "state.json")


def _sb():
    base = os.environ["SUPABASE_URL"].strip().rstrip("/")
    if base.endswith("/rest/v1"):  # accept the "API URL" form as well as the project URL
        base = base[: -len("/rest/v1")]
    url = base + "/rest/v1/app_state"
    key = os.environ["SUPABASE_SERVICE_ROLE_KEY"].strip()
    headers = {"apikey": key, "Content-Type": "application/json"}
    # Legacy service_role keys are JWTs and also go in Authorization. New-style
    # secret keys (sb_secret_...) are not JWTs: sending them as Bearer gives 401.
    if not key.startswith("sb_"):
        headers["Authorization"] = f"Bearer {key}"
    return url, headers


def _check(r):
    if r.status_code < 300:
        return
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    kind = ("new secret key (sb_secret_)" if key.startswith("sb_secret_") else
            "publishable key (sb_publishable_) - use the SECRET key instead" if key.startswith("sb_publishable_") else
            "legacy JWT key" if key.startswith("eyJ") else "unrecognised key format")
    raise RuntimeError(f"Supabase {r.status_code}: {r.text[:200]} | key type: {kind}, length {len(key)}. "
                       "Check SUPABASE_SERVICE_ROLE_KEY in Vercel and redeploy.")


def load_all():
    if backend() == "supabase":
        url, h = _sb()
        r = httpx.get(url, params={"select": "key,value"}, headers=h, timeout=15)
        _check(r)
        return {row["key"]: row["value"] for row in r.json()}
    p = _file_path()
    if not os.path.exists(p):
        return {}
    with open(p) as fh:
        return json.load(fh)


def save(updates):
    """updates: {key: value or None}. None deletes the key (back to default)."""
    if backend() == "supabase":
        url, h = _sb()
        dels = [k for k, v in updates.items() if v is None]
        ups = [{"key": k, "value": v} for k, v in updates.items() if v is not None]
        if ups:
            r = httpx.post(url, json=ups, headers={**h, "Prefer": "resolution=merge-duplicates"}, timeout=30)
            _check(r)
        for k in dels:
            _check(httpx.delete(url, params={"key": f"eq.{k}"}, headers=h, timeout=15))
        return
    with _lock:
        cur = load_all()
        for k, v in updates.items():
            if v is None:
                cur.pop(k, None)
            else:
                cur[k] = v
        tmp = _file_path() + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(cur, fh)
        os.replace(tmp, _file_path())
