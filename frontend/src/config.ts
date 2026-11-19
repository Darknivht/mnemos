/**
 * Frontend environment configuration.
 *
 * Only VITE_-prefixed variables are exposed to the browser by Vite.
 * SECURITY RULE: never add server-side secrets (Supabase service key,
 * OpenRouter API key) to VITE_ variables — they would ship in the bundle.
 * The OpenRouter key never reaches the frontend at all; model calls are
 * made exclusively by the backend (FR-064, NFR-004).
 */

export interface FrontendConfig {
  /** Supabase project URL (public). Empty means "not configured". */
  supabaseUrl: string;
  /** Supabase anon/publishable key (public by design; protected by RLS). */
  supabaseAnonKey: string;
  /** Backend API base path. "" = same-origin (dev proxy handles /api and /health). */
  apiBasePath: string;
}

const PLACEHOLDER_MARKERS = ["placeholder", "your-", "changeme", "replace-me", "example"];

export function isPlaceholder(value: string): boolean {
  const v = value.trim().toLowerCase();
  return v.length === 0 || PLACEHOLDER_MARKERS.some((m) => v.includes(m));
}

export function readConfig(env: Record<string, string | undefined>): FrontendConfig {
  return {
    supabaseUrl: (env.VITE_SUPABASE_URL ?? "").trim().replace(/\/+$/, ""),
    supabaseAnonKey: (env.VITE_SUPABASE_ANON_KEY ?? "").trim(),
    apiBasePath: (env.VITE_API_BASE_PATH ?? "").trim().replace(/\/+$/, ""),
  };
}

export function isSupabaseConfigured(config: FrontendConfig): boolean {
  return (
    config.supabaseUrl.startsWith("https://") &&
    !isPlaceholder(config.supabaseUrl) &&
    !isPlaceholder(config.supabaseAnonKey)
  );
}

export const config: FrontendConfig = readConfig(
  import.meta.env as unknown as Record<string, string | undefined>,
);
