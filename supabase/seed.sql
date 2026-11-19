-- =============================================================================
-- MNEMOS development seed (local `supabase db reset` only)
-- =============================================================================
-- Policy (NFR-009): synthetic data only. No real personal data, ever.
-- This seed is intentionally minimal: schema correctness is exercised by the
-- integration test suite (tests/integration), which provisions its own
-- throwaway users. Do NOT add demo knowledge content here — the evaluation
-- corpus is assembled by a documented script in Phase 2+.
--
-- Local auth users for manual exploration can be created with:
--   supabase auth signup (CLI) or Studio -> Authentication -> Add user
-- They are development-only identities on the local stack.

-- Nothing to seed yet: foundational tables are populated by triggers and
-- application flows. Keeping this file explicit avoids accidental demo data.
select 1;
