"""Supabase infrastructure adapters (Phase 1B, ADR-009).

This package owns Supabase client construction and token verification.
Repositories (mnemos.db) use these adapters; routes and agents never build
clients or verify tokens themselves.
"""
