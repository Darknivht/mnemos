# PRELIMINARY PAGES

## COVER

DESIGN AND IMPLEMENTATION OF A PROVENANCE-AWARE MULTI-AGENT PERSONAL KNOWLEDGE MANAGEMENT AND MEMORY SYSTEM (MNEMOS)

BY

MUHAMMAD AUWAL MUHAMMAD
MAAUN/23/SWE/0072

A FINAL YEAR PROJECT REPORT SUBMITTED TO THE SCHOOL OF COMPUTING, DEPARTMENT OF SOFTWARE ENGINEERING, MARYAM ABACHA AMERICAN UNIVERSITY OF NIGERIA, KANO, IN PARTIAL FULFILMENT OF THE REQUIREMENTS FOR THE AWARD OF BACHELOR OF SCIENCE (B.Sc.) DEGREE IN SOFTWARE ENGINEERING

[MONTH, YEAR — STUDENT TO COMPLETE]

## DECLARATION

I hereby declare that this project report titled "Design and implementation of a provenance-aware multi-agent personal knowledge management and memory system (MNEMOS)" is my own original work, carried out under supervision in the Department of Software Engineering, School of Computing, Maryam Abacha American University of Nigeria, Kano. All sources of information consulted have been duly acknowledged by means of references. This work has not been submitted, in whole or in part, for any other degree or qualification of this or any other university.

MUHAMMAD AUWAL MUHAMMAD (MAAUN/23/SWE/0072)

Signature: ______________________    Date: ______________________

## CERTIFICATION

This is to certify that this project report titled "DESIGN AND IMPLEMENTATION OF A PROVENANCE-AWARE MULTI-AGENT PERSONAL KNOWLEDGE MANAGEMENT AND MEMORY SYSTEM (MNEMOS)" was written by MUHAMMAD AUWAL MUHAMMAD (MAAUN/23/SWE/0072) of the Department of Software Engineering, School of Computing, Maryam Abacha American University of Nigeria, Kano, and has been read and approved as meeting the requirements for the award of the Bachelor of Science (B.Sc.) degree in Software Engineering.

[SUPERVISOR NAME — STUDENT TO COMPLETE], Project Supervisor

Signature: ______________________    Date: ______________________

[HEAD OF DEPARTMENT NAME — STUDENT TO COMPLETE], Head of Department

Signature: ______________________    Date: ______________________

Engr. Umar Yahaya Adamu, Project Coordinator

Signature: ______________________    Date: ______________________

## DEDICATION

[DEDICATION — STUDENT TO COMPLETE. One short paragraph dedicating the work, e.g. to family or to those who supported the project.]

## ACKNOWLEDGEMENTS

[ACKNOWLEDGEMENTS — STUDENT TO COMPLETE. Express gratitude to the supervisor, the Head of Department, the Project Coordinator, the department and university, family and friends. Personal names must be supplied by the student; none are invented here.]

## ABSTRACT

Personal knowledge accumulates across files and applications, changes over time, and is increasingly queried through language-model assistants whose answers cannot readily be traced to the user's own materials. Retrieval-augmented generation grounds answers in retrieved text but offers no systematic mechanism for linking claims to sources, distinguishing current from superseded information, or reporting conflicting and insufficient evidence. This project designed, implemented and evaluated MNEMOS, a provenance-aware multi-agent personal knowledge management and memory system addressing this gap. The system ingests documents and notes into a Supabase PostgreSQL store with pgvector, records provenance at chunk level (source, version, character offsets, timestamp, revision status), retrieves evidence by hybrid semantic and lexical search fused with reciprocal rank fusion, generates claim-level answers, and verifies each claim against database-resolved passages in a separate model call. A deterministic orchestrator coordinates exactly four components; superseded passages are preserved and linked, conflicts are surfaced for user decision, and every request leaves an inspectable execution trace. Model access is configuration-driven through OpenRouter, with Google AI Studio added as a documented divergence after the free-tier OpenRouter model could not sustain structured output. Evaluation on a fixed eight-case synthetic corpus compared MNEMOS with a conventional retrieval-augmented baseline using the same model (gemini-3.1-flash-lite) and retrieval. MNEMOS achieved appropriate abstention of 1.0 against 0.0, conflict detection recall of 1.0 against 0.0, attribution precision of 0.563 against 0.0, and answer accuracy of 0.667 against 0.500, at roughly 3.3 times the prompt tokens and higher latency; one false abstention and one incomplete multi-passage answer are reported. The system passed 223 offline tests, 24 live integration tests and a full browser walkthrough. The findings show that combining provenance, revision handling and independent verification measurably improves the safety-relevant behaviours of a personal knowledge assistant on a small controlled corpus, at a stated cost, without establishing general architectural superiority.

## ABBREVIATIONS

AI — Artificial Intelligence
API — Application Programming Interface
ADR — Architecture Decision Record
AIS — Attributable to Identified Sources
CI — Continuous Integration
CPU — Central Processing Unit
DDL — Data Definition Language
DOCX — Word Open XML Document
ER — Entity Relationship
FTS — Full-Text Search
GIN — Generalized Inverted Index
HNSW — Hierarchical Navigable Small World
HTTP — Hypertext Transfer Protocol
HTTPS — Hypertext Transfer Protocol Secure
JSON — JavaScript Object Notation
JWT — JSON Web Token
LLM — Large Language Model
MAAUN — Maryam Abacha American University of Nigeria
MRR — Mean Reciprocal Rank
nDCG — Normalized Discounted Cumulative Gain
OCR — Optical Character Recognition
PDF — Portable Document Format
PKM — Personal Knowledge Management
RAG — Retrieval-Augmented Generation
RLS — Row-Level Security
RRF — Reciprocal Rank Fusion
SDK — Software Development Kit
SQL — Structured Query Language
SSD — Solid-State Drive
TLS — Transport Layer Security
UI — User Interface
URL — Uniform Resource Locator
UUID — Universally Unique Identifier
UX — User Experience
