-- =============================================================================
-- MNEMOS storage foundation: private documents bucket (Phase 1B)
-- =============================================================================
-- Purpose: archival storage of user-submitted ORIGINAL documents (FR-010/011
-- arrive with ingestion; this migration only provisions the protected bucket
-- and its access policies). Extracted text/provenance lives in PostgreSQL,
-- never here (docs/SUPABASE.md §5).
--
-- Path contract: <user_id>/<workspace_id>/<source_id>/<version>/<filename>
-- First folder segment MUST equal the uploading user's id.
--
-- Non-destructive: inserts one bucket row + policies. No data touched.
-- =============================================================================

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'documents',
  'documents',
  false,                                   -- PRIVATE: no public reads, ever
  20971520,                                -- 20 MiB (matches supabase/config.toml)
  array[
    'application/pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'text/plain',
    'text/markdown'
  ]
)
on conflict (id) do nothing;

-- Object policies: owner-scoped by the first path folder.
-- SELECT also allows workspace members (future sharing) via the membership
-- helper on the second folder segment.
create policy documents_select_own_or_member on storage.objects
  for select to authenticated
  using (
    bucket_id = 'documents'
    and (
      (storage.foldername(name))[1] = auth.uid()::text
      or public.is_workspace_member(((storage.foldername(name))[2])::uuid)
    )
  );

create policy documents_insert_own on storage.objects
  for insert to authenticated
  with check (
    bucket_id = 'documents'
    and (storage.foldername(name))[1] = auth.uid()::text
    and public.is_workspace_member(((storage.foldername(name))[2])::uuid)
  );

-- Owners may replace their own objects (re-upload of a new version is a NEW
-- path; update is limited to metadata-style operations on own objects).
create policy documents_update_own on storage.objects
  for update to authenticated
  using (
    bucket_id = 'documents'
    and (storage.foldername(name))[1] = auth.uid()::text
  )
  with check (
    bucket_id = 'documents'
    and (storage.foldername(name))[1] = auth.uid()::text
  );

-- Deletion: owner-only, explicit. Retention of knowledge RECORDS is governed
-- by FR-053 in PostgreSQL; original-file deletion is an owner action and will
-- be wrapped by a documented service procedure in the ingestion milestone.
create policy documents_delete_own on storage.objects
  for delete to authenticated
  using (
    bucket_id = 'documents'
    and (storage.foldername(name))[1] = auth.uid()::text
  );

-- anon: no policies granted => no access. service_role bypasses RLS and is
-- used only by reviewed server-side procedures (signed-URL issuance).

-- Rollback note (manual, reviewed, destructive — requires owner approval):
--   drop policies documents_* on storage.objects;
--   delete from storage.buckets where id = 'documents';  -- fails if objects exist
