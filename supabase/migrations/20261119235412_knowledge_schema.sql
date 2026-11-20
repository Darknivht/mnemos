-- =============================================================================
-- MNEMOS knowledge schema (Phase 2A)
-- =============================================================================
-- Blueprint §5 information content, adapted to the Supabase platform (ADR-001)
-- and extended for the Phase 2-4 milestone (ADR-010):
--   source -> document_version -> chunk -> embedding
--   revision_link (chunk -> chunk), conflict, conversation/message,
--   interaction/step (execution trace).
--
-- Requirements: FR-002, FR-016..019, FR-050..054, FR-062/063.
-- Non-destructive: creates new objects only.
-- Vector column dimension is fixed at 384 (ADR-011: local
-- sentence-transformers/all-MiniLM-L6-v2, verified locally in Phase 2C).
-- =============================================================================

create extension if not exists vector;

-- -----------------------------------------------------------------------------
-- Enumerations
-- -----------------------------------------------------------------------------
create type public.source_type as enum ('document', 'note');
create type public.processing_status as enum
  ('pending', 'extracting', 'extracted', 'chunking', 'indexing', 'ready', 'failed');
-- Blueprint revision conditions. 'disputed' marks chunks involved in an
-- unresolved conflict; it never hides them from retrieval (FR-055).
create type public.revision_status as enum ('current', 'old', 'superseded', 'disputed');
create type public.revision_relation as enum
  ('supersedes', 'corrects', 'contradicts', 'confirms', 'derived_from');
create type public.conflict_status as enum
  ('unresolved', 'user_review_required', 'resolved', 'dismissed');
create type public.answer_status as enum
  ('supported', 'partly_supported', 'unsupported', 'unverified',
   'insufficient_evidence', 'conflict', 'error');
create type public.claim_verdict as enum
  ('supported', 'partially_supported', 'unsupported', 'contradicted',
   'insufficient_evidence', 'verification_failed');
create type public.conversation_mode as enum ('orchestrated', 'direct');
create type public.message_role as enum ('user', 'assistant', 'system');
create type public.execution_status as enum ('ok', 'error', 'skipped');

-- -----------------------------------------------------------------------------
-- source: one per user-submitted original (FR-019)
-- -----------------------------------------------------------------------------
create table public.source (
  id uuid primary key default gen_random_uuid(),
  workspace_id uuid not null references public.workspace (id) on delete cascade,
  owner_id uuid not null references auth.users (id) on delete cascade,
  source_type public.source_type not null,
  title text not null check (char_length(title) between 1 and 300),
  original_filename text,
  media_type text,
  byte_size bigint check (byte_size is null or byte_size >= 0),
  content_hash text,                       -- sha256 of original bytes/note text
  storage_path text,                       -- private bucket object path (documents)
  processing_status public.processing_status not null default 'pending',
  processing_error text,                   -- sanitized message, never raw internals
  processing_config jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  submitted_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  -- Idempotent submission: same content in same workspace is one source.
  unique (workspace_id, content_hash)
);

create index source_workspace_idx on public.source (workspace_id, submitted_at desc);
create index source_status_idx on public.source (workspace_id, processing_status);

create trigger source_set_updated_at before update on public.source
  for each row execute function public.set_updated_at();

-- -----------------------------------------------------------------------------
-- document_version: never silently overwritten (FR-053)
-- -----------------------------------------------------------------------------
create table public.document_version (
  id uuid primary key default gen_random_uuid(),
  source_id uuid not null references public.source (id) on delete cascade,
  version_number integer not null check (version_number >= 1),
  content_hash text not null,
  storage_path text,
  extracted_text text,                     -- managed normalized text representation
  extraction_meta jsonb not null default '{}'::jsonb,  -- parser, pages, warnings
  created_at timestamptz not null default now(),
  created_by uuid references auth.users (id),
  superseded_by uuid references public.document_version (id),
  unique (source_id, version_number)
);

create index document_version_source_idx on public.document_version (source_id);

