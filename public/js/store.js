// Tiny global store + API client. Every page reads from here; every write
// goes through mutate(), which re-fetches the dashboard so analytics update.
import { useLayoutEffect, useState } from "../vendor/htm-preact.mjs";

const listeners = new Set();
export const S = { config: null, asOf: null, data: null, loading: false, error: null, toast: null };

export function set(patch) {
  Object.assign(S, patch);
  listeners.forEach((fn) => fn());
}

export function useStore() {
  const [, tick] = useState(0);
  useLayoutEffect(() => {
    const fn = () => tick((n) => n + 1);
    listeners.add(fn);
    return () => listeners.delete(fn);
  }, []);
  return S;
}

export async function api(path, body) {
  const res = await fetch("/api/" + path, body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  const json = await res.json().catch(() => ({ ok: false, error: `HTTP ${res.status}` }));
  if (!res.ok || json.ok === false) throw new Error(json.error || `HTTP ${res.status}`);
  return json;
}

export async function refresh() {
  set({ loading: true });
  try {
    const data = await api(`dashboard?as_of=${encodeURIComponent(S.asOf)}`);
    set({ data, loading: false, error: null });
  } catch (e) {
    set({ loading: false, error: e.message });
  }
}

export function toast(msg, kind = "ok") {
  set({ toast: { msg, kind, id: Date.now() } });
  setTimeout(() => S.toast && Date.now() - S.toast.id > 3500 && set({ toast: null }), 3600);
}

export async function mutate(op, payload, quiet) {
  try {
    const r = await api("mutate", { op, payload });
    if (!quiet) toast(r.summary || "Saved");
    await refresh();
    return r;
  } catch (e) {
    toast(e.message, "err");
    throw e;
  }
}

export async function boot() {
  const config = await api("config");
  let asOf = config.default_as_of || config.history_end;
  try { asOf = localStorage.getItem("gc_asof") || asOf; } catch (e) { /* storage blocked */ }
  set({ config, asOf });
  await refresh();
}

export function setAsOf(asOf) {
  try { localStorage.setItem("gc_asof", asOf); } catch (e) { /* ignore */ }
  set({ asOf });
  refresh();
}
