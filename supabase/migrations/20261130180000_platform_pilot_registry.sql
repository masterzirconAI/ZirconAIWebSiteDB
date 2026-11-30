-- Separate platform-level Pilot registry.
-- This migration is intentionally not applied automatically.
-- A Pilot is a platform operator, not an organization membership role.
create table if not exists public.platform_pilots (
  user_id uuid primary key references auth.users(id) on delete restrict,
  enabled boolean not null default true,
  created_at timestamptz not null default now(),
  created_by uuid references auth.users(id) on delete set null,
  notes text
);

alter table public.platform_pilots enable row level security;

-- No client-facing policies and no grants: only trusted backend service access.
revoke all on public.platform_pilots from anon, authenticated;
