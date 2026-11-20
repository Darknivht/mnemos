/**
 * User identity area (Phase 1B/1C): real session state only.
 * Signed out → sign-in link. Unconfigured → honest neutral state.
 */
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import { useAuth } from "../../app/auth";
import styles from "./UserMenu.module.css";

function initials(name: string): string {
  return (
    name
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part[0]?.toUpperCase() ?? "")
      .join("") || "?"
  );
}

export function UserMenu() {
  const { status, session, signOut } = useAuth();
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onPointer = (event: PointerEvent) => {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("pointerdown", onPointer);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("pointerdown", onPointer);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  if (status === "unconfigured" || status === "loading") {
    return (
      <span className={styles.identity} title="Supabase authentication is not configured">
        {status === "loading" ? "…" : "Local mode"}
      </span>
    );
  }

  if (status === "signed_out" || !session) {
    return (
      <Link to="/signin" className={styles.signIn}>
        Sign in
      </Link>
    );
  }

  const displayName =
    (session.user.user_metadata as { display_name?: string }).display_name ??
    session.user.email ??
    "User";

  return (
    <div className={styles.menu} ref={rootRef}>
      <button
        type="button"
        className={styles.trigger}
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen((value) => !value)}
      >
        <span className={styles.avatar} aria-hidden="true">
          {initials(displayName)}
        </span>
        <span>{displayName}</span>
      </button>
      {open && (
        <div className={styles.dropdown} role="menu">
          <span className={styles.identity}>{session.user.email}</span>
          <Link
            to="/app/settings"
            className={styles.item}
            role="menuitem"
            onClick={() => setOpen(false)}
          >
            Settings
          </Link>
          <button
            type="button"
            className={styles.item}
            role="menuitem"
            onClick={() => {
              setOpen(false);
              void signOut();
            }}
          >
            Sign out
          </button>
        </div>
      )}
    </div>
  );
}
