# Offline Retrieval Evaluation Report

- Dataset: mnemos-eval-v1 · executed 2026-11-20T19:41:31.864630+00:00
- Mode: offline: real local embeddings + production RRF; in-memory store
- Lexical signal: token-overlap approximation of PostgreSQL FTS (not identical)
- Embedding model: sentence-transformers/all-MiniLM-L6-v2 · k=5 · floor=0.30

## Aggregate (actual measurements)

| Metric | Value |
|---|---|
| recall_at_k | 1.0000 |
| precision_at_k | 0.2667 |
| mrr | 1.0000 |
| ndcg_at_k | 0.9866 |

## Per-case

| Case | Category | Recall@K | MRR | nDCG@K |
|---|---|---|---|---|
| direct-01 | direct | 1.000 | 1.000 | 1.000 |
| direct-02 | direct | 1.000 | 1.000 | 1.000 |
| direct-03 | direct | 1.000 | 1.000 | 1.000 |
| multi-01 | multi_passage | 1.000 | 1.000 | 0.920 |
| revised-01 | revised | 1.000 | 1.000 | 1.000 |
| conflict-01 | conflict | 1.000 | 1.000 | 1.000 |

## Blocked (credentials required)

- Live-DB retrieval evaluation (needs Supabase credentials)
- Generation/verification/memory evaluation (needs OpenRouter key)

This report evaluates the ranking algorithm offline. It is NOT a
live-database or end-to-end model evaluation; those remain blocked
until Supabase/OpenRouter credentials are provided.