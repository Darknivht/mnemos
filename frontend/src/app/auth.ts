/**
 * Auth context and hook (split from the provider for fast-refresh boundaries).
 */
import type { Session, SupabaseClient } from "@supabase/supabase-js";
import { createContext, useContext } from "react";

export type AuthStatus = "unconfigured" | "loading" | "signed_out" | "signed_in";

export interface AuthContextValue {
  status: AuthStatus;
  session: Session | null;
  client: SupabaseClient | null;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (email: string, password: string, displayName: string) => Promise<void>;
  signOut: () => Promise<void>;
  resetPassword: (email: string) => Promise<void>;
}

export const AuthContext = createContext<AuthContextValue | null>(null);

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within AuthProvider");
  return context;
}