-- -----------------------------------------------------------------------------
-- chunk: unit of retrieval and evidence (FR-016)
-- -----------------------------------------------------------------------------
create table public.chunk (
  id uuid primary key default gen_random_uuid(),
  document_version_id uuid not null references public.document_version (id) on delete cascade,
  ordinal integer not null check (ordinal >= 0),
  content text not null check (char_length(content) > 0),
  content_hash text not null,
  start_offset integer not null check (start_offset >= 0),
  end_offset integer not null check (end_offset > start_offset),
  page_label text,                         -- honest null when unavailable (notes)
  section_label text,
  char_length integer not null check (char_length > 0),
  capture_ts timestamptz not null default now(),
  revision_status public.revision_status not null default 'current',
  superseded_by_chunk uuid references public.chunk (id),
  chunking_method text not null,
  -- FR-051: superseded implies a successor link.
  constraint chunk_superseded_has_successor
    check (revision_status <> 'superseded' or superseded_by_chunk is not null),
  unique (document_version_id, ordinal),
  unique (document_version_id, start_offset, end_offset)
);

create index chunk_version_idx on public.chunk (document_version_id);
create index chunk_status_idx on public.chunk (revision_status);
-- Lexical retrieval (FR-020/021, TD-04): stored tsvector + GIN index.
alter table public.chunk add column fts tsvector
  generated always as (to_tsvector('english', content)) stored;
create index chunk_fts_idx on public.chunk using gin (fts);

-- -----------------------------------------------------------------------------
-- embedding: one vector per chunk, model identity recorded (FR-017/018)
-- Dimension 384 = all-MiniLM-L6-v2 (ADR-011). Changing model requires a new
-- migration + reindex procedure; dimensions are never mixed in one search.
-- -----------------------------------------------------------------------------
create table public.embedding (
  chunk_id uuid primary key references public.chunk (id) on delete cascade,
  model_id text not null,
  model_version text not null default '',
  dimensions integer not null check (dimensions = 384),
  vector vector(384) not null,
  created_at timestamptz not null default now()
);

create index embedding_model_idx on public.embedding (model_id);
-- HNSW for cosine distance; small-corpus friendly, no training step required.
create index embedding_vector_idx on public.embedding
  using hnsw (vector vector_cosine_ops);

-- -----------------------------------------------------------------------------
-- revision_link: explicit relationships between chunks (Phase 4A)
-- Created only by explicit user action or structural version succession.
-- -----------------------------------------------------------------------------
create table public.revision_link (
  id uuid primary key default gen_random_uuid(),
  from_chunk uuid not null references public.chunk (id) on delete cascade,
  to_chunk uuid not null references public.chunk (id) on delete cascade,
  relation public.revision_relation not null,
  origin text not null check (origin in ('user_correction', 'version_succession', 'system_detection')),
  created_by uuid references auth.users (id),
  created_at timestamptz not null default now(),
  note text,
  check (from_chunk <> to_chunk),
  unique (from_chunk, to_chunk, relation)
);

create index revision_link_to_idx on public.revision_link (to_chunk);

