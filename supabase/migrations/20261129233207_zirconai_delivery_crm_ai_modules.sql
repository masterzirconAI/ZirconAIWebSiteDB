-- Applied to Supabase project unygwjayhkutkuciethp as migration 20261129233207.
create table if not exists public.project_milestones (
 id uuid primary key default gen_random_uuid(), organization_id uuid not null references public.organizations(id) on delete restrict,
 project_id uuid not null references public.projects(id) on delete cascade, name text not null, description text, due_date date,
 status text not null default 'planned' check (status in ('planned','in_progress','completed','blocked','cancelled')),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);
create table if not exists public.project_tasks (
 id uuid primary key default gen_random_uuid(), organization_id uuid not null references public.organizations(id) on delete restrict,
 project_id uuid not null references public.projects(id) on delete cascade, milestone_id uuid references public.project_milestones(id) on delete set null,
 title text not null, description text, status text not null default 'todo' check (status in ('todo','in_progress','blocked','done','cancelled')),
 priority text not null default 'medium' check (priority in ('low','medium','high','critical')),
 assigned_to uuid references auth.users(id) on delete set null, due_at timestamptz,
 created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);
create table if not exists public.project_deliverables (
 id uuid primary key default gen_random_uuid(), organization_id uuid not null references public.organizations(id) on delete restrict,
 project_id uuid not null references public.projects(id) on delete cascade, title text not null, deliverable_type text not null,
 status text not null default 'draft' check (status in ('draft','in_review','approved','rejected','published')),
 storage_path text, version text, approved_by uuid references auth.users(id) on delete set null, approved_at timestamptz,
 created_at timestamptz not null default now()
);
create table if not exists public.project_decisions (
 id uuid primary key default gen_random_uuid(), organization_id uuid not null references public.organizations(id) on delete restrict,
 project_id uuid not null references public.projects(id) on delete cascade, title text not null, decision text not null,
 rationale text, decided_by uuid references auth.users(id) on delete set null, decided_at timestamptz not null default now()
);
create table if not exists public.approval_requests (
 id uuid primary key default gen_random_uuid(), organization_id uuid not null references public.organizations(id) on delete restrict,
 project_id uuid references public.projects(id) on delete cascade, requested_by uuid references auth.users(id) on delete set null,
 approver_id uuid references auth.users(id) on delete set null, action_type text not null, payload jsonb not null default '{}'::jsonb,
 status text not null default 'pending' check (status in ('pending','approved','rejected','cancelled')),
 reason text, decided_at timestamptz, created_at timestamptz not null default now()
);
create table if not exists public.crm_contacts (
 id uuid primary key default gen_random_uuid(), organization_id uuid not null references public.organizations(id) on delete cascade,
 company_name text, first_name text, last_name text, email text, phone text,
 lifecycle_status text not null default 'lead' check (lifecycle_status in ('lead','prospect','customer','inactive')),
 source text, owner_id uuid references auth.users(id) on delete set null,
 created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);
create table if not exists public.crm_opportunities (
 id uuid primary key default gen_random_uuid(), organization_id uuid not null references public.organizations(id) on delete cascade,
 contact_id uuid references public.crm_contacts(id) on delete set null, name text not null,
 stage text not null default 'qualification' check (stage in ('qualification','discovery','proposal','negotiation','won','lost')),
 amount numeric(14,2), currency char(3) not null default 'EUR', expected_close_date date,
 owner_id uuid references auth.users(id) on delete set null,
 created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);
create table if not exists public.service_requests (
 id uuid primary key default gen_random_uuid(), organization_id uuid not null references public.organizations(id) on delete restrict,
 application_id uuid references public.applications(id) on delete set null, requester_id uuid references auth.users(id) on delete set null,
 assigned_to uuid references auth.users(id) on delete set null, reference text not null, title text not null, description text,
 request_type text not null check (request_type in ('incident','service_request','change','problem')),
 priority text not null default 'medium' check (priority in ('low','medium','high','critical')),
 status text not null default 'new' check (status in ('new','assigned','in_progress','waiting','resolved','closed')),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(), unique (organization_id, reference)
);
create table if not exists public.maintenance_plans (
 id uuid primary key default gen_random_uuid(), organization_id uuid not null references public.organizations(id) on delete restrict,
 application_id uuid not null references public.applications(id) on delete cascade,
 maintenance_type text not null check (maintenance_type in ('corrective','preventive','evolutionary')),
 title text not null, description text, cadence text, next_due_at timestamptz,
 status text not null default 'active' check (status in ('active','paused','completed')),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);
