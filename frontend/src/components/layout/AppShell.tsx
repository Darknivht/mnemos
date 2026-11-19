/**
 * Application shell: persistent sidebar (≥1024px), mobile drawer, sticky
 * top bar, bounded content region. Phase 1A establishes the layout; the
 * user profile area and real navigation destinations are wired in 1B/1C.
 */
import { useEffect, useRef, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";

import { NAV_ITEMS } from "../../app/navigation";
import { Badge } from "../ui/Badge";
import styles from "./AppShell.module.css";

function NavLinks({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <nav className={styles.nav} aria-label="Primary">
      {NAV_ITEMS.map((item) => (
        <NavLink
          key={item.path}
          to={item.path}
          end={item.path === "/"}
          onClick={onNavigate}
          className={({ isActive }) =>
            isActive ? `${styles.navLink} ${styles.navLinkActive}` : styles.navLink
          }
        >
          <span>{item.label}</span>
        </NavLink>
      ))}
    </nav>
  );
}

function Brand() {
  return (
    <div className={styles.brand}>
      <span className={styles.brandName}>MNEMOS</span>
      <span className={styles.brandTag}>knowledge workspace</span>
    </div>
  );
}

export function AppShell() {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const location = useLocation();
  const menuButtonRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!drawerOpen) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setDrawerOpen(false);
        menuButtonRef.current?.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [drawerOpen]);

  const current = NAV_ITEMS.find((item) =>
    item.path === "/" ? location.pathname === "/" : location.pathname.startsWith(item.path),
  );

  return (
    <div className={styles.shell}>
      <aside className={styles.sidebar}>
        <Brand />
        <NavLinks />
        <Badge tone="neutral">Phase 1 — foundation</Badge>
      </aside>

      {drawerOpen && (
        <>
          <div
            className={styles.drawerOverlay}
            onClick={() => setDrawerOpen(false)}
            aria-hidden="true"
          />
          <div className={styles.drawer} role="dialog" aria-modal="true" aria-label="Navigation">
            <div className={styles.drawerHeader}>
              <Brand />
              <button
                type="button"
                className={styles.menuButton}
                aria-label="Close navigation"
                onClick={() => {
                  setDrawerOpen(false);
                  menuButtonRef.current?.focus();
                }}
              >
                ✕
              </button>
            </div>
            <NavLinks onNavigate={() => setDrawerOpen(false)} />
            <Badge tone="neutral">Phase 1 — foundation</Badge>
          </div>
        </>
      )}

      <div className={styles.main}>
        <header className={styles.topbar}>
          <button
            ref={menuButtonRef}
            type="button"
            className={styles.menuButton}
            aria-label="Open navigation"
            aria-expanded={drawerOpen}
            onClick={() => setDrawerOpen(true)}
          >
            ☰
          </button>
          <span className={styles.topbarTitle}>{current?.label ?? "MNEMOS"}</span>
          {/* User profile area is wired in Phase 1B/1C. */}
          <span aria-hidden="true" />
        </header>
        <main className={styles.content} id="main-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
