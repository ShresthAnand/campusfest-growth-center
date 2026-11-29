import { html, render, useState, useLayoutEffect } from "../vendor/htm-preact.mjs";
import { useStore, boot, setAsOf, set } from "./store.js";
import { Overview } from "./overview.js";
import { Campaigns } from "./campaigns.js";
import { Plan } from "./plan.js";
import { Tasks } from "./tasks.js";
import { DataPage } from "./datapage.js";
import { Activity } from "./activity.js";
import { Copilot } from "./copilot.js";

const PAGES = [
  ["overview", "Overview", Overview], ["campaigns", "Campaigns", Campaigns], ["plan", "Plan & bets", Plan],
  ["tasks", "Tasks", Tasks], ["data", "Data", DataPage], ["activity", "Activity", Activity],
];

function useHash() {
  const [h, setH] = useState(location.hash.slice(1) || "overview");
  useLayoutEffect(() => {
    const fn = () => setH(location.hash.slice(1) || "overview");
    addEventListener("hashchange", fn);
    return () => removeEventListener("hashchange", fn);
  }, []);
  return h;
}

function DateBar() {
  const s = useStore();
  const c = s.config;
  const days = Math.round((new Date(c.history_end) - new Date(c.history_start)) / 864e5);
  const idx = Math.round((new Date(s.asOf) - new Date(c.history_start)) / 864e5);
  const [draft, setDraft] = useState(idx);
  useLayoutEffect(() => setDraft(idx), [idx]);
  const toDate = (n) => new Date(new Date(c.history_start).getTime() + n * 864e5).toISOString().slice(0, 10);
  const eventIdx = Math.round((new Date(c.event_start.slice(0, 10)) - new Date(c.history_start)) / 864e5);
  return html`<div class="datebar">
    <label class="muted" for="asof">Data as of</label>
    <input id="asof" type="date" min=${c.history_start} max=${c.history_end} value=${s.asOf}
      onChange=${(e) => e.target.value && setAsOf(e.target.value)} />
    <div class="slider-wrap">
      <input type="range" min="0" max=${days} value=${draft} aria-label="Snapshot date"
        onInput=${(e) => setDraft(+e.target.value)} onChange=${(e) => setAsOf(toDate(+e.target.value))} />
      <div class="slider-mark" style=${`left:${(eventIdx / days) * 100}%`} title="Festival">🎪</div>
    </div>
    <span class="muted small">${draft !== idx ? toDate(draft) : ""}</span>
  </div>`;
}

function Shell() {
  const s = useStore();
  const page = useHash();
  const [chat, setChat] = useState(() => { try { return localStorage.getItem("gc_chat_open") !== "0"; } catch (e) { return true; } });
  const toggle = () => { setChat(!chat); try { localStorage.setItem("gc_chat_open", chat ? "0" : "1"); } catch (e) {} };
  if (s.error && !s.data) return html`<div class="boot err">Could not load data: ${s.error}</div>`;
  if (!s.config || !s.data) return html`<div class="boot">Loading Growth Center…</div>`;
  const P = (PAGES.find((p) => p[0] === page) || PAGES[0])[2];
  const st = s.config.storage;
  return html`<div class=${"shell" + (chat ? " with-chat" : "")}>
    <nav class="side">
      <div class="brand"><span class="logo">CF</span><div><b>Growth Center</b><div class="muted small">CampusFest · Attendee growth</div></div></div>
      ${PAGES.map(([id, label]) => html`<a href=${"#" + id} class=${page === id ? "on" : ""}>${label}</a>`)}
      <div class="side-foot small">
        <div class=${"store-badge " + st}>${st === "supabase" ? "● Saved to database" : st === "file" ? "● Saved locally" : "● Temporary storage"}</div>
        ${st === "ephemeral" && html`<div class="muted">Changes may reset: no database configured.</div>`}
      </div>
    </nav>
    <main>
      <header class="top"><${DateBar} />
        <button class="btn primary" onClick=${toggle}>${chat ? "Hide analyst" : "Ask the analyst"}</button></header>
      ${s.loading && html`<div class="loading-line"></div>`}
      <div class="page"><${P} /></div>
    </main>
    ${chat && html`<${Copilot} onClose=${toggle} />`}
    ${s.toast && html`<div class=${"toast " + s.toast.kind} onClick=${() => set({ toast: null })}>${s.toast.msg}</div>`}
  </div>`;
}

render(html`<${Shell} />`, document.getElementById("app"));
boot().catch((e) => set({ error: e.message }));
