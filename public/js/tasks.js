import { html, useState } from "../vendor/htm-preact.mjs";
import { useStore, mutate } from "./store.js";
import { Modal, OWNERS } from "./ui.js";

const COLS = [["todo", "To do"], ["in_progress", "In progress"], ["blocked", "Blocked"], ["done", "Done"]];

export function TaskForm({ task, onClose }) {
  const { data } = useStore();
  const [f, setF] = useState({ title: "", owner: OWNERS[0], due: "", status: "todo", priority: "medium", campaign_id: "", initiative_id: "", notes: "", ...task });
  const up = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const save = async () => { await mutate("upsert_task", f); onClose(); };
  const del = async () => { if (confirm(`Delete task ${f.id}?`)) { await mutate("delete_task", { id: f.id }); onClose(); } };
  return html`<${Modal} title=${f.id ? `Edit ${f.id}` : "New task"} onClose=${onClose}>
    <div class="form">
      <label class="full">Title<input value=${f.title} onInput=${up("title")} /></label>
      <label>Owner<select value=${f.owner} onChange=${up("owner")}>${[...new Set([f.owner, ...OWNERS])].filter(Boolean).map((o) => html`<option>${o}</option>`)}</select></label>
      <label>Due<input type="date" value=${f.due} onInput=${up("due")} /></label>
      <label>Status<select value=${f.status} onChange=${up("status")}>${COLS.map(([v, l]) => html`<option value=${v}>${l}</option>`)}</select></label>
      <label>Priority<select value=${f.priority} onChange=${up("priority")}>${["low", "medium", "high"].map((p) => html`<option>${p}</option>`)}</select></label>
      <label>Campaign<select value=${f.campaign_id} onChange=${up("campaign_id")}><option value="">–</option>
        ${data.dash.campaigns.map((c) => html`<option value=${c.campaign_id}>${c.campaign}</option>`)}</select></label>
      <label>Bet<select value=${f.initiative_id} onChange=${up("initiative_id")}><option value="">–</option>
        ${data.initiatives.map((i) => html`<option value=${i.id}>${i.rank}. ${i.name}</option>`)}</select></label>
      <label class="full">Notes / evidence<textarea rows="3" value=${f.notes || ""} onInput=${up("notes")}></textarea></label>
    </div>
    <div class="row-end">${f.id && html`<button class="btn danger" onClick=${del}>Delete</button>`}<span class="grow"></span>
      <button class="btn" onClick=${onClose}>Cancel</button><button class="btn primary" disabled=${!f.title} onClick=${save}>Save</button></div>
  </${Modal}>`;
}

export function Tasks() {
  const { data, asOf } = useStore();
  const [edit, setEdit] = useState(null);
  const [owner, setOwner] = useState("");
  const [overdue, setOverdue] = useState(false);
  const camp = Object.fromEntries(data.dash.campaigns.map((c) => [c.campaign_id, c.campaign]));
  const ini = Object.fromEntries(data.initiatives.map((i) => [i.id, i.name]));
  const isOver = (t) => t.status !== "done" && t.due && t.due < asOf;
  const tasks = data.tasks.filter((t) => (!owner || t.owner === owner) && (!overdue || isOver(t)));
  const move = (t, status) => mutate("upsert_task", { id: t.id, status }, true);
  return html`
  <div class="page-head"><div><h1>Tasks</h1><p class="muted">Owners, deadlines and action items. Overdue is measured against the selected date (${asOf}).</p></div>
    <button class="btn primary" onClick=${() => setEdit({})}>New task</button></div>
  <div class="filters">
    <label>Owner <select value=${owner} onChange=${(e) => setOwner(e.target.value)}><option value="">Everyone</option>${OWNERS.map((o) => html`<option>${o}</option>`)}</select></label>
    <label class="check"><input type="checkbox" checked=${overdue} onChange=${(e) => setOverdue(e.target.checked)} /> Overdue only (${data.tasks.filter(isOver).length})</label>
  </div>
  <div class="board">${COLS.map(([st, label]) => html`<div class="col"
      onDragOver=${(e) => e.preventDefault()} onDrop=${(e) => { const id = e.dataTransfer.getData("id"); const t = data.tasks.find((x) => x.id === id); t && t.status !== st && move(t, st); }}>
    <div class="col-head">${label} <span class="muted">${tasks.filter((t) => t.status === st).length}</span></div>
    ${tasks.filter((t) => t.status === st).map((t) => html`<div class=${"task " + (isOver(t) ? "overdue" : "")} draggable="true"
        onDragStart=${(e) => e.dataTransfer.setData("id", t.id)} onClick=${() => setEdit(t)} tabindex="0" onKeyDown=${(e) => e.key === "Enter" && setEdit(t)}>
      <div class="task-title">${t.title}</div>
      <div class="task-meta"><span>${t.owner || "Unassigned"}</span><span class=${isOver(t) ? "neg" : ""}>${t.due ? (isOver(t) ? "Overdue · " : "Due ") + t.due : "No date"}</span></div>
      <div class="task-tags">${t.priority === "high" && html`<span class="tag hi">high</span>`}${t.campaign_id && html`<span class="tag">${camp[t.campaign_id]}</span>`}
        ${t.initiative_id && html`<span class="tag">${ini[t.initiative_id]}</span>`}${(t.source || "").startsWith("copilot") && html`<span class="tag ai">from analyst</span>`}</div>
      <div class="task-move">${COLS.filter(([s]) => s !== st).map(([s, l]) => html`<button class="link" onClick=${(e) => { e.stopPropagation(); move(t, s); }}>→ ${l}</button>`)}</div>
    </div>`)}</div>`)}</div>
  ${edit && html`<${TaskForm} task=${edit} onClose=${() => setEdit(null)} />`}`;
}
