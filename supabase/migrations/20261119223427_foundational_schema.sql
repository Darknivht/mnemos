-- =============================================================================
-- MNEMOS foundational schema (Phase 1B)
-- =============================================================================
-- Scope: identity-adjacent foundation ONLY — profile, workspace, membership,
-- preferences. Knowledge entities (source, document_version, chunk, embedding,
-- revision links, interaction/step traces) are deliberately NOT created here;
-- they arrive with their implementation milestones (blueprint §5, Phase 2+).
--
-- Requirements carried: FR-001 (workspaces), FR-002 (scoping), FR-003
-- (server-side isolation), FR-004 (owner + created_at), NFR-005 (RLS).
-- Platform: Supabase managed PostgreSQL (ADR-001). RLS is enabled in this
-- same migration; policies are deny-by-default.
--
-- Non-destructive: creates new objects only. No DROP, no data migration.
-- Recovery: see supabase/migrations/README.md (rollback notes per migration).
-- =============================================================================

-- -----------------------------------------------------------------------------
-- Helper: updated_at maintenance
-- -----------------------------------------------------------------------------
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

-- -----------------------------------------------------------------------------
-- profile: one row per auth user (FR-004 identity display foundation)
-- -----------------------------------------------------------------------------
create table public.profile (
  id uuid primary key references auth.users (id) on delete cascade,
  display_name text not null default '' check (char_length(display_name) <= 120),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

comment on table public.profile is
  'Application profile for a Supabase auth user. Created automatically on signup.';

create trigger profile_set_updated_at
  before update on public.profile
  for each row execute function public.set_updated_at();

-- Auto-create a profile when a new auth user appears.
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.profile (id, display_name)
  values (
    new.id,
    coalesce(new.raw_user_meta_data ->> 'display_name', split_part(new.email, '@', 1))
  )
  on conflict (id) do nothing;
  return new;
end;
$$;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- -----------------------------------------------------------------------------
-- workspace: the ownership root for all future knowledge records (FR-001/002/004)
-- -----------------------------------------------------------------------------
create table public.workspace (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users (id) on delete cascade,
  name text not null check (char_length(name) between 1 and 120),
  description text not null default '' check (char_length(description) <= 2000),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (owner_id, name)
);

comment on table public.workspace is
  'Personal knowledge workspace. Every future knowledge record scopes to exactly one workspace (FR-002).';

create index workspace_owner_idx on public.workspace (owner_id);

create trigger workspace_set_updated_at
  before update on public.workspace
  for each row execute function public.set_updated_at();

-- -----------------------------------------------------------------------------
-- workspace_member: justified minimal sharing foundation.
-- The blueprint is single-user-first; membership exists so RLS policies are
-- written against membership (not owner_id alone) from day one, and a future
-- shared-workspace feature does not require rewriting every policy.
-- Role set is intentionally tiny: owner | member. No speculative roles.
-- -----------------------------------------------------------------------------
create table public.workspace_member (
  workspace_id uuid not null references public.workspace (id) on delete cascade,
  user_id uuid not null references auth.users (id) on delete cascade,
  role text not null check (role in ('owner', 'member')),
  created_at timestamptz not null default now(),
  primary key (workspace_id, user_id)
);

comment on table public.workspace_member is
  'Workspace access list. The owner always has an owner-role row (trigger-maintained).';

create index workspace_member_user_idx on public.workspace_member (user_id);

-- Maintain the owner membership row transactionally with the workspace.
create or replace function public.handle_new_workspace()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.workspace_member (workspace_id, user_id, role)
  values (new.id, new.owner_id, 'owner');
  return new;
end;
$$;

create trigger on_workspace_created
  after insert on public.workspace
  for each row execute function public.handle_new_workspace();

-- -----------------------------------------------------------------------------
-- Membership check helper used by RLS policies.
-- SECURITY DEFINER + STABLE so policies on workspace/member tables do not
-- recurse through their own RLS. search_path pinned (Supabase lint guidance).
-- -----------------------------------------------------------------------------
create or replace function public.is_workspace_member(ws_id uuid)
returns boolean
language sql
stable
security definer
set search_path = public
as $$
  select exists (
    select 1
    from public.workspace_member m
    where m.workspace_id = ws_id
      and m.user_id = auth.uid()
  );
$$;

-- -----------------------------------------------------------------------------
-- user_preference: basic application preferences (key/value, per user).
-- Deliberately generic-but-bounded: keys are application-defined, values jsonb.
-- -----------------------------------------------------------------------------
create table public.user_preference (
  user_id uuid not null references auth.users (id) on delete cascade,
  key text not null check (key ~ '^[a-z][a-z0-9_.]{0,63}$'),
  value jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now(),
  primary key (user_id, key)
);

comment on table public.user_preference is
  'Per-user application preferences (e.g. theme override). No knowledge content.';

create trigger user_preference_set_updated_at
  before update on public.user_preference
  for each row execute function public.set_updated_at();

-- =============================================================================
-- Row Level Security — deny by default; explicit per-operation policies.
-- Service role bypasses RLS by design; privileged code paths are server-side,
-- minimal and reviewed (docs/SUPABASE.md §1).
-- =============================================================================

alter table public.profile enable row level security;
alter table public.workspace enable row level security;
alter table public.workspace_member enable row level security;
alter table public.user_preference enable row level security;

-- profile: users see and edit only their own profile. No delete policy
-- (profile lifecycle follows auth.users cascade only).
create policy profile_select_own on public.profile
  for select to authenticated
  using (id = auth.uid());

create policy profile_update_own on public.profile
  for update to authenticated
  using (id = auth.uid())
  with check (id = auth.uid());

-- workspace: members can read; only the owner can create/update/delete.
create policy workspace_select_member on public.workspace
  for select to authenticated
  using (public.is_workspace_member(id));

create policy workspace_insert_owner on public.workspace
  for insert to authenticated
  with check (owner_id = auth.uid());

create policy workspace_update_owner on public.workspace
  for update to authenticated
  using (owner_id = auth.uid())
  with check (owner_id = auth.uid());

create policy workspace_delete_owner on public.workspace
  for delete to authenticated
  using (owner_id = auth.uid());

-- workspace_member: members can see the access list of their workspaces.
-- Only the workspace owner may add/remove members, and the owner row itself
-- is protected (cannot be removed or demoted through the API).
create policy member_select_member on public.workspace_member
  for select to authenticated
  using (public.is_workspace_member(workspace_id));

create policy member_insert_owner on public.workspace_member
  for insert to authenticated
  with check (
    exists (
      select 1 from public.workspace w
      where w.id = workspace_id and w.owner_id = auth.uid()
    )
    and role = 'member'
  );

create policy member_delete_owner on public.workspace_member
  for delete to authenticated
  using (
    exists (
      select 1 from public.workspace w
      where w.id = workspace_id and w.owner_id = auth.uid()
    )
    and role <> 'owner'
  );

-- user_preference: strictly own rows, all operations except delete-all.
create policy preference_select_own on public.user_preference
  for select to authenticated
  using (user_id = auth.uid());

create policy preference_insert_own on public.user_preference
  for insert to authenticated
  with check (user_id = auth.uid());

create policy preference_update_own on public.user_preference
  for update to authenticated
  using (user_id = auth.uid())
  with check (user_id = auth.uid());

create policy preference_delete_own on public.user_preference
  for delete to authenticated
  using (user_id = auth.uid());

-- =============================================================================
-- Grants: Supabase no longer auto-exposes new tables to API roles.
-- Grant table privileges explicitly; RLS still gates every row.
-- anon gets NOTHING on these tables (authentication required).
-- =============================================================================
grant select, update on public.profile to authenticated;
grant select, insert, update, delete on public.workspace to authenticated;
grant select, insert, delete on public.workspace_member to authenticated;
grant select, insert, update, delete on public.user_preference to authenticated;

grant usage on schema public to authenticated;
grant execute on function public.is_workspace_member(uuid) to authenticated;

-- Rollback note (manual, reviewed, destructive — requires owner approval):
--   drop trigger on_auth_user_created on auth.users;
--   drop function public.handle_new_user();
--   drop table public.user_preference, public.workspace_member,
--     public.workspace, public.profile cascade;
--   drop function public.is_workspace_member(uuid), public.set_updated_at();
