import { html, useState, useEffect, useRef } from "../vendor/htm-preact.mjs";
import { useStore, api, refresh, toast } from "./store.js";
import { md } from "./ui.js";

const SUGGEST = [
  "Which campaigns should we scale, change or stop, and why?",
  "Where is the biggest bottleneck in the funnel right now?",
  "Are we on track to hit the visitor target?",
  "Why did registrations change this week?",
  "If we move ₹40k from Paid Social to Student Referrals, what happens?",
  "Which college do most of our attendees come from?",
];
const KEY = "gc_chat_v1";

function Proposal({ p, onDone }) {
  const [state, setState] = useState(p.state || "pending");
  const go = async () => {
    try { const r = await api("confirm", { proposal: p }); setState("done"); toast(r.summary); onDone(p.id, "done", r.summary); refresh(); }
    catch (e) { toast(e.message, "err"); }
  };
  const fields = Object.entries(p.payload).filter(([k, v]) => v !== "" && v !== null && k !== "notes");
  return html`<div class=${"proposal " + state}>
    <div class="small muted">Proposed action · ${p.kind}</div>
    <ul class="small">${fields.map(([k, v]) => html`<li><b>${k}</b>: ${String(v)}</li>`)}</ul>
    <div class="small muted">${p.rationale}</div>
    ${state === "pending" ? html`<div class="row-end"><button class="btn small" onClick=${() => { setState("dismissed"); onDone(p.id, "dismissed"); }}>Dismiss</button>
      <button class="btn small primary" onClick=${go}>Confirm</button></div>`
      : html`<div class="small"><b>${state === "done" ? "✓ Done" : "Dismissed"}</b></div>`}
  </div>`;
}

export function Copilot({ onClose }) {
  const { config, asOf } = useStore();
  const [msgs, setMsgs] = useState(() => { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch (e) { return []; } });
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [provider, setProvider] = useState(config.providers[0]);
  const end = useRef(null);
  useEffect(() => { try { localStorage.setItem(KEY, JSON.stringify(msgs.slice(-40))); } catch (e) {} end.current?.scrollIntoView({ block: "end" }); }, [msgs, busy]);

  const send = async (text) => {
    const q = (text ?? input).trim();
    if (!q || busy) return;
    const next = [...msgs, { role: "user", content: q, as_of: asOf }];
    setMsgs(next); setInput(""); setBusy(true);
    try {
      const history = next.filter((m) => m.role === "user" || m.role === "assistant").map((m) => ({
        role: m.role, content: m.content + (m.actions ? `\n[Actions: ${m.actions.join("; ")}]` : "") }));
      const r = await api("chat", { history, as_of: asOf, provider });
      setMsgs([...next, r.error ? { role: "assistant", content: "⚠️ " + r.error, error: true }
        : { role: "assistant", content: r.text, trace: r.trace, proposals: r.proposals, provider: r.provider }]);
    } catch (e) {
      setMsgs([...next, { role: "assistant", content: "⚠️ " + e.message, error: true }]);
    }
    setBusy(false);
  };
  const markProposal = (idx) => (pid, state, summary) => setMsgs((ms) => ms.map((m, i) => i !== idx ? m : {
    ...m, proposals: m.proposals.map((p) => (p.id === pid ? { ...p, state } : p)),
    actions: [...(m.actions || []), `${pid} ${state}${summary ? ": " + summary : ""}`] }));

  return html`<aside class="copilot" aria-label="AI growth analyst">
    <div class="cp-head"><div><b>Growth analyst</b><div class="muted small">Answers from live app data · as of ${asOf}</div></div>
      <div class="inline">${config.providers.length > 1 && html`<select value=${provider} onChange=${(e) => setProvider(e.target.value)} aria-label="Model">
        ${config.providers.map((p) => html`<option value=${p}>${p === "claude" ? "Claude" : "Gemini"}</option>`)}</select>`}
        <button class="icon-btn" title="Clear chat" onClick=${() => setMsgs([])}>⟲</button><button class="icon-btn" onClick=${onClose} aria-label="Close">✕</button></div></div>
    <div class="cp-body">
      ${!config.providers.length && html`<div class="note">No AI key configured on the server. Add ANTHROPIC_API_KEY or GEMINI_API_KEY (see README) to enable the analyst.</div>`}
      ${!msgs.length && html`<div class="cp-empty"><p class="muted small">I read the same data as the dashboard, show which tools I used, and say when the data can't answer. I can also draft tasks and campaign changes for you to confirm.</p>
        ${SUGGEST.map((s) => html`<button class="chip" onClick=${() => send(s)}>${s}</button>`)}</div>`}
      ${msgs.map((m, idx) => html`<div class=${"msg " + m.role + (m.error ? " error" : "")}>
        ${m.role === "user" ? html`<div class="bubble">${m.content}</div>` : html`<div class="bubble" dangerouslySetInnerHTML=${{ __html: md(m.content) }}></div>`}
        ${m.trace && m.trace.length > 0 && html`<details class="trace"><summary>${m.trace.length} data lookups${m.provider ? ` · ${m.provider}` : ""}</summary>
          <ul>${m.trace.map((t) => html`<li><code>${t.tool}</code> ${Object.keys(t.args).length ? html`<span class="muted">${JSON.stringify(t.args).slice(0, 160)}</span>` : ""}${!t.ok ? " ⚠️" : ""}</li>`)}</ul></details>`}
        ${(m.proposals || []).map((p) => html`<${Proposal} p=${p} onDone=${markProposal(idx)} />`)}
      </div>`)}
      ${busy && html`<div class="msg assistant"><div class="bubble muted">Analysing the data…</div></div>`}
      <div ref=${end}></div>
    </div>
    <form class="cp-input" onSubmit=${(e) => { e.preventDefault(); send(); }}>
      <textarea rows="2" placeholder="Ask about performance, bottlenecks, budgets, tasks…" value=${input} disabled=${!config.providers.length}
        onInput=${(e) => setInput(e.target.value)} onKeyDown=${(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }}></textarea>
      <button class="btn primary" disabled=${busy || !input.trim()}>Send</button>
    </form>
  </aside>`;
}
