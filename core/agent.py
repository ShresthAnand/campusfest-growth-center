"""The Growth Analyst copilot: a tool-use loop over live app data.
Supports Claude (Anthropic SDK) and Gemini (REST), whichever key is set."""
import copy, json, os, time
import httpx
from .tools import SPECS, ToolContext

MAX_STEPS = 10

SYSTEM = """You are the Growth Analyst copilot inside the CampusFest Growth Center, the command center for the attendee-growth campaign (Challenge A: maximise verified attendance).

Ground rules
- Answer ONLY from tool results on the app's current data. Call tools before stating any number; never use outside knowledge about festivals or marketing benchmarks as if it were data.
- Use the calculate tool for any number you derive (ratios, differences, shares, projections) and show the formula briefly. Batch all expressions into ONE calculate call.
- Be efficient: the live snapshot in the user's message already has headline totals and per-campaign metrics for the selected date - use it instead of re-fetching. When you do need tools, request independent ones together in the same step.
- Default snapshot is the date the user selected in the app (given below). Respect it: nothing after that date exists yet. Say which date your numbers are "as of".
- Separate evidence from assumptions. Label clearly: "Data:" for measured facts, "Model/assumption:" for projections, priors and scenario outputs, "Unknown:" for what the data cannot show.
- If the data cannot answer (see get_data_dictionary: demographics, revenue, capacity, geography, causal impact, unique reach), say so plainly, explain what would be needed, and offer the closest answer the data does support. Never guess.
- If a question is ambiguous (which campaign, which date, which definition), state the interpretation you used.
- Attribution is recorded source, not causation; reach and impressions are not unique people.

Recommendations and execution
- When you recommend an action, tie it to numbers and to the scale/change/stop thresholds (get_plan, get_campaign_performance).
- To turn an insight into work, call propose_task / propose_task_update / propose_campaign_change. These only create a confirmation card; nothing changes until the user clicks Confirm. Say "I've proposed..., confirm it in the card" and never claim it is done.
- Owners on the team: Meera Iyer, Arjun Verma, Nisha Rao, Dev Malhotra, Kabir Shah, Riya Kapoor.

Style
- Lead with the answer in one or two sentences, then the supporting numbers (a compact markdown table if comparing 3+ items), then a short "Next step" when useful. Use ₹ and Indian digit grouping where natural. Be concise."""


def providers():
    out = []
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        out.append("claude")
    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        out.append("gemini")
    return out


def _context_note(as_of, phase, snapshot=""):
    return (f"[App context] Selected snapshot date: {as_of} (phase: {phase}). Dataset: CampusFest 2025 attendee data, plus any edits saved in the app.\n"
            f"[Live snapshot from the app, computed just now - you may cite it directly; call tools for anything else]\n{snapshot}")


def gemini_models():
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        return []
    r = httpx.get("https://generativelanguage.googleapis.com/v1beta/models", params={"key": key, "pageSize": 200}, timeout=20)
    return [m["name"].split("/", 1)[-1] for m in r.json().get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])]


def chat(history, as_of, provider=None):
    """history: [{'role': 'user'|'assistant', 'content': str}] ending with the user's question."""
    avail = providers()
    if not avail:
        return {"error": "No AI key configured. Set ANTHROPIC_API_KEY or GEMINI_API_KEY on the server."}
    provider = provider if provider in avail else avail[0]
    ctx = ToolContext(as_of)
    note = _context_note(ctx.dash()["as_of"], ctx.dash()["phase"], ctx.snapshot())
    msgs = [{"role": m["role"], "content": str(m["content"])[:8000]} for m in history[-20:] if m.get("content")]
    while msgs and msgs[0]["role"] != "user":
        msgs.pop(0)
    if not msgs:
        return {"error": "Empty question."}
    try:
        text = _claude(msgs, ctx, note) if provider == "claude" else _gemini(msgs, ctx, note)
    except Exception as e:
        return {"error": f"{provider} request failed: {e}", "trace": ctx.trace, "provider": provider}
    return {"text": text, "trace": ctx.trace, "proposals": ctx.proposals, "provider": provider}


# ------------------------------------------------------------------ Claude
def _claude(msgs, ctx, note):
    import anthropic
    client = anthropic.Anthropic()
    model = os.environ.get("CLAUDE_MODEL", "claude-opus-5-5")
    tools = [{"name": s["name"], "description": s["description"], "input_schema": s["input_schema"]} for s in SPECS]
    tools[-1]["cache_control"] = {"type": "ephemeral"}  # cache tools + system prefix across turns
    system = [{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}]
    messages = copy.deepcopy(msgs)
    messages[-1]["content"] = note + "\n\n" + messages[-1]["content"]
    for _ in range(MAX_STEPS):
        try:
            resp = client.beta.messages.create(
                model=model, max_tokens=16000, system=system, tools=tools, messages=messages,
                output_config={"effort": os.environ.get("CLAUDE_EFFORT", "medium")},
                betas=["server-side-fallback-2026-07-01"], fallbacks="default",
            )
        except anthropic.RateLimitError:
            return "The AI service is rate-limited right now. Please try again in a minute."
        except anthropic.AuthenticationError:
            return "The server's Anthropic API key was rejected. Check ANTHROPIC_API_KEY."
        except anthropic.APIStatusError as e:
            return f"Anthropic API error {e.status_code}: {e.message}"
        except anthropic.APIConnectionError:
            return "Could not reach the Anthropic API (network error)."
        if resp.stop_reason == "refusal":
            return "I can't help with that request."
        if resp.stop_reason == "pause_turn":
            messages.append({"role": "assistant", "content": resp.content})
            continue
        uses = [b for b in resp.content if b.type == "tool_use"]
        if not uses:
            return "".join(b.text for b in resp.content if b.type == "text").strip()
        if resp.stop_reason == "max_tokens":
            return "My answer was cut off. Please ask a narrower question."
        messages.append({"role": "assistant", "content": resp.content})
        messages.append({"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": b.id, "content": ctx.run(b.name, b.input)} for b in uses]})
    return "I hit my step limit before finishing. Try a narrower question."