create table if not exists public.ai_agent_runs (
 id uuid primary key default gen_random_uuid(), organization_id uuid not null references public.organizations(id) on delete restrict,
 project_id uuid references public.projects(id) on delete set null, agent_name text not null, provider text, model text,
 task_type text not null, input_summary text, output_summary text,
 status text not null default 'queued' check (status in ('queued','running','succeeded','failed','cancelled')),
 tokens_input bigint, tokens_output bigint, cost_amount numeric(14,6), cost_currency char(3) default 'USD',
 started_at timestamptz, completed_at timestamptz, created_at timestamptz not null default now()
);
create table if not exists public.ai_approval_requests (
 id uuid primary key default gen_random_uuid(), organization_id uuid not null references public.organizations(id) on delete restrict,
 agent_run_id uuid references public.ai_agent_runs(id) on delete cascade,
 requested_by uuid references auth.users(id) on delete set null, approver_id uuid references auth.users(id) on delete set null,
 operation text not null, proposed_action jsonb not null,
 status text not null default 'pending' check (status in ('pending','approved','rejected','expired','cancelled')),
 decision_reason text, decided_at timestamptz, created_at timestamptz not null default now()
);
alter table public.project_milestones enable row level security;
alter table public.project_tasks enable row level security;
alter table public.project_deliverables enable row level security;
alter table public.project_decisions enable row level security;
alter table public.approval_requests enable row level security;
alter table public.crm_contacts enable row level security;
alter table public.crm_opportunities enable row level security;
alter table public.service_requests enable row level security;
alter table public.maintenance_plans enable row level security;
alter table public.ai_agent_runs enable row level security;
alter table public.ai_approval_requests enable row level security;
create policy "members_read_project_milestones" on public.project_milestones for select to authenticated using (exists (select 1 from public.organization_memberships m where m.organization_id = project_milestones.organization_id and m.user_id = (select auth.uid())));
create policy "members_read_project_tasks" on public.project_tasks for select to authenticated using (exists (select 1 from public.organization_memberships m where m.organization_id = project_tasks.organization_id and m.user_id = (select auth.uid())));
create policy "members_read_project_deliverables" on public.project_deliverables for select to authenticated using (exists (select 1 from public.organization_memberships m where m.organization_id = project_deliverables.organization_id and m.user_id = (select auth.uid())));
create policy "members_read_project_decisions" on public.project_decisions for select to authenticated using (exists (select 1 from public.organization_memberships m where m.organization_id = project_decisions.organization_id and m.user_id = (select auth.uid())));
create policy "members_read_approval_requests" on public.approval_requests for select to authenticated using (exists (select 1 from public.organization_memberships m where m.organization_id = approval_requests.organization_id and m.user_id = (select auth.uid())));
create policy "members_read_crm_contacts" on public.crm_contacts for select to authenticated using (exists (select 1 from public.organization_memberships m where m.organization_id = crm_contacts.organization_id and m.user_id = (select auth.uid())));
create policy "members_read_crm_opportunities" on public.crm_opportunities for select to authenticated using (exists (select 1 from public.organization_memberships m where m.organization_id = crm_opportunities.organization_id and m.user_id = (select auth.uid())));
create policy "members_read_service_requests" on public.service_requests for select to authenticated using (exists (select 1 from public.organization_memberships m where m.organization_id = service_requests.organization_id and m.user_id = (select auth.uid())));
create policy "members_read_maintenance_plans" on public.maintenance_plans for select to authenticated using (exists (select 1 from public.organization_memberships m where m.organization_id = maintenance_plans.organization_id and m.user_id = (select auth.uid())));
create policy "members_read_ai_agent_runs" on public.ai_agent_runs for select to authenticated using (exists (select 1 from public.organization_memberships m where m.organization_id = ai_agent_runs.organization_id and m.user_id = (select auth.uid())));
create policy "members_read_ai_approval_requests" on public.ai_approval_requests for select to authenticated using (exists (select 1 from public.organization_memberships m where m.organization_id = ai_approval_requests.organization_id and m.user_id = (select auth.uid())));
revoke all on public.project_milestones, public.project_tasks, public.project_deliverables, public.project_decisions, public.approval_requests, public.crm_contacts, public.crm_opportunities, public.service_requests, public.maintenance_plans, public.ai_agent_runs, public.ai_approval_requests from anon, authenticated;
grant select on public.project_milestones, public.project_tasks, public.project_deliverables, public.project_decisions, public.approval_requests, public.crm_contacts, public.crm_opportunities, public.service_requests, public.maintenance_plans, public.ai_agent_runs, public.ai_approval_requests to authenticated;
