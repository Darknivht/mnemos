/**
 * Sign in / sign up (Phase 1B). Real Supabase auth flows; when Supabase is
 * not configured the page states that honestly instead of faking a login.
 */
import { Check } from "lucide-react";
import { useState } from "react";
import type { FormEvent } from "react";
import { Link, Navigate } from "react-router-dom";

import { useAuth } from "../app/auth";
import { Wordmark } from "../components/brand/Logo";
import { Button } from "../components/ui/Button";
import { ErrorState } from "../components/ui/ErrorState";
import styles from "./SignInPage.module.css";

export default function SignInPage() {
  const { status, signIn, signUp, resetPassword } = useAuth();
  const [mode, setMode] = useState<"signin" | "signup" | "reset">("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  if (status === "signed_in") {
    return <Navigate to="/app" replace />;
  }

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      if (mode === "signin") {
        await signIn(email, password);
      } else if (mode === "reset") {
        await resetPassword(email);
        setNotice("If that email has an account, a password reset link has been sent.");
        setMode("signin");
      } else {
        await signUp(email, password, displayName);
        setNotice(
          "Account created. If email confirmation is enabled on the project, confirm your email, then sign in.",
        );
        setMode("signin");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className={styles.page}>
      <aside className={styles.brandPanel}>
        <Wordmark />
        <p className={styles.brandQuote}>Your knowledge deserves more than a search bar.</p>
        <ul className={styles.brandPoints}>
          <li>
            <Check size={16} /> Evidence-backed answers from your own documents
          </li>
          <li>
            <Check size={16} /> Revision-aware memory — history is never erased
          </li>
          <li>
            <Check size={16} /> Claim-level verification, conflicts surfaced
          </li>
          <li>
            <Check size={16} /> Private workspaces with row-level security
          </li>
        </ul>
      </aside>
      <main className={styles.formPanel}>
        <div className={styles.formCard}>
          <Link to="/" className={styles.backLink}>
            ← Back to home
          </Link>
          <h1 className={styles.formTitle}>
            {mode === "signin"
              ? "Sign in"
              : mode === "signup"
                ? "Create account"
                : "Reset password"}
          </h1>
          <p className={styles.formSub}>
            MNEMOS uses Supabase authentication. Your knowledge stays scoped to your account.
          </p>

          {status === "unconfigured" ? (
            <p className={styles.notice} role="status">
              Supabase is not configured yet. Set <code>VITE_SUPABASE_URL</code> and{" "}
              <code>VITE_SUPABASE_ANON_KEY</code> in <code>frontend/.env.local</code> (see
              docs/SUPABASE.md). Authentication will activate once a project is connected.
            </p>
          ) : (
            <form className={styles.form} onSubmit={handleSubmit}>
              {error && <ErrorState message={error} />}
              {notice && (
                <p className={styles.notice} role="status">
                  {notice}
                </p>
              )}
              {mode === "signup" && (
                <div className={styles.field}>
                  <label className={styles.label} htmlFor="display-name">
                    Display name
                  </label>
                  <input
                    id="display-name"
                    className={styles.input}
                    value={displayName}
                    onChange={(e) => setDisplayName(e.target.value)}
                    maxLength={120}
                    autoComplete="name"
                  />
                </div>
              )}
              <div className={styles.field}>
                <label className={styles.label} htmlFor="email">
                  Email
                </label>
                <input
                  id="email"
                  className={styles.input}
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  autoComplete="email"
                />
              </div>
              {mode !== "reset" && (
                <div className={styles.field}>
                  <label className={styles.label} htmlFor="password">
                    Password
                  </label>
                  <input
                    id="password"
                    className={styles.input}
                    type="password"
                    required
                    minLength={8}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    autoComplete={mode === "signin" ? "current-password" : "new-password"}
                  />
                </div>
              )}
              <Button type="submit" disabled={busy}>
                {busy
                  ? "Working…"
                  : mode === "signin"
                    ? "Sign in"
                    : mode === "signup"
                      ? "Create account"
                      : "Send reset link"}
              </Button>
              <button
                type="button"
                className={styles.switch}
                onClick={() => {
                  setMode(mode === "signin" ? "signup" : "signin");
                  setError(null);
                  setNotice(null);
                }}
              >
                {mode === "signin"
                  ? "Need an account? Create one"
                  : "Already have an account? Sign in"}
              </button>
              {mode === "signin" && (
                <button
                  type="button"
                  className={styles.switch}
                  onClick={() => {
                    setMode("reset");
                    setError(null);
                    setNotice(null);
                  }}
                >
                  Forgot your password?
                </button>
              )}
            </form>
          )}
        </div>
      </main>
    </div>
  );
}
