import { html, useState, useLayoutEffect } from "../vendor/htm-preact.mjs";
import { useStore, mutate, api, toast } from "./store.js";
import { Card, Badge, num, inr, pct, campColor } from "./ui.js";

const fmtKpi = (i, v) => (v === null || v === undefined ? "–" : i.direction === "lower" && v > 1 ? inr(v) : v <= 1.5 ? (i.kpi.key === "referral_k" ? v.toFixed(3) : pct(v)) : num(v));

function Initiative({ i, asOf }) {
  const [manual, setManual] = useState(i.manual_value ?? "");
  const makeTask = () => mutate("upsert_task", { title: `${i.name}: ${i.next_action}`, owner: i.owner, initiative_id: i.id,
    priority: i.status === "stop" ? "high" : "medium", due: asOf, notes: `KPI ${i.kpi_label} = ${fmtKpi(i, i.kpi_value)} → ${i.status}` });
  return html`<div class="bet">
    <div class="bet-top"><span class="rank">${i.rank}</span><div class="grow"><b>${i.name}</b><div class="muted small">${i.concept}</div></div><${Badge} action=${i.status} /></div>
    <div class="bet-kpi">
      <div><div class="muted small">${i.kpi_label}</div><div class="big">${fmtKpi(i, i.kpi_value)}</div></div>
      <div class="small">Scale ${i.direction === "higher" ? "≥" : "≤"} ${fmtKpi(i, i.scale)}<br/>Stop ${i.direction === "higher" ? "<" : "≥"} ${fmtKpi(i, i.stop)}</div>
      <div class="small">Owner ${i.owner}<br/>Budget ${inr(i.budget_inr)}</div>
    </div>
    ${i.kpi.type === "manual" && html`<div class="inline"><input type="number" step="0.01" min="0" max="1" placeholder="e.g. 0.72" value=${manual} onInput=${(e) => setManual(e.target.value)} />
      <button class="btn" onClick=${() => mutate("update_initiative", { id: i.id, manual_value: manual === "" ? null : +manual })}>Save value</button></div>`}
    <p class="small"><b>Next:</b> ${i.next_action}</p>
    <p class="muted small">${i.evidence}</p>
    <button class="btn small" onClick=${makeTask}>Create task from next action</button>
  </div>`;
}

