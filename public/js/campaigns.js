import { html, useState } from "../vendor/htm-preact.mjs";
import { useStore, mutate } from "./store.js";
import { Chart, Card, Badge, Modal, baseOptions, num, inr, pct, campColor, INK, OWNERS } from "./ui.js";

function EditCampaign({ c, onClose }) {
  const [f, setF] = useState({ status: c.status, budget_inr: c.budget ?? "", owner_name: c.owner, notes: c.notes || "" });
  const save = async () => {
    await mutate("update_campaign", { campaign_id: c.campaign_id, ...f, budget_inr: f.budget_inr === "" ? null : +f.budget_inr });
    onClose();
  };
  return html`<${Modal} title=${"Edit " + c.campaign} onClose=${onClose}>
    <div class="form">
      <label>Status<select value=${f.status} onChange=${(e) => setF({ ...f, status: e.target.value })}>
        ${["active", "paused", "stopped"].map((s) => html`<option value=${s}>${s}</option>`)}</select></label>
      <label>Budget (₹)<input type="number" min="0" step="1000" value=${f.budget_inr} onInput=${(e) => setF({ ...f, budget_inr: e.target.value })} /></label>
      <label>Owner<select value=${f.owner_name} onChange=${(e) => setF({ ...f, owner_name: e.target.value })}>
        ${[...new Set([f.owner_name, ...OWNERS])].map((o) => html`<option value=${o}>${o}</option>`)}</select></label>
      <label class="full">Notes<textarea rows="3" value=${f.notes} onInput=${(e) => setF({ ...f, notes: e.target.value })}></textarea></label>
    </div>
    <p class="muted small">Recommendation now: <${Badge} action=${c.recommendation.action} /> ${c.recommendation.why}</p>
    <div class="row-end"><button class="btn" onClick=${onClose}>Cancel</button><button class="btn primary" onClick=${save}>Save</button></div>
  </${Modal}>`;
}

export function Campaigns() {
  const { data } = useStore();
  const D = data.dash;
  const pre = D.phase === "pre";
  const [edit, setEdit] = useState(null);
  const camps = D.campaigns;
  const metric = pre ? "cost_per_confirmed" : "cost_per_visitor";
  const sorted = [...camps].filter((c) => c[metric]).sort((a, b) => a[metric] - b[metric]);
  const costCfg = {
    type: "bar",
    data: { labels: sorted.map((c) => c.campaign), datasets: [{ label: pre ? "₹ per confirmed registration" : "₹ per verified visitor",
      data: sorted.map((c) => Math.round(c[metric])), backgroundColor: sorted.map((c) => campColor(c.campaign_id)), borderRadius: 4, barThickness: 20 }] },
    options: baseOptions({ indexAxis: "y", plugins: { legend: { display: false }, tooltip: { callbacks: { label: (x) => ` ₹${num(x.raw)}` } } },
      scales: { x: { grid: { color: INK.grid }, ticks: { color: INK.muted } }, y: { grid: { display: false }, ticks: { color: INK.secondary } } } }),
  };
  const wk = D.weekly;
  const stackCfg = {
    type: "bar",
    data: { labels: wk.map((w) => w.week.slice(5)), datasets: camps.map((c) => ({ label: c.campaign, data: wk.map((w) => w.by_campaign[c.campaign] || 0),
      backgroundColor: campColor(c.campaign_id), borderColor: "#fcfcfb", borderWidth: { top: 2 }, borderSkipped: false })) },
    options: baseOptions({ scales: { x: { stacked: true, grid: { display: false }, ticks: { color: INK.muted } }, y: { stacked: true, grid: { color: INK.grid }, ticks: { color: INK.muted } } } }),
  };
  const th = data.thresholds;
  return html`
  <div class="page-head"><div><h1>Campaigns</h1>
    <p class="muted">Recommendations use ${pre ? `cost per confirmed registration vs the portfolio (scale ≤ ${th.pre_scale_ratio}×, stop ≥ ${th.pre_stop_ratio}×)` : `cost per verified visitor (scale ≤ ₹${th.post_scale_cpv}, stop ≥ ₹${th.post_stop_cpv})`}, plus opt-out and confirmation guards. Thresholds are editable under Plan & bets.</p></div></div>
  <${Card} title="Campaign performance" sub=${`As of ${D.as_of}. Click a row to change status, budget or owner.`}>
    <div class="tbl-wrap"><table class="tbl clickable">
      <thead><tr><th>Campaign</th><th>Owner</th><th>Status</th><th class="r">Spend</th><th class="r">Budget</th><th class="r">Identified</th><th class="r">Registered</th>
        <th class="r">Confirmed</th>${!pre && html`<th class="r">Visitors</th>`}<th class="r">Ident→Reg</th><th class="r">Reg→Conf</th>${!pre && html`<th class="r">Conf→Visit</th>`}
        <th class="r">₹/reg</th><th class="r">${pre ? "₹/confirmed" : "₹/visitor"}</th><th class="r">Opt-outs</th><th>Recommendation</th></tr></thead>
      <tbody>${camps.map((c) => html`<tr onClick=${() => setEdit(c)} tabindex="0" onKeyDown=${(e) => e.key === "Enter" && setEdit(c)}>
        <td><span class="swatch" style=${`background:${campColor(c.campaign_id)}`}></span>${c.campaign}</td><td>${c.owner}</td><td><span class=${"pill " + c.status}>${c.status}</span></td>
        <td class="r">${inr(c.spend)}</td><td class=${"r" + (c.budget && c.spend > c.budget ? " neg" : "")}>${c.budget ? inr(c.budget) : "–"}</td>
        <td class="r">${num(c.identified)}</td><td class="r">${num(c.registered)}</td><td class="r">${num(c.confirmed)}</td>${!pre && html`<td class="r">${num(c.visitors)}</td>`}
        <td class="r">${pct(c.ident_to_reg)}</td><td class="r">${pct(c.reg_to_conf)}</td>${!pre && html`<td class="r">${pct(c.conf_to_visit)}</td>`}
        <td class="r">${inr(c.cost_per_reg)}</td><td class="r"><b>${inr(c[metric])}</b></td><td class="r">${c.opt_outs}</td>
        <td title=${c.recommendation.why}><${Badge} action=${c.recommendation.action} /></td></tr>`)}</tbody>
    </table></div>
    <details class="why"><summary>Why each recommendation?</summary><ul>${camps.map((c) => html`<li><b>${c.campaign}:</b> ${c.recommendation.why} <span class="muted">(${c.recommendation.evidence})</span></li>`)}</ul></details>
  </${Card}>
  <div class="grid2">
    <${Card} title=${pre ? "Cost per confirmed registration" : "Cost per verified visitor"} sub="Lower is better, sorted cheapest first"><${Chart} config=${costCfg} height=${260} label="Cost by campaign" /></${Card}>
    <${Card} title="Weekly registrations by campaign" sub="Stacked"><${Chart} config=${stackCfg} height=${260} label="Weekly registrations stacked by campaign" /></${Card}>
  </div>
  ${edit && html`<${EditCampaign} c=${edit} onClose=${() => setEdit(null)} />`}`;
}
