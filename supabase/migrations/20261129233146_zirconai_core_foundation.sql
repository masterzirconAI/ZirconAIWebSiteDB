-- ZirconAI Platform Foundation — initial multi-tenant core.
-- Apply only after confirming the target project and reviewing existing schema.
create extension if not exists pgcrypto;

create table if not exists public.organizations (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  slug text not null unique,
  status text not null default 'active' check (status in ('active','suspended','archived')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.organization_memberships (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  role text not null check (role in ('owner','pilot','admin','project_manager','tech_lead','developer','support','client_admin','client_user','observer')),
  created_at timestamptz not null default now(),
  unique (organization_id, user_id)
);
create index if not exists organization_memberships_user_idx on public.organization_memberships(user_id);
create index if not exists organization_memberships_org_idx on public.organization_memberships(organization_id);

create table if not exists public.projects (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete restrict,
  code text not null,
  name text not null,
  description text,
  lifecycle_stage text not null default 'discovery'
    check (lifecycle_stage in ('request','discovery','analysis','architecture','planning','development','testing','deployment','hypercare','maintenance','improvement','closed')),
  status text not null default 'active' check (status in ('draft','active','on_hold','completed','cancelled')),
  created_by uuid references auth.users(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (organization_id, code)
);
create index if not exists projects_org_stage_idx on public.projects(organization_id, lifecycle_stage);

create table if not exists public.applications (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete restrict,
  project_id uuid references public.projects(id) on delete set null,
  name text not null,
  ownership_type text not null check (ownership_type in ('zirconai_owned','client_built_by_zirconai','client_third_party','internal')),
  criticality text not null default 'medium' check (criticality in ('low','medium','high','critical')),
  status text not null default 'registered' check (status in ('registered','development','production','maintenance','retired')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists applications_org_idx on public.applications(organization_id);

create table if not exists public.monitoring_resources (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete restrict,
  application_id uuid references public.applications(id) on delete cascade,
  resource_type text not null check (resource_type in ('server','vm','container','database','api','application','network','other')),
  display_name text not null,
  external_ref text,
  environment text not null default 'production',
  enabled boolean not null default true,
  last_seen_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists monitoring_resources_org_idx on public.monitoring_resources(organization_id);

create table if not exists public.monitoring_events (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete restrict,
  resource_id uuid references public.monitoring_resources(id) on delete set null,
  event_type text not null,
  severity text not null check (severity in ('info','warning','error','critical')),
  title text not null,
  details jsonb not null default '{}'::jsonb,
  source text not null,
  occurred_at timestamptz not null,
  received_at timestamptz not null default now(),
  deduplication_key text
);
create index if not exists monitoring_events_org_time_idx on public.monitoring_events(organization_id, occurred_at desc);
create index if not exists monitoring_events_resource_time_idx on public.monitoring_events(resource_id, occurred_at desc);

create table if not exists public.alert_rules (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  name text not null,
  resource_type text,
  severity text not null default 'warning' check (severity in ('info','warning','error','critical')),
  condition jsonb not null,
  enabled boolean not null default true,
  created_at timestamptz not null default now()
);

create table if not exists public.incidents (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete restrict,
  application_id uuid references public.applications(id) on delete set null,
  monitoring_event_id uuid references public.monitoring_events(id) on delete set null,
  title text not null,
  severity text not null check (severity in ('low','medium','high','critical')),
  status text not null default 'open' check (status in ('open','investigating','mitigating','resolved','closed')),
  detected_at timestamptz not null default now(),
  resolved_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists incidents_org_status_idx on public.incidents(organization_id, status);

create table if not exists public.audit_logs (
  id bigint generated always as identity primary key,
  organization_id uuid references public.organizations(id) on delete set null,
  actor_user_id uuid references auth.users(id) on delete set null,
  action text not null,
  entity_type text not null,
  entity_id text,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index if not exists audit_logs_org_created_idx on public.audit_logs(organization_id, created_at desc);

alter table public.organizations enable row level security;
alter table public.organization_memberships enable row level security;
alter table public.projects enable row level security;
alter table public.applications enable row level security;
alter table public.monitoring_resources enable row level security;
alter table public.monitoring_events enable row level security;
alter table public.alert_rules enable row level security;
alter table public.incidents enable row level security;
alter table public.audit_logs enable row level security;

create policy "members_read_own_memberships" on public.organization_memberships
  for select to authenticated using (user_id = (select auth.uid()));

create policy "members_read_organizations" on public.organizations
  for select to authenticated using (
    exists (select 1 from public.organization_memberships m
      where m.organization_id = organizations.id and m.user_id = (select auth.uid()))
  );

create policy "members_read_projects" on public.projects
  for select to authenticated using (
    exists (select 1 from public.organization_memberships m
      where m.organization_id = projects.organization_id and m.user_id = (select auth.uid()))
  );

create policy "members_read_applications" on public.applications
  for select to authenticated using (
    exists (select 1 from public.organization_memberships m
      where m.organization_id = applications.organization_id and m.user_id = (select auth.uid()))
  );

create policy "members_read_monitoring_resources" on public.monitoring_resources
  for select to authenticated using (
    exists (select 1 from public.organization_memberships m
      where m.organization_id = monitoring_resources.organization_id and m.user_id = (select auth.uid()))
  );

create policy "members_read_monitoring_events" on public.monitoring_events
  for select to authenticated using (
    exists (select 1 from public.organization_memberships m
      where m.organization_id = monitoring_events.organization_id and m.user_id = (select auth.uid()))
  );

create policy "members_read_alert_rules" on public.alert_rules
  for select to authenticated using (
    exists (select 1 from public.organization_memberships m
      where m.organization_id = alert_rules.organization_id and m.user_id = (select auth.uid()))
  );

create policy "members_read_incidents" on public.incidents
  for select to authenticated using (
    exists (select 1 from public.organization_memberships m
      where m.organization_id = incidents.organization_id and m.user_id = (select auth.uid()))
  );

create policy "members_read_audit_logs" on public.audit_logs
  for select to authenticated using (
    exists (select 1 from public.organization_memberships m
      where m.organization_id = audit_logs.organization_id and m.user_id = (select auth.uid())
        and m.role in ('owner','pilot','admin'))
  );

-- Explicit least-privilege grants: no anonymous access; authenticated is read-only.
revoke all on public.organizations, public.organization_memberships, public.projects,
  public.applications, public.monitoring_resources, public.monitoring_events,
  public.alert_rules, public.incidents, public.audit_logs from anon, authenticated;
grant select on public.organizations, public.organization_memberships, public.projects,
  public.applications, public.monitoring_resources, public.monitoring_events,
  public.alert_rules, public.incidents, public.audit_logs to authenticated;
