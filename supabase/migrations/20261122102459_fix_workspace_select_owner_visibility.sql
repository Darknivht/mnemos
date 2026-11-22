-- =============================================================================
-- Fix: workspace SELECT policy must recognize the owner directly.
-- =============================================================================
-- Root cause (verified live): supabase-py / PostgREST INSERT uses
-- `Prefer: return=representation` (INSERT ... RETURNING). The returned row must
-- ALSO satisfy the SELECT policy. The original SELECT policy only checked
-- is_workspace_member(id), whose workspace_member row is created by an AFTER
-- INSERT trigger and is NOT yet visible to the RETURNING select — so every
-- authenticated insert failed with 42501 even though the INSERT policy passed
-- (confirmed: return=minimal -> 201, return=representation -> 403).
--
-- Fix: SELECT recognizes the owner directly OR membership. This is correct
-- semantically (the owner always has access) and removes the trigger-timing
-- dependency. Non-destructive: replaces one policy only.
-- =============================================================================

drop policy if exists workspace_select_member on public.workspace;

create policy workspace_select_member on public.workspace
  for select to authenticated
  using (
    owner_id = auth.uid()
    or public.is_workspace_member(id)
  );

-- Rollback note (restores the original, which has the RETURNING visibility bug):
--   drop policy workspace_select_member on public.workspace;
--   create policy workspace_select_member on public.workspace
--     for select to authenticated using (public.is_workspace_member(id));
