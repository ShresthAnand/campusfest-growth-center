"""Local dev server: API + static frontend on http://localhost:5050
Loads .env if present (ANTHROPIC_API_KEY / GEMINI_API_KEY / SUPABASE_*)."""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

env = os.path.join(ROOT, ".env")
if os.path.exists(env):
    for line in open(env):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

from flask import send_from_directory  # noqa: E402
from api.index import app  # noqa: E402

PUBLIC = os.path.join(ROOT, "public")


@app.get("/")
def index():
    return send_from_directory(PUBLIC, "index.html")


@app.get("/<path:p>")
def static_files(p):
    return send_from_directory(PUBLIC, p)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5050)), debug=False)
