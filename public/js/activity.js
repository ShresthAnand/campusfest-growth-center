import { html } from "../vendor/htm-preact.mjs";
import { useStore } from "./store.js";
import { Card } from "./ui.js";

export function Activity() {
  const { data } = useStore();
  return html`<div class="page-head"><div><h1>Activity</h1><p class="muted">Every saved change, newest first. Changes made through the analyst are marked.</p></div></div>
  <${Card}>${data.log.length ? html`<table class="tbl"><thead><tr><th>When</th><th>Who</th><th>Change</th></tr></thead><tbody>
    ${data.log.map((l) => html`<tr><td class="nowrap">${l.at}</td><td>${l.actor}</td><td>${l.summary}</td></tr>`)}</tbody></table>`
    : html`<p class="muted">No changes yet. Edit a campaign, task or data row and it will appear here.</p>`}</${Card}>`;
}
