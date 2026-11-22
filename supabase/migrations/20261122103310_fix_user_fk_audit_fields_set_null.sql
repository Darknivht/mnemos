-- =============================================================================
-- Fix: audit-field FKs to auth.users must be ON DELETE SET NULL.
-- =============================================================================
-- Root cause (verified live): deleting a user failed with "Database error
-- deleting user" because document_version.created_by, revision_link.created_by
-- and conflict.resolved_by referenced auth.users with NO ACTION. These are
-- audit/attribution fields: the knowledge record must survive user deletion,
-- with the author reference nulled. Ownership FKs (owner_id) already CASCADE.
-- Non-destructive: alters FK delete behaviour only; no data changed.
-- =============================================================================

alter table public.document_version
  drop constraint if exists document_version_created_by_fkey;
alter table public.document_version
  add constraint document_version_created_by_fkey
  foreign key (created_by) references auth.users (id) on delete set null;

alter table public.revision_link
  drop constraint if exists revision_link_created_by_fkey;
alter table public.revision_link
  add constraint revision_link_created_by_fkey
  foreign key (created_by) references auth.users (id) on delete set null;

alter table public.conflict
  drop constraint if exists conflict_resolved_by_fkey;
alter table public.conflict
  add constraint conflict_resolved_by_fkey
  foreign key (resolved_by) references auth.users (id) on delete set null;

-- Rollback note (restores NO ACTION, which blocks user deletion):
--   alter table public.document_version drop constraint document_version_created_by_fkey;
--   alter table public.document_version add constraint document_version_created_by_fkey
--     foreign key (created_by) references auth.users (id);
--   (same for revision_link_created_by_fkey, conflict_resolved_by_fkey)