-- -----------------------------------------------------------------------------
-- conflict: reported, never auto-resolved (FR-044/055)
-- -----------------------------------------------------------------------------
create table public.conflict (
  id uuid primary key default gen_random_uuid(),
  workspace_id uuid not null references public.workspace (id) on delete cascade,
  chunk_ids uuid[] not null check (array_length(chunk_ids, 1) >= 2),
  description text not null,
  detection_method text not null check (detection_method in ('verification', 'user_report', 'structural')),
  status public.conflict_status not null default 'unresolved',
  resolution_note text,
  resolved_by uuid references auth.users (id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index conflict_workspace_idx on public.conflict (workspace_id, status);
create trigger conflict_set_updated_at before update on public.conflict
  for each row execute function public.set_updated_at();

-- -----------------------------------------------------------------------------
-- conversation / message: persistence for both modes (Phase 3B/4B)
-- -----------------------------------------------------------------------------
create table public.conversation (
  id uuid primary key default gen_random_uuid(),
  workspace_id uuid not null references public.workspace (id) on delete cascade,
  owner_id uuid not null references auth.users (id) on delete cascade,
  mode public.conversation_mode not null default 'orchestrated',
  agent_id text check (agent_id in ('orchestrator', 'retrieval', 'memory', 'verification')),
  title text not null default 'New conversation',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  -- Direct conversations must name a specialist; orchestrated must not.
  constraint conversation_mode_agent check (
    (mode = 'direct' and agent_id is not null and agent_id <> 'orchestrator')
    or (mode = 'orchestrated' and (agent_id is null or agent_id = 'orchestrator'))
  )
);

create index conversation_workspace_idx on public.conversation (workspace_id, updated_at desc);
create trigger conversation_set_updated_at before update on public.conversation
  for each row execute function public.set_updated_at();

create table public.message (
  id uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references public.conversation (id) on delete cascade,
  ordinal integer not null check (ordinal >= 0),
  role public.message_role not null,
  content text not null,
  answer_status public.answer_status,
  claims jsonb,                            -- validated claim structures (Phase 3C)
  evidence_refs jsonb,                     -- resolved evidence reference objects
  model_id text,
  generation_meta jsonb,
  created_at timestamptz not null default now(),
  unique (conversation_id, ordinal)
);

create index message_conversation_idx on public.message (conversation_id, ordinal);

-- -----------------------------------------------------------------------------
-- interaction / step: execution trace (FR-062/063, Phase 4B observability)
-- -----------------------------------------------------------------------------
create table public.interaction (
  id uuid primary key default gen_random_uuid(),
  workspace_id uuid not null references public.workspace (id) on delete cascade,
  conversation_id uuid references public.conversation (id) on delete set null,
  message_id uuid references public.message (id) on delete set null,
  request_type text not null,
  status public.answer_status not null default 'unverified',
  created_at timestamptz not null default now(),
  duration_ms integer
);

create index interaction_workspace_idx on public.interaction (workspace_id, created_at desc);

create table public.step (
  id uuid primary key default gen_random_uuid(),
  interaction_id uuid not null references public.interaction (id) on delete cascade,
  parent_step_id uuid references public.step (id),
  ordinal integer not null check (ordinal >= 0),
  component text not null,                 -- orchestrator|retrieval|generation|verification|memory
  operation text not null,
  status public.execution_status not null,
  inputs_ref jsonb,                        -- ids/params, NOT raw document text (NFR-010)
  outputs_ref jsonb,
  model_id text,
  settings jsonb,
  usage jsonb,
  error_code text,
  started_at timestamptz not null default now(),
  duration_ms integer,
  unique (interaction_id, ordinal)
);

create index step_interaction_idx on public.step (interaction_id, ordinal);

-- =============================================================================
-- Workspace-scope integrity: chunk/version/source must agree on workspace.
-- Trigger checks derived ownership (blueprint §5.4, FR-002).
-- =============================================================================
create or replace function public.check_source_workspace()
returns trigger language plpgsql as $$
declare ws_owner uuid;
begin
  select owner_id into ws_owner from public.workspace where id = new.workspace_id;
  if ws_owner is null then
    raise exception 'workspace % does not exist', new.workspace_id;
  end if;
  if new.owner_id <> ws_owner and not public.is_workspace_member(new.workspace_id) then
    raise exception 'source owner must be a member of the workspace';
  end if;
  return new;
end;
$$;

create trigger source_workspace_check before insert or update on public.source
  for each row execute function public.check_source_workspace();

-- =============================================================================
-- Row Level Security — membership-based, deny by default.
-- Knowledge reads: workspace members. Knowledge writes: go through the
-- backend ingestion/memory services using the user's JWT; policies allow
-- member writes but services enforce the finer rules (owner-only mutation
-- of sources, no chunk deletes, etc.). No DELETE policies on version/chunk
-- (FR-053): history survives; source deletion cascades are owner-gated.
-- =============================================================================
alter table public.source enable row level security;
alter table public.document_version enable row level security;
alter table public.chunk enable row level security;
alter table public.embedding enable row level security;
alter table public.revision_link enable row level security;
alter table public.conflict enable row level security;
alter table public.conversation enable row level security;
alter table public.message enable row level security;
alter table public.interaction enable row level security;
alter table public.step enable row level security;

-- source
create policy source_select_member on public.source for select to authenticated
  using (public.is_workspace_member(workspace_id));
create policy source_insert_member on public.source for insert to authenticated
  with check (public.is_workspace_member(workspace_id) and owner_id = auth.uid());
create policy source_update_owner on public.source for update to authenticated
  using (owner_id = auth.uid()) with check (owner_id = auth.uid());
create policy source_delete_owner on public.source for delete to authenticated
  using (owner_id = auth.uid());

-- document_version (via source membership; no delete policy — FR-053)
create policy version_select_member on public.document_version for select to authenticated
  using (exists (select 1 from public.source s
                 where s.id = source_id and public.is_workspace_member(s.workspace_id)));
create policy version_insert_member on public.document_version for insert to authenticated
  with check (exists (select 1 from public.source s
                      where s.id = source_id and s.owner_id = auth.uid()));
create policy version_update_owner on public.document_version for update to authenticated
  using (exists (select 1 from public.source s
                 where s.id = source_id and s.owner_id = auth.uid()));

-- chunk (via version -> source; no delete policy — FR-053)
create policy chunk_select_member on public.chunk for select to authenticated
  using (exists (select 1 from public.document_version v
                 join public.source s on s.id = v.source_id
                 where v.id = document_version_id and public.is_workspace_member(s.workspace_id)));
create policy chunk_insert_member on public.chunk for insert to authenticated
  with check (exists (select 1 from public.document_version v
                      join public.source s on s.id = v.source_id
                      where v.id = document_version_id and s.owner_id = auth.uid()));
create policy chunk_update_owner on public.chunk for update to authenticated
  using (exists (select 1 from public.document_version v
                 join public.source s on s.id = v.source_id
                 where v.id = document_version_id and s.owner_id = auth.uid()));

-- embedding (follows chunk visibility)
create policy embedding_select_member on public.embedding for select to authenticated
  using (exists (select 1 from public.chunk c
                 join public.document_version v on v.id = c.document_version_id
                 join public.source s on s.id = v.source_id
                 where c.id = chunk_id and public.is_workspace_member(s.workspace_id)));
create policy embedding_write_owner on public.embedding for insert to authenticated
  with check (exists (select 1 from public.chunk c
                      join public.document_version v on v.id = c.document_version_id
                      join public.source s on s.id = v.source_id
                      where c.id = chunk_id and s.owner_id = auth.uid()));
create policy embedding_update_owner on public.embedding for update to authenticated
  using (exists (select 1 from public.chunk c
                 join public.document_version v on v.id = c.document_version_id
                 join public.source s on s.id = v.source_id
                 where c.id = chunk_id and s.owner_id = auth.uid()));

-- revision_link (both endpoints must be visible to the member)
create policy revision_select_member on public.revision_link for select to authenticated
  using (exists (select 1 from public.chunk c
                 join public.document_version v on v.id = c.document_version_id
                 join public.source s on s.id = v.source_id
                 where c.id = from_chunk and public.is_workspace_member(s.workspace_id)));
create policy revision_insert_owner on public.revision_link for insert to authenticated
  with check (exists (select 1 from public.chunk c
                      join public.document_version v on v.id = c.document_version_id
                      join public.source s on s.id = v.source_id
                      where c.id = from_chunk and s.owner_id = auth.uid()));

-- conflict
create policy conflict_select_member on public.conflict for select to authenticated
  using (public.is_workspace_member(workspace_id));
create policy conflict_insert_member on public.conflict for insert to authenticated
  with check (public.is_workspace_member(workspace_id));
create policy conflict_update_member on public.conflict for update to authenticated
  using (public.is_workspace_member(workspace_id));

-- conversation / message
create policy conversation_select_owner on public.conversation for select to authenticated
  using (owner_id = auth.uid());
create policy conversation_insert_owner on public.conversation for insert to authenticated
  with check (owner_id = auth.uid() and public.is_workspace_member(workspace_id));
create policy conversation_update_owner on public.conversation for update to authenticated
  using (owner_id = auth.uid());
create policy conversation_delete_owner on public.conversation for delete to authenticated
  using (owner_id = auth.uid());

create policy message_select_owner on public.message for select to authenticated
  using (exists (select 1 from public.conversation c
                 where c.id = conversation_id and c.owner_id = auth.uid()));
create policy message_insert_owner on public.message for insert to authenticated
  with check (exists (select 1 from public.conversation c
                      where c.id = conversation_id and c.owner_id = auth.uid()));

-- interaction / step (traces are private to the workspace owner)
create policy interaction_select_owner on public.interaction for select to authenticated
  using (exists (select 1 from public.workspace w
                 where w.id = workspace_id and w.owner_id = auth.uid()));
create policy interaction_insert_owner on public.interaction for insert to authenticated
  with check (exists (select 1 from public.workspace w
                      where w.id = workspace_id and w.owner_id = auth.uid()));
create policy step_select_owner on public.step for select to authenticated
  using (exists (select 1 from public.interaction i
                 join public.workspace w on w.id = i.workspace_id
                 where i.id = interaction_id and w.owner_id = auth.uid()));
create policy step_insert_owner on public.step for insert to authenticated
  with check (exists (select 1 from public.interaction i
                      join public.workspace w on w.id = i.workspace_id
                      where i.id = interaction_id and w.owner_id = auth.uid()));

-- Grants (RLS still gates every row; anon gets nothing).
grant select, insert, update, delete on public.source to authenticated;
grant select, insert, update on public.document_version to authenticated;
grant select, insert, update on public.chunk to authenticated;
grant select, insert, update on public.embedding to authenticated;
grant select, insert on public.revision_link to authenticated;
grant select, insert, update on public.conflict to authenticated;
grant select, insert, update, delete on public.conversation to authenticated;
grant select, insert on public.message to authenticated;
grant select, insert on public.interaction to authenticated;
grant select, insert on public.step to authenticated;

-- =============================================================================
-- Retrieval helper functions (Phase 3A). SECURITY INVOKER: RLS applies.
-- =============================================================================

-- Semantic search: cosine distance, workspace-scoped, model-scoped (FR-018),
-- superseded excluded unless requested (FR-023/024).
create or replace function public.match_chunks(
  query_embedding vector(384),
  ws_id uuid,
  match_count integer default 8,
  include_superseded boolean default false,
  embedding_model text default null
)
returns table (
  chunk_id uuid, content text, ordinal integer, start_offset integer, end_offset integer,
  page_label text, section_label text, revision_status public.revision_status,
  document_version_id uuid, version_number integer, source_id uuid, source_title text,
  capture_ts timestamptz, distance double precision
)
language sql stable security invoker set search_path = public
as $$
  select c.id, c.content, c.ordinal, c.start_offset, c.end_offset,
         c.page_label, c.section_label, c.revision_status,
         v.id, v.version_number, s.id, s.title, c.capture_ts,
         (e.vector <=> query_embedding)::double precision as distance
  from public.embedding e
  join public.chunk c on c.id = e.chunk_id
  join public.document_version v on v.id = c.document_version_id
  join public.source s on s.id = v.source_id
  where s.workspace_id = ws_id
    and (include_superseded or c.revision_status <> 'superseded')
    and (embedding_model is null or e.model_id = embedding_model)
  order by e.vector <=> query_embedding
  limit least(match_count, 50);
$$;

-- Lexical search: websearch syntax, same scoping rules (FR-021).
create or replace function public.lexical_chunks(
  query_text text,
  ws_id uuid,
  match_count integer default 8,
  include_superseded boolean default false
)
returns table (
  chunk_id uuid, content text, ordinal integer, start_offset integer, end_offset integer,
  page_label text, section_label text, revision_status public.revision_status,
  document_version_id uuid, version_number integer, source_id uuid, source_title text,
  capture_ts timestamptz, rank double precision
)
language sql stable security invoker set search_path = public
as $$
  select c.id, c.content, c.ordinal, c.start_offset, c.end_offset,
         c.page_label, c.section_label, c.revision_status,
         v.id, v.version_number, s.id, s.title, c.capture_ts,
         ts_rank(c.fts, websearch_to_tsquery('english', query_text))::double precision as rank
  from public.chunk c
  join public.document_version v on v.id = c.document_version_id
  join public.source s on s.id = v.source_id
  where s.workspace_id = ws_id
    and (include_superseded or c.revision_status <> 'superseded')
    and c.fts @@ websearch_to_tsquery('english', query_text)
  order by rank desc
  limit least(match_count, 50);
$$;

grant execute on function public.match_chunks(vector, uuid, integer, boolean, text) to authenticated;
grant execute on function public.lexical_chunks(text, uuid, integer, boolean) to authenticated;

-- Rollback note (destructive — owner approval required):
--   drop function public.match_chunks, public.lexical_chunks;
--   drop table public.step, public.interaction, public.message, public.conversation,
--     public.conflict, public.revision_link, public.embedding, public.chunk,
--     public.document_version, public.source cascade;
--   drop type public.source_type, public.processing_status, public.revision_status,
--     public.revision_relation, public.conflict_status, public.answer_status,
--     public.claim_verdict, public.conversation_mode, public.message_role,
--     public.execution_status;
