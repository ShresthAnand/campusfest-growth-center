-- Run once in the Supabase SQL editor. The app stores each state key as one JSON document.
create table if not exists public.app_state (
  key text primary key,
  value jsonb not null,
  updated_at timestamptz not null default now()
);
-- Only the server (service-role key) touches this table; keep RLS on with no public policies.
alter table public.app_state enable row level security;
