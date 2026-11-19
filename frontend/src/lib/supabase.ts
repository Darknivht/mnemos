/**
 * Supabase browser client factory.
 *
 * Phase 0: factory only — no auth flows, no data access. The browser client
 * uses ONLY the public anon/publishable key and is protected by Row Level
 * Security. The service-role key must never appear in frontend code.
 */
import { createClient, type SupabaseClient } from "@supabase/supabase-js";

import { isSupabaseConfigured, type FrontendConfig } from "../config";

export function createSupabaseBrowserClient(config: FrontendConfig): SupabaseClient | null {
  if (!isSupabaseConfigured(config)) {
    return null;
  }
  return createClient(config.supabaseUrl, config.supabaseAnonKey);
}
