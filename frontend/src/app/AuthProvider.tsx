/**
 * Supabase auth session management (Phase 1B).
 *
 * The browser client uses ONLY the public anon key; every data access is
 * RLS-enforced. Session state is sourced from supabase-js (persisted,
 * auto-refreshed) — never from manually stored user ids.
 */
import type { Session } from "@supabase/supabase-js";
import { useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";

import { config } from "../config";
import { setUnauthorizedHandler } from "../lib/api";
import { createSupabaseBrowserClient } from "../lib/supabase";
import { AuthContext, type AuthContextValue, type AuthStatus } from "./auth";

export function AuthProvider({ children }: { children: ReactNode }) {
  const client = useMemo(() => createSupabaseBrowserClient(config), []);
  const [session, setSession] = useState<Session | null>(null);
  const [initializing, setInitializing] = useState(client !== null);

  // Graceful session-expiry handling (gap G14): when an authenticated API
  // call returns 401, drop the local session so the UI returns to sign-in
  // instead of showing raw errors. supabase-js also emits SIGNED_OUT on
  // refresh failure, which the subscription below already handles.
  useEffect(() => {
    if (!client) return;
    setUnauthorizedHandler(() => {
      void client.auth.signOut().catch(() => undefined);
      setSession(null);
    });
    return () => setUnauthorizedHandler(null);
  }, [client]);

  useEffect(() => {
    if (!client) return;
    let active = true;
    client.auth
      .getSession()
      .then(({ data }) => {
        if (active) {
          setSession(data.session);
          setInitializing(false);
        }
      })
      .catch(() => {
        if (active) setInitializing(false);
      });
    const { data: subscription } = client.auth.onAuthStateChange((_event, next) => {
      if (active) setSession(next);
    });
    return () => {
      active = false;
      subscription.subscription.unsubscribe();
    };
  }, [client]);

  const value = useMemo<AuthContextValue>(() => {
    const status: AuthStatus = !client
      ? "unconfigured"
      : initializing
        ? "loading"
        : session
          ? "signed_in"
          : "signed_out";
    return {
      status,
      session,
      client,
      signIn: async (email, password) => {
        if (!client) throw new Error("Supabase is not configured.");
        const { error } = await client.auth.signInWithPassword({ email, password });
        if (error) throw new Error(error.message);
      },
      signUp: async (email, password, displayName) => {
        if (!client) throw new Error("Supabase is not configured.");
        const { error } = await client.auth.signUp({
          email,
          password,
          options: { data: { display_name: displayName } },
        });
        if (error) throw new Error(error.message);
      },
      signOut: async () => {
        if (!client) throw new Error("Supabase is not configured.");
        const { error } = await client.auth.signOut();
        if (error) throw new Error(error.message);
      },
      resetPassword: async (email) => {
        if (!client) throw new Error("Supabase is not configured.");
        const { error } = await client.auth.resetPasswordForEmail(email, {
          redirectTo: `${window.location.origin}/signin`,
        });
        if (error) throw new Error(error.message);
      },
    };
  }, [client, initializing, session]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
