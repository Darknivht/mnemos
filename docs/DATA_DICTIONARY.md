# DATA_DICTIONARY.md — MNEMOS Data Dictionary

Concise field reference. Full DDL: `supabase/migrations/`. Types are PostgreSQL.

## Foundational (Phase 1B)

### profile
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | = auth.users.id, cascade delete |
| display_name | text ≤120 | trigger-created from signup metadata |
| created_at / updated_at | timestamptz | updated_at trigger-maintained |

### workspace
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| owner_id | uuid FK auth.users | ownership root |
| name | text 1..120 | unique per owner |
| description | text ≤2000 | |
| created_at / updated_at | timestamptz | FR-004 |

### workspace_member
| Column | Type | Notes |
|---|---|---|
| workspace_id + user_id | composite PK | |
| role | text: owner \| member | owner row trigger-maintained, undeletable via API |
| created_at | timestamptz | |

### user_preference
| Column | Type | Notes |
|---|---|---|
| user_id + key | composite PK | key: `^[a-z][a-z0-9_.]{0,63}$` |
| value | jsonb | application-defined |
| updated_at | timestamptz | |

## Knowledge (Phase 2A)

### source
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| workspace_id | uuid FK | FR-002 scope |
| owner_id | uuid FK auth.users | must be workspace member (trigger) |
| source_type | enum document \| note | |
| title | text 1..300 | filename or note title |
| original_filename | text nullable | sanitized; null for notes |
| media_type | text nullable | sniffed, not client-trusted |
| byte_size | bigint nullable | |
| content_hash | text | sha256; unique per workspace (idempotency) |
| storage_path | text nullable | private bucket path; null for notes |
| processing_status | enum | pending/extracting/extracted/chunking/indexing/ready/failed |
| processing_error | text nullable | sanitized message |
| processing_config | jsonb | chunking method/size/overlap, embedding model |
| created_at / submitted_at / updated_at | timestamptz | |

### document_version
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| source_id | uuid FK cascade | |
| version_number | int ≥1 | unique per source |
| content_hash | text | sha256 of this version's bytes |
| storage_path | text nullable | original object for this version |
| extracted_text | text nullable | normalized managed text |
| extraction_meta | jsonb | parser, page_count, warnings |
| created_at | timestamptz | |
| created_by | uuid FK nullable | |
| superseded_by | uuid self-FK nullable | version succession |

### chunk
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | evidence reference target |
| document_version_id | uuid FK cascade | exact version |
| ordinal | int ≥0 | unique per version |
| content | text non-empty | the passage |
| content_hash | text | sha256 of passage |
| start_offset / end_offset | int | exact range; CHECK end > start ≥ 0 |
| page_label / section_label | text nullable | honest nulls |
| char_length | int >0 | |
| capture_ts | timestamptz | |
| revision_status | enum | current/old/superseded/disputed |
| superseded_by_chunk | uuid self-FK | required when superseded (CHECK) |
| chunking_method | text | e.g. paragraph-window-v1 |
| fts | tsvector generated | GIN-indexed lexical search |

### embedding
| Column | Type | Notes |
|---|---|---|
| chunk_id | uuid PK FK cascade | 1:1 with chunk |
| model_id | text | FR-017 |
| model_version | text | |
| dimensions | int =384 | CHECK; ADR-011 |
| vector | vector(384) | HNSW cosine index |
| created_at | timestamptz | |

### revision_link
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| from_chunk / to_chunk | uuid FKs | distinct (CHECK) |
| relation | enum | supersedes/corrects/contradicts/confirms/derived_from |
| origin | text | user_correction/version_succession/system_detection |
| created_by | uuid FK nullable | |
| created_at | timestamptz | |
| note | text nullable | |
| | | unique (from, to, relation) |

### conflict
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| workspace_id | uuid FK | |
| chunk_ids | uuid[] ≥2 | both sides retained |
| description | text | |
| detection_method | text | verification/user_report/structural |
| status | enum | unresolved/user_review_required/resolved/dismissed |
| resolution_note / resolved_by | nullable | user decision |
| created_at / updated_at | timestamptz | |

## Conversations and traces (Phase 3B/4B)

### conversation
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| workspace_id / owner_id | uuid FKs | private to owner |
| mode | enum | orchestrated/direct |
| agent_id | text nullable | CHECK: direct ⇒ specialist; orchestrated ⇒ null/orchestrator |
| title | text | |
| created_at / updated_at | timestamptz | |

### message
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| conversation_id | uuid FK cascade | |
| ordinal | int ≥0 | unique per conversation |
| role | enum | user/assistant/system |
| content | text | |
| answer_status | enum nullable | assistant outcomes |
| claims | jsonb nullable | validated claim structures |
| evidence_refs | jsonb nullable | resolved EvidenceReference objects |
| model_id / generation_meta | nullable | reproducibility |
| created_at | timestamptz | |

### interaction
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | one per request |
| workspace_id | uuid FK | |
| conversation_id / message_id | uuid FKs nullable | set-null on delete |
| request_type | text | question/correction/… |
| status | answer_status enum | |
| created_at | timestamptz | |
| duration_ms | int nullable | |

### step
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| interaction_id | uuid FK cascade | |
| parent_step_id | uuid self-FK | delegation tree |
| ordinal | int ≥0 | unique per interaction |
| component / operation | text | orchestrator/retrieval/generation/verification/memory |
| status | enum ok/error/skipped | |
| inputs_ref / outputs_ref | jsonb | ids/params, NOT raw document text (NFR-010) |
| model_id / settings / usage | nullable | FR-062 |
| error_code | text nullable | typed failure code |
| started_at | timestamptz | |
| duration_ms | int nullable | |