function Planner() {
  const { data } = useStore();
  const camps = data.dash.campaigns;
  const [alloc, setAlloc] = useState(null);
  const [budget, setBudget] = useState(300000);
  const [lev, setLev] = useState({ reg: 0, show: 0 });
  const [res, setRes] = useState(null);
  const run = async (body) => {
    try { const r = await api("scenario", body); setRes(r); setAlloc(r.allocation); } catch (e) { toast(e.message, "err"); }
  };
  const levers = { reg_gap_close: lev.reg, show_gap_close: lev.show };
  useLayoutEffect(() => { run({ allocations: null, levers }); }, [data]);
  if (!res) return html`<p class="muted">Loading model…</p>`;
  const total = Object.values(alloc).reduce((a, b) => a + b, 0);
  return html`
    <div class="planner">
      <div class="planner-controls">
        ${res.rows.map((r) => html`<div class="slider-row">
          <span><span class="swatch" style=${`background:${campColor(r.campaign_id)}`}></span>${r.campaign}</span>
          <input type="range" min="0" max="150000" step="1000" value=${alloc[r.campaign_id]} aria-label=${r.campaign + " budget"}
            onInput=${(e) => setAlloc({ ...alloc, [r.campaign_id]: +e.target.value })} onChange=${() => run({ allocations: alloc, levers })} />
          <span class="r">${inr(alloc[r.campaign_id])}</span></div>`)}
        <div class="slider-row"><span>Close registration gap to best campaign</span>
          <input type="range" min="0" max="1" step="0.1" value=${lev.reg} onInput=${(e) => setLev({ ...lev, reg: +e.target.value })} onChange=${() => run({ allocations: alloc, levers: { ...levers } })} /><span class="r">${pct(lev.reg, 0)}</span></div>
        <div class="slider-row"><span>Close show-up gap to best campaign</span>
          <input type="range" min="0" max="1" step="0.1" value=${lev.show} onInput=${(e) => setLev({ ...lev, show: +e.target.value })} onChange=${() => run({ allocations: alloc, levers: { ...levers } })} /><span class="r">${pct(lev.show, 0)}</span></div>
        <div class="inline"><label class="small">Total budget ₹<input type="number" step="10000" value=${budget} onInput=${(e) => setBudget(+e.target.value)} /></label>
          <button class="btn primary" onClick=${() => run({ optimise: true, budget, levers })}>Optimise mix</button>
          <button class="btn" onClick=${() => run({ allocations: null, levers })}>Reset to actual</button></div>
      </div>
      <div class="planner-out">
        <div class="kpis small-kpis">
          <div class="kpi"><div class="kpi-label">Scenario spend</div><div class="kpi-value">${inr(total)}</div></div>
          <div class="kpi proj"><div class="kpi-label">Projected visitors</div><div class="kpi-value">${num(res.totals.visitors)}</div>
            <div class="kpi-sub">${res.delta_visitors >= 0 ? "+" : ""}${num(res.delta_visitors)} vs actual mix (${num(res.baseline_totals.visitors)})</div></div>
          <div class="kpi"><div class="kpi-label">₹ per visitor</div><div class="kpi-value">${inr(res.totals.cost_per_visitor)}</div></div>
        </div>
        <table class="tbl"><thead><tr><th>Campaign</th><th class="r">Spend</th><th class="r">Registered</th><th class="r">Visitors</th><th class="r">₹/visitor</th><th class="r">+visitors per extra ₹1k</th><th class="r">Pool used</th></tr></thead>
          <tbody>${res.rows.map((r) => html`<tr><td>${r.campaign}</td><td class="r">${inr(r.spend)}</td><td class="r">${num(r.registered)}</td><td class="r">${num(r.visitors)}</td>
            <td class="r">${inr(r.cost_per_visitor)}</td><td class="r">${r.marginal_visitors_per_1k}</td><td class="r">${pct(r.pool_used, 0)}</td></tr>`)}</tbody></table>
        <p class="muted small">Model, not data: each campaign follows a diminishing-returns curve fitted to its actual spend and results (calibrated on ${res.calibrated_on}). ${res.note} Equal "+visitors per ₹1k" across campaigns means the mix is balanced.</p>
      </div>
    </div>`;
}

function Thresholds() {
  const { data } = useStore();
  const [t, setT] = useState(data.thresholds);
  const F = (k, label, step = 1) => html`<label>${label}<input type="number" step=${step} value=${t[k]} onInput=${(e) => setT({ ...t, [k]: +e.target.value })} /></label>`;
  return html`<div class="form">
    ${F("post_scale_cpv", "After event: scale if ₹/visitor ≤")}${F("post_stop_cpv", "After event: stop if ₹/visitor ≥")}
    ${F("pre_scale_ratio", "Before event: scale if ₹/confirmed ≤ × portfolio", 0.05)}${F("pre_stop_ratio", "Before event: stop if ₹/confirmed ≥ × portfolio", 0.05)}
    ${F("max_optout_ratio", "Flag if opt-out rate > × portfolio", 0.1)}${F("min_registrations", "Min registrations before judging")}
    <div class="row-end full"><button class="btn primary" onClick=${() => mutate("update_settings", { thresholds: t })}>Save thresholds</button></div></div>`;
}

export function Plan() {
  const { data, asOf } = useStore();
  return html`
  <div class="page-head"><div><h1>Plan & bets</h1><p class="muted">The five ranked bets from the strategy, with live KPIs against their scale / change / stop lines, and a budget planner.</p></div></div>
  <${Card} title="The five bets" sub="Status recomputes from live data on every change">
    <div class="bets">${data.initiatives.map((i) => html`<${Initiative} i=${i} asOf=${asOf} />`)}</div></${Card}>
  <${Card} title="Budget planner" sub="Move budget between campaigns and see projected attendance"><${Planner} /></${Card}>
  <${Card} title="Decision thresholds" sub="Used by campaign recommendations and alerts"><${Thresholds} /></${Card}>`;
}
