/**
 * Frontend configuration validation tests (Phase 0 foundation).
 * Traceability: FR-064 / NFR-004 (no secrets client-side), NFR-006 (explicit status).
 */
import { describe, expect, it } from "vitest";

import { isPlaceholder, isSupabaseConfigured, readConfig } from "./config";

describe("readConfig", () => {
  it("provides safe defaults when nothing is set", () => {
    const config = readConfig({});
    expect(config.supabaseUrl).toBe("");
    expect(config.supabaseAnonKey).toBe("");
    expect(config.apiBasePath).toBe("/api");
    expect(isSupabaseConfigured(config)).toBe(false);
  });

  it("trims whitespace and trailing slashes from the Supabase URL", () => {
    const config = readConfig({ VITE_SUPABASE_URL: " https://abc.supabase.co/ " });
    expect(config.supabaseUrl).toBe("https://abc.supabase.co");
  });
});

describe("isPlaceholder", () => {
  it.each(["", "  ", "your-anon-key", "PLACEHOLDER", "replace-me"])(
    "treats %j as a placeholder",
    (value) => {
      expect(isPlaceholder(value)).toBe(true);
    },
  );

  it("accepts a real-looking key", () => {
    expect(isPlaceholder("eyJhbGciOiJIUzI1NiJ9.test.signature")).toBe(false);
  });
});

describe("isSupabaseConfigured", () => {
  it("is false for placeholder credentials from .env.example", () => {
    const config = readConfig({
      VITE_SUPABASE_URL: "https://your-project-ref.supabase.co",
      VITE_SUPABASE_ANON_KEY: "your-anon-key",
    });
    expect(isSupabaseConfigured(config)).toBe(false);
  });

  it("is false for a non-https URL", () => {
    const config = readConfig({
      VITE_SUPABASE_URL: "http://abc.supabase.co",
      VITE_SUPABASE_ANON_KEY: "eyJhbGciOiJIUzI1NiJ9.test.signature",
    });
    expect(isSupabaseConfigured(config)).toBe(false);
  });

  it("is true for real-looking values", () => {
    const config = readConfig({
      VITE_SUPABASE_URL: "https://abcdefgh.supabase.co",
      VITE_SUPABASE_ANON_KEY: "eyJhbGciOiJIUzI1NiJ9.test.signature",
    });
    expect(isSupabaseConfigured(config)).toBe(true);
  });
});
