// Shared formatting helpers and small components (Chart, Badge, Modal, KPI tile).
import { html, useLayoutEffect, useRef } from "../vendor/htm-preact.mjs";

export const SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"];
export const STATUS = { scale: "#0ca30c", change: "#fab219", stop: "#d03b3b", ok: "#0ca30c", watch: "#fab219", risk: "#d03b3b" };
export const INK = { primary: "#1f1a24", secondary: "#55505c", muted: "#8a8590", grid: "#e1e0d9" };
export const OWNERS = ["Meera Iyer", "Arjun Verma", "Nisha Rao", "Dev Malhotra", "Kabir Shah", "Riya Kapoor"];

const inr0 = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });
export const num = (v) => (v === null || v === undefined || Number.isNaN(v) ? "–" : inr0.format(Math.round(v)));
export const inr = (v) => (v === null || v === undefined ? "–" : "₹" + inr0.format(Math.round(v)));
export const pct = (v, d = 1) => (v === null || v === undefined ? "–" : (v * 100).toFixed(d) + "%");
export const lakh = (v) => (v === null || v === undefined ? "–" : "₹" + (v / 100000).toFixed(2) + "L");

// colour follows the campaign, never its rank
const CAMP_ORDER = ["C01", "C02", "C03", "C04", "C05", "C06", "C07"];
export const campColor = (id) => SERIES[Math.max(0, CAMP_ORDER.indexOf(id)) % SERIES.length];

const ICON = { scale: "▲", change: "◆", stop: "■", ok: "●", watch: "◆", risk: "■", stopped: "■", "insufficient data": "○", "no data": "○" };
export function Badge({ action }) {
  const a = action || "no data";
  return html`<span class=${"badge b-" + a.replace(/\s/g, "-")}><span aria-hidden="true">${ICON[a] || "○"}</span> ${a}</span>`;
}

export function Kpi({ label, value, goal, ratio, sub, kind }) {
  const r = ratio ?? (goal ? null : null);
  return html`<div class=${"kpi " + (kind || "")}>
    <div class="kpi-label">${label}</div>
    <div class="kpi-value">${value}</div>
    ${r !== null && r !== undefined && html`<div class="bar" role="img" aria-label=${`${Math.round(r * 100)}% of goal`}>
      <div class="bar-fill" style=${`width:${Math.min(r, 1) * 100}%;background:${r >= 1 ? STATUS.ok : r >= 0.9 ? STATUS.watch : STATUS.risk}`}></div></div>`}
    ${sub && html`<div class="kpi-sub">${sub}</div>`}
  </div>`;
}

export function Chart({ config, height = 260, label }) {
  const ref = useRef(null);
  useLayoutEffect(() => {
    if (!window.Chart || !ref.current) return;
    const c = new window.Chart(ref.current, config);
    return () => c.destroy();
  }, [JSON.stringify(config.data), config.type]);
  return html`<div class="chart" style=${`height:${height}px`}><canvas ref=${ref} role="img" aria-label=${label || "chart"}></canvas></div>`;
}

export function baseOptions(extra = {}) {
  return {
    responsive: true, maintainAspectRatio: false, animation: false,
    interaction: { mode: "index", intersect: false },
    plugins: { legend: { labels: { color: INK.secondary, boxWidth: 12, font: { family: "DM Sans" } } },
               tooltip: { backgroundColor: "#1f1a24", padding: 10, titleFont: { family: "DM Sans" }, bodyFont: { family: "DM Sans" } } },
    scales: {
      x: { grid: { display: false }, ticks: { color: INK.muted, font: { family: "DM Sans" } }, border: { color: INK.grid } },
      y: { grid: { color: INK.grid }, ticks: { color: INK.muted, font: { family: "DM Sans" } }, border: { display: false }, beginAtZero: true },
    },
    ...extra,
  };
}

export function Modal({ title, onClose, children, wide }) {
  return html`<div class="modal-bg" onClick=${(e) => e.target === e.currentTarget && onClose()}>
    <div class=${"modal" + (wide ? " wide" : "")} role="dialog" aria-label=${title}>
      <div class="modal-head"><h3>${title}</h3><button class="icon-btn" onClick=${onClose} aria-label="Close">✕</button></div>
      <div class="modal-body">${children}</div>
    </div></div>`;
}

export function Card({ title, sub, children, actions, cls }) {
  return html`<section class=${"card " + (cls || "")}>
    ${(title || actions) && html`<div class="card-head"><div><h3>${title}</h3>${sub && html`<p class="muted">${sub}</p>`}</div>${actions}</div>`}
    ${children}</section>`;
}

// minimal, safe markdown for copilot answers: escape first, then format
export function md(text) {
  const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const inline = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/`([^`]+)`/g, "<code>$1</code>").replace(/(^|[\s(])\*(?!\s)(.+?)\*(?=[\s).,;:]|$)/g, "$1<i>$2</i>");
  const lines = (text || "").split("\n");
  let out = "", i = 0;
  while (i < lines.length) {
    const l = lines[i];
    if (/^\s*\|.*\|\s*$/.test(l) && i + 1 < lines.length && /^\s*\|[\s:|-]+\|\s*$/.test(lines[i + 1])) {
      const cells = (r) => r.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
      out += "<table class='md-table'><thead><tr>" + cells(l).map((c) => `<th>${inline(c)}</th>`).join("") + "</tr></thead><tbody>";
      i += 2;
      while (i < lines.length && /^\s*\|.*\|\s*$/.test(lines[i])) {
        out += "<tr>" + cells(lines[i]).map((c) => `<td>${inline(c)}</td>`).join("") + "</tr>"; i++;
      }
      out += "</tbody></table>"; continue;
    }
    if (/^\s*[-*] /.test(l)) {
      out += "<ul>";
      while (i < lines.length && /^\s*[-*] /.test(lines[i])) { out += `<li>${inline(lines[i].replace(/^\s*[-*] /, ""))}</li>`; i++; }
      out += "</ul>"; continue;
    }
    if (/^\s*\d+\. /.test(l)) {
      out += "<ol>";
      while (i < lines.length && /^\s*\d+\. /.test(lines[i])) { out += `<li>${inline(lines[i].replace(/^\s*\d+\. /, ""))}</li>`; i++; }
      out += "</ol>"; continue;
    }
    const h = l.match(/^(#{1,4})\s+(.*)/);
    if (h) { out += `<h4>${inline(h[2])}</h4>`; i++; continue; }
    out += l.trim() ? `<p>${inline(l)}</p>` : "";
    i++;
  }
  return out;
}
