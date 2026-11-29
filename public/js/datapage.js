import { html, useState, useLayoutEffect } from "../vendor/htm-preact.mjs";
import { useStore, api, mutate, toast } from "./store.js";
import { Card, Modal, num } from "./ui.js";

const ID = { targets: "effective_at", campaigns: "campaign_id", daily_marketing: "activity_id", people: "person_id", interactions: "interaction_id",
  registrations: "registration_id", registration_history: "history_id", check_ins: "event_id", event: null };
const NUMERIC = new Set(["impressions", "clicks", "reported_reach", "landing_page_sessions", "registration_starts", "marketing_spend_inr",
  "identified_external_people_goal", "registration_goal", "unique_external_visitors_goal", "marketing_budget_inr"]);

function parseCSV(text) {
  const rows = []; let row = [], cell = "", q = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (q) { if (ch === '"' && text[i + 1] === '"') { cell += '"'; i++; } else if (ch === '"') q = false; else cell += ch; }
    else if (ch === '"') q = true;
    else if (ch === ",") { row.push(cell); cell = ""; }
    else if (ch === "\n" || ch === "\r") { if (ch === "\r" && text[i + 1] === "\n") i++; row.push(cell); rows.push(row); row = []; cell = ""; }
    else cell += ch;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  const [hdr, ...body] = rows.filter((r) => r.some((c) => c.trim() !== ""));
  return body.map((r) => Object.fromEntries(hdr.map((h, i) => [h.trim(), NUMERIC.has(h.trim()) ? (r[i] === "" ? 0 : +r[i]) : (r[i] ?? "")])));
}

function RowEditor({ table, row, columns, onClose, onSaved }) {
  const [f, setF] = useState({ ...row });
  const save = async () => {
    const clean = Object.fromEntries(Object.entries(f).map(([k, v]) => [k, NUMERIC.has(k) ? +v : v]));
    await mutate("upsert_row", { table, row: clean }); onSaved(); onClose();
  };
  const del = async () => { if (confirm("Delete this row?")) { await mutate("delete_row", { table, id: row[ID[table]] }); onSaved(); onClose(); } };
  return html`<${Modal} title=${row[ID[table]] ? `Edit ${row[ID[table]]}` : `Add row to ${table}`} onClose=${onClose}>
    <div class="form">${columns.map((c) => html`<label>${c}<input value=${f[c] ?? ""} type=${NUMERIC.has(c) ? "number" : "text"}
      disabled=${c === ID[table] && row[ID[table]]} onInput=${(e) => setF({ ...f, [c]: e.target.value })} /></label>`)}</div>
    <p class="muted small">Dates as YYYY-MM-DD or YYYY-MM-DD HH:MM:SS (IST). Saving recalculates every view.</p>
    <div class="row-end">${row[ID[table]] && html`<button class="btn danger" onClick=${del}>Delete row</button>`}<span class="grow"></span>
      <button class="btn" onClick=${onClose}>Cancel</button><button class="btn primary" onClick=${save}>Save</button></div>
  </${Modal}>`;
}

export function DataPage() {
  const { config, data } = useStore();
  const [table, setTable] = useState("daily_marketing");
  const [q, setQ] = useState("");
  const [page, setPage] = useState(0);
  const [res, setRes] = useState(null);
  const [edit, setEdit] = useState(null);
  const load = async () => { try { setRes(await api(`table/${table}?limit=50&offset=${page * 50}&q=${encodeURIComponent(q)}`)); } catch (e) { toast(e.message, "err"); } };
  useLayoutEffect(() => { load(); }, [table, page, q, data]);
  const upload = async (e) => {
    const file = e.target.files[0]; if (!file) return;
    const rows = parseCSV(await file.text());
    if (!rows.length) return toast("No rows found in that CSV", "err");
    if (confirm(`Replace ${table} with ${rows.length} rows from ${file.name}?`)) await mutate("replace_table", { table, rows });
    e.target.value = "";
  };
  const dq = data.dash.data_quality;
  return html`
  <div class="page-head"><div><h1>Data</h1><p class="muted">The source records behind every number. Edit a row, add one, or replace a whole table with a CSV (export first, edit in Excel, re-upload). Original data stays available: reset any time.</p></div></div>
  <div class="filters">
    <label>Table <select value=${table} onChange=${(e) => { setTable(e.target.value); setPage(0); }}>${config.tables.map((t) => html`<option value=${t}>${t}</option>`)}</select></label>
    <input placeholder="Search rows…" value=${q} onInput=${(e) => { setQ(e.target.value); setPage(0); }} />
    ${ID[table] && html`<button class="btn" onClick=${() => setEdit({})}>Add row</button>`}
    <a class="btn" href=${`/api/export/${table}`}>Export CSV</a>
    <label class="btn">Replace from CSV<input type="file" accept=".csv" hidden onChange=${upload} /></label>
    ${res && res.source === "edited" && html`<button class="btn danger" onClick=${() => confirm(`Reset ${table} to the original data?`) && mutate("reset_table", { table })}>Reset table</button>`}
    <button class="btn danger" onClick=${() => confirm("Reset ALL data, tasks, bets and settings to the original state?") && mutate("reset_all", {})}>Reset everything</button>
  </div>
  ${res && html`<${Card} title=${`${table} · ${num(res.total)} rows`} sub=${`Source: ${res.source}. Import duplicates dropped: ${res.quality.duplicates_dropped}.`}>
    <div class="tbl-wrap"><table class="tbl clickable small">
      <thead><tr>${res.columns.map((c) => html`<th>${c}</th>`)}</tr></thead>
      <tbody>${res.rows.map((r) => html`<tr onClick=${() => ID[table] && setEdit(r)}>${res.columns.map((c) => html`<td>${String(r[c] ?? "")}</td>`)}</tr>`)}</tbody>
    </table></div>
    <div class="row-end"><button class="btn" disabled=${page === 0} onClick=${() => setPage(page - 1)}>Previous</button>
      <span class="muted small">Page ${page + 1} of ${Math.max(1, Math.ceil(res.total / 50))}</span>
      <button class="btn" disabled=${(page + 1) * 50 >= res.total} onClick=${() => setPage(page + 1)}>Next</button></div>
  </${Card}>`}
  <${Card} title="Data quality" sub="Cleaning applied before any metric">
    <table class="tbl small"><thead><tr><th>Table</th><th class="r">Rows in</th><th class="r">Duplicates dropped</th><th>Source</th></tr></thead>
      <tbody>${Object.entries(dq).map(([t, x]) => html`<tr><td>${t}</td><td class="r">${num(x.rows_in)}</td><td class="r">${x.duplicates_dropped}</td><td>${data.dash.data_source[t]}</td></tr>`)}</tbody></table>
    <p class="muted small">Rules: repeated stable IDs count once; only admitted + verified check-ins by external people count as visitors; status is the latest version on the selected date; reach and impressions are not unique people.</p>
  </${Card}>
  ${edit && res && html`<${RowEditor} table=${table} row=${edit} columns=${res.columns} onClose=${() => setEdit(null)} onSaved=${load} />`}`;
}
