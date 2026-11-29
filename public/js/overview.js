import { html } from "../vendor/htm-preact.mjs";
import { useStore } from "./store.js";
import { Kpi, Chart, Card, Badge, baseOptions, num, inr, pct, lakh, SERIES, INK, STATUS } from "./ui.js";

export function Overview() {
  const { data } = useStore();
  const D = data.dash, t = D.totals, tg = D.targets, pr = D.projection, r = D.rates;
  const pre = D.phase === "pre";
  const phaseLabel = pre ? `${D.days_to_event} days to the festival` : D.phase === "during" ? "Festival in progress" : "Festival over: final results";

  const funnel = [
    ["Identified", t.identified], ["Started registration", t.reg_started], ["Registered", t.registered],
    ["Confirmed", t.confirmed], ...(pre ? [] : [["Attended (registered)", t.visitors_registered]]),
  ];
  const funnelCfg = {
    type: "bar",
    data: { labels: funnel.map((f) => f[0]), datasets: [{ label: "People", data: funnel.map((f) => f[1]), backgroundColor: SERIES[0], borderRadius: 4, barThickness: 22 }] },
    options: baseOptions({ indexAxis: "y", plugins: { legend: { display: false }, tooltip: { callbacks: { label: (c) => ` ${num(c.raw)} people (${pct(c.raw / funnel[0][1])} of identified)` } } },
      scales: { x: { grid: { color: INK.grid }, ticks: { color: INK.muted } }, y: { grid: { display: false }, ticks: { color: INK.secondary } } } }),
  };
  const daily = D.daily;
  const cumCfg = {
    type: "line",
    data: { labels: daily.map((x) => x.date.slice(5)), datasets: [
      { label: "Registered (cumulative)", data: daily.map((x) => x.cum_registered), borderColor: SERIES[0], backgroundColor: SERIES[0], borderWidth: 2, pointRadius: 0, tension: 0.2 },
      { label: "Identified (cumulative)", data: daily.map((x) => x.cum_identified), borderColor: SERIES[1], backgroundColor: SERIES[1], borderWidth: 2, pointRadius: 0, tension: 0.2 },
      { label: `Registration goal (${tg.version})`, data: daily.map(() => tg.registered), borderColor: INK.muted, borderDash: [6, 4], borderWidth: 1.5, pointRadius: 0 },
    ] },
    options: baseOptions({ scales: { x: { grid: { display: false }, ticks: { color: INK.muted, maxTicksLimit: 10 } }, y: { grid: { color: INK.grid }, ticks: { color: INK.muted }, beginAtZero: true } } }),
  };
  const wk = D.weekly;
  const spendCfg = {
    type: "bar",
    data: { labels: wk.map((w) => w.week.slice(5)), datasets: [{ label: "Registrations per week", data: wk.map((w) => w.registered), backgroundColor: SERIES[0], borderRadius: 4 }] },
    options: baseOptions({ plugins: { legend: { display: false }, tooltip: { callbacks: { afterLabel: (c) => `Spend that week: ${inr(wk[c.dataIndex].spend)}` } } } }),
  };
  const dg = D.diagnosis;
  const bn = dg.bottleneck;
  return html`
  <div class="page-head"><div><h1>Overview</h1><p class="muted">${D.event.name} · ${phaseLabel} · targets: ${tg.version} (from ${tg.effective_at.slice(0, 10)})</p></div></div>
  <div class="kpis">
    <${Kpi} label="Identified people" value=${num(t.identified)} ratio=${t.identified / tg.identified} sub=${`Goal ${num(tg.identified)} · ${pct(t.identified / tg.identified, 0)}`} />
    <${Kpi} label="Registered" value=${num(t.registered)} ratio=${t.registered / tg.registered} sub=${`Goal ${num(tg.registered)}${pre ? ` · projected ${num(pr.registered)}` : ""}`} />
    <${Kpi} label="Confirmed" value=${num(t.confirmed)} sub=${`${pct(r.registered_to_confirmed)} of registrations`} />
    <${Kpi} label=${pre ? "Visitors (projected)" : "Verified visitors"} value=${num(pre ? pr.visitors : t.visitors)} ratio=${(pre ? pr.visitors : t.visitors) / tg.visitors}
      sub=${`Goal ${num(tg.visitors)}${pre ? " · model projection" : ` · ${t.walkins} walk-ins`}`} kind=${pre ? "proj" : ""} />
    <${Kpi} label="Spend" value=${lakh(t.marketing_spend_inr)} ratio=${t.marketing_spend_inr / tg.budget} sub=${`Budget ${lakh(tg.budget)}${pre ? ` · on pace for ${lakh(pr.spend)}` : ""}`} />
    <${Kpi} label=${pre ? "Cost per registration" : "Cost per visitor"} value=${inr(pre ? r.cost_per_registration : r.cost_per_visitor)} sub=${pre ? `Cost per confirmed ${inr(D.portfolio.cost_per_confirmed)}` : `Cost per registration ${inr(r.cost_per_registration)}`} />
  </div>
  ${pre && html`<p class="note"><b>Projection method.</b> ${pr.method} Run-rate alternative: ${num(pr.registered_runrate)} registrations.</p>`}
  <div class="grid2">
    <${Card} title="Funnel" sub=${`People at each stage, as of ${D.as_of}`}><${Chart} config=${funnelCfg} height=${230} label="Funnel bar chart" /></${Card}>
    <${Card} title="Alerts" sub="Rule-based, recomputed on every change">
      <ul class="alerts">${dg.alerts.length ? dg.alerts.map((a) => html`<li class=${"alert " + a.level}><span class="dot" style=${`background:${STATUS[a.level]}`}></span>
        <div><b>${a.title}</b> <span class="tag">${a.level}</span><div class="muted small">${a.detail}</div></div></li>`) : html`<li class="muted">No alerts.</li>`}</ul>
    </${Card}>
  </div>
  <div class="grid2">
    <${Card} title="Registrations vs goal" sub="Cumulative, by day"><${Chart} config=${cumCfg} height=${260} label="Cumulative registrations line chart" /></${Card}>
    <${Card} title="Weekly registrations" sub="Hover for that week's spend"><${Chart} config=${spendCfg} height=${260} label="Weekly registrations bar chart" /></${Card}>
  </div>
  <div class="grid2">
    <${Card} title="Biggest bottleneck" sub="Stage that loses the most people">
      ${bn ? html`<div class="big">${num(bn.lost)} <span class="muted">people lost at</span> ${bn.stage}</div>
        <p class="muted">${bn.meaning}</p>
        ${bn.worst_campaign && html`<p>Weakest: <b>${bn.worst_campaign.campaign}</b> (${pct(bn.worst_campaign.rate)}). Best: <b>${bn.best_campaign.campaign}</b> (${pct(bn.best_campaign.rate)}).</p>`}
        <table class="tbl"><thead><tr><th>Stage</th><th class="r">People lost</th></tr></thead><tbody>
          ${dg.stage_losses.map((s) => html`<tr><td>${s.stage}</td><td class="r">${num(s.lost)}</td></tr>`)}</tbody></table>` : html`<p class="muted">Not enough data.</p>`}
    </${Card}>
    <${Card} title="What changed this week" sub=${`Registrations: last 7 days ${num(dg.wow.last7)} vs previous 7 days ${num(dg.wow.prev7)}`}>
      <table class="tbl"><thead><tr><th>Campaign</th><th class="r">Prev 7d</th><th class="r">Last 7d</th><th class="r">Change</th></tr></thead><tbody>
        ${dg.drivers.map((x) => html`<tr><td>${x.campaign}</td><td class="r">${x.prev7}</td><td class="r">${x.last7}</td>
          <td class=${"r " + (x.delta < 0 ? "neg" : x.delta > 0 ? "pos" : "")}>${x.delta > 0 ? "+" : ""}${x.delta}</td></tr>`)}</tbody></table>
    </${Card}>
  </div>`;
}
