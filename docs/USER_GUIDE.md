# USER_GUIDE.md — MNEMOS

MNEMOS is a personal knowledge workspace: store your documents and notes, ask
questions, and inspect the exact evidence behind every answer.

## Getting started

1. Sign in (Supabase authentication).
2. Create a workspace in **Knowledge Workspace**.
3. Add knowledge: upload .txt/.md/.pdf/.docx (≤20 MiB) or write a note.
   Each source shows a processing status; `ready` means indexed.
   Scanned PDFs without text are rejected (no OCR).

## Asking questions

In **Conversations**, pick a workspace and a mode:
- **Orchestrated**: MNEMOS coordinates retrieval, generation and verification.
- **Direct specialist**: talk to Retrieval, Memory or Verification directly.

Answers show:
- An overall status (supported / partly supported / unsupported / unverified /
  insufficient evidence / conflict).
- Individual claims with verification verdicts and reasons.
- Evidence: source title, version, page/character location, status at retrieval.

If your corpus cannot answer, you get an explicit insufficient-evidence
response — never an invented answer.

## Correcting knowledge

From an answer's evidence, choose **Correct this passage**, write the corrected
statement and apply. The original is preserved and linked; a new version is
created. History is available via the chunk history API. Superseded passages
are excluded from ordinary answers but remain reachable for historical queries.

## Conflicts

When sources disagree, MNEMOS reports a conflict with both sides and does not
choose automatically. Review and resolve/dismiss in **Sources & Evidence**.

## Agents

**Agents** lists the four components and their responsibilities. Live answers
require a connected Supabase project and a configured model; otherwise the
interface shows the configuration state honestly.

## Privacy

Your documents stay in your private workspace (row-level security). Only the
passages needed for a question are sent to the model provider via OpenRouter.
Embeddings are computed locally. Test/evaluation data is synthetic.
