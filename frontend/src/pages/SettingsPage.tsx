/**
 * Settings (Phase 1C): real, working preferences only — theme selection and
 * account actions. No fake settings that do nothing.
 */
import { useAuth } from "../app/auth";
import { useTheme } from "../app/theme";
import type { ThemePreference } from "../app/theme";
import { PageHeader } from "../components/layout/PageHeader";
import { Button } from "../components/ui/Button";
import styles from "./SettingsPage.module.css";

const THEME_OPTIONS: { value: ThemePreference; label: string }[] = [
  { value: "light", label: "Light" },
  { value: "dark", label: "Dark" },
  { value: "system", label: "System" },
];

export default function SettingsPage() {
  const { preference, setPreference } = useTheme();
  const { status, session, signOut } = useAuth();

  return (
    <>
      <PageHeader title="Settings" description="Application preferences and account." />
      <div className={styles.sections}>
        <section aria-labelledby="appearance-heading">
          <h2 id="appearance-heading">Appearance</h2>
          <div className={styles.row}>
            <div>
              <span className={styles.rowLabel}>Theme</span>
              <p className={styles.rowHint}>
                Applies immediately and is remembered on this device.
              </p>
            </div>
            <div className={styles.themeOptions} role="radiogroup" aria-label="Theme">
              {THEME_OPTIONS.map((option) => (
                <button
                  key={option.value}
                  type="button"
                  role="radio"
                  aria-checked={preference === option.value}
                  className={`${styles.themeOption} ${preference === option.value ? styles.themeOptionActive : ""}`}
                  onClick={() => setPreference(option.value)}
                >
                  {option.label}
                </button>
              ))}
            </div>
          </div>
        </section>

        <section aria-labelledby="account-heading">
          <h2 id="account-heading">Account</h2>
          <div className={styles.row}>
            <div>
              <span className={styles.rowLabel}>
                {status === "signed_in" && session
                  ? (session.user.email ?? "Signed in")
                  : status === "unconfigured"
                    ? "Supabase not configured"
                    : "Not signed in"}
              </span>
              <p className={styles.rowHint}>
                {status === "signed_in"
                  ? "Your session is managed by Supabase authentication."
                  : "Connect Supabase and sign in to use private workspaces."}
              </p>
            </div>
            {status === "signed_in" && (
              <Button variant="secondary" onClick={() => void signOut()}>
                Sign out
              </Button>
            )}
          </div>
        </section>
      </div>
    </>
  );
}
