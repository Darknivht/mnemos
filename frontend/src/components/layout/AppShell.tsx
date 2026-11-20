/**
 * Premium application shell (Redesign Stage C): refined collapsible sidebar
 * with iconography, mobile drawer, blurred sticky top bar, user profile.
 * All navigation destinations are real routes; no dead controls.
 */
import {
  Archive,
  BookOpen,
  GitBranch,
  Home,
  Menu,
  MessagesSquare,
  PanelLeftClose,
  PanelLeftOpen,
  Settings,
  X,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";

import { NAV_ITEMS } from "../../app/navigation";
import { Logo } from "../brand/Logo";
import { UserMenu } from "./UserMenu";
import styles from "./AppShell.module.css";

const NAV_ICONS: Record<string, typeof Home> = {
  "/app": Home,
  "/app/workspace": BookOpen,
  "/app/conversations": MessagesSquare,
  "/app/agents": Archive,
  "/app/memory": GitBranch,
  "/app/sources": Archive,
  "/app/settings": Settings,
};

function NavLinks({ collapsed, onNavigate }: { collapsed?: boolean; onNavigate?: () => void }) {
  return (
    <nav className={styles.nav} aria-label="Primary">
      {NAV_ITEMS.map((item) => {
        const Icon = NAV_ICONS[item.path] ?? Home;
        return (
          <NavLink
            key={item.path}
            to={item.path}
            end={item.path === "/app"}
            onClick={onNavigate}
            title={collapsed ? item.label : undefined}
            className={({ isActive }) =>
              isActive ? `${styles.navLink} ${styles.navLinkActive}` : styles.navLink
            }
          >
            <span className={styles.navIcon}>
              <Icon size={18} />
            </span>
            {!collapsed && <span className={styles.navLabel}>{item.label}</span>}
          </NavLink>
        );
      })}
    </nav>
  );
}

function Brand({ collapsed }: { collapsed?: boolean }) {
  return (
    <Link to="/app" className={styles.brand} aria-label="MNEMOS home">
      <Logo size={28} />
      {!collapsed && (
        <span className={styles.brandText}>
          <span className={styles.brandName}>MNEMOS</span>
          <span className={styles.brandTag}>knowledge workspace</span>
        </span>
      )}
    </Link>
  );
}

export function AppShell() {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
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
    item.path === "/app" ? location.pathname === "/app" : location.pathname.startsWith(item.path),
  );

  return (
    <div className={styles.shell}>
      <aside className={`${styles.sidebar} ${collapsed ? styles.sidebarCollapsed : ""}`}>
        <Brand collapsed={collapsed} />
        <NavLinks collapsed={collapsed} />
        <div className={styles.sidebarFooter}>
          <button
            type="button"
            className={styles.collapseButton}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            onClick={() => setCollapsed((value) => !value)}
          >
            {collapsed ? <PanelLeftOpen size={16} /> : <PanelLeftClose size={16} />}
            {!collapsed && <span>Collapse</span>}
          </button>
        </div>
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
                <X size={20} />
              </button>
            </div>
            <NavLinks onNavigate={() => setDrawerOpen(false)} />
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
            <Menu size={20} />
          </button>
          <span className={styles.topbarTitle}>{current?.label ?? "MNEMOS"}</span>
          <UserMenu />
        </header>
        <main className={styles.content} id="main-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