# ------------------------------------------------------------------ Gemini
def _gemini_schema(s):
    if not isinstance(s, dict):
        return s
    out = {}
    for k, v in s.items():
        if k in ("additionalProperties",):
            continue
        if k == "properties":
            out[k] = {pk: (_gemini_schema(pv) if pv else {"type": "string", "description": "value (string or number)"})
                      for pk, pv in v.items()}
        elif isinstance(v, dict):
            out[k] = _gemini_schema(v)
        else:
            out[k] = v
    if out.get("type") == "object" and not out.get("properties"):
        out.pop("required", None)
    return out


_GEMINI_RESOLVED = {}
GEMINI_DEFAULT = "gemini-flash-latest"   # Google's rolling alias for the current Flash model
GEMINI_FALLBACKS = ["gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash", "gemini-2.5-flash"]


def _pick_gemini_model(key, exclude=()):
    """Next model to try: the known Flash fallbacks first, then the newest callable 'flash' model."""
    for m in GEMINI_FALLBACKS:
        if m not in exclude:
            return m
    try:
        r = httpx.get("https://generativelanguage.googleapis.com/v1beta/models", params={"key": key, "pageSize": 200}, timeout=20)
        models = [m for m in r.json().get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])]
    except Exception:
        return None
    names = [m["name"].split("/", 1)[-1] for m in models if m["name"].split("/", 1)[-1] not in exclude]
    flash = [n for n in names if "flash" in n and not any(x in n for x in ("lite", "image", "tts", "live", "audio", "exp", "preview", "thinking"))]
    import re
    def ver(n):
        m = re.search(r"gemini-(\d+(?:\.\d+)?)", n)
        return float(m.group(1)) if m else 0
    pool = flash or names
    return max(pool, key=lambda n: (ver(n), -len(n))) if pool else None


def _gemini(msgs, ctx, note):
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    model = os.environ.get("GEMINI_MODEL") or _GEMINI_RESOLVED.get("model") or GEMINI_DEFAULT
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    decls = [{"name": s["name"], "description": s["description"], "parameters": _gemini_schema(s["input_schema"])}
             for s in SPECS]
    for d in decls:
        if not d["parameters"].get("properties"):
            d.pop("parameters")
    contents = [{"role": "user" if m["role"] == "user" else "model", "parts": [{"text": m["content"]}]} for m in msgs]
    contents[-1]["parts"][0]["text"] = note + "\n\n" + contents[-1]["parts"][0]["text"]
    busy_retries, tried = 0, {model}
    for _ in range(MAX_STEPS + 4):
        try:
            gen = {"temperature": 0.2}
            if not _GEMINI_RESOLVED.get("no_thinking_cfg"):
                gen["thinkingConfig"] = {"thinkingLevel": os.environ.get("GEMINI_THINKING", "low")}
            r = httpx.post(url, params={"key": key}, timeout=httpx.Timeout(40.0, connect=10.0), json={
                "systemInstruction": {"parts": [{"text": SYSTEM}]}, "contents": contents,
                "tools": [{"functionDeclarations": decls}], "generationConfig": gen})
            if r.status_code == 400 and "thinking" in r.text.lower() and "thinkingConfig" in gen:
                _GEMINI_RESOLVED["no_thinking_cfg"] = True   # model doesn't accept thinkingLevel: retry without
                continue
        except httpx.TimeoutException:
            r = httpx.Response(504, text="timeout")
        if r.status_code == 429 and "quota" in r.text.lower():
            return ("The Gemini API key has used up its quota, so I can't answer right now. "
                    "Free-tier quotas reset daily; or enable billing on the key, or add a Claude key on the server.")
        if r.status_code in (429, 500, 503, 504) and busy_retries < 3:
            # overloaded: back off, and after two misses switch to another available flash model
            busy_retries += 1
            if busy_retries >= 1:
                alt = _pick_gemini_model(key, exclude=tried)
                if alt:
                    tried.add(alt); model = alt
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            time.sleep(1.5 * busy_retries)
            continue
        if r.status_code == 404 and not _GEMINI_RESOLVED.get("tried"):
            # model retired or unavailable: ask the API which flash models exist and retry once
            _GEMINI_RESOLVED["tried"] = True
            alt = _pick_gemini_model(key)
            if alt and alt != model:
                _GEMINI_RESOLVED["model"] = alt
                model = alt
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
                continue
        if r.status_code == 429:
            return ("The Gemini API key has hit its rate limit or free-tier quota, so I can't answer right now. "
                    "Wait a minute and retry, or add billing / a Claude key on the server.")
        if r.status_code != 200:
            return f"Gemini API error {r.status_code} ({model}): {r.text[:300]}"
        cand = (r.json().get("candidates") or [{}])[0]
        parts = cand.get("content", {}).get("parts", [])
        calls = [p["functionCall"] for p in parts if "functionCall" in p]
        if not calls:
            return "".join(p.get("text", "") for p in parts).strip() or "(no answer)"
        contents.append({"role": "model", "parts": parts})
        contents.append({"role": "user", "parts": [
            {"functionResponse": {"name": c["name"], "response": {"result": ctx.run(c["name"], c.get("args", {}))}}}
            for c in calls]})
    return "I hit my step limit before finishing. Try a narrower question."
