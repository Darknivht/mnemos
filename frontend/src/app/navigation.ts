/**
 * Navigation model — single source of truth for destinations.
 * Authenticated app lives under /app; the public landing page is /.
 */
export interface NavItem {
  path: string;
  label: string;
  implemented: boolean;
  plannedPhase: string;
}

export const NAV_ITEMS: NavItem[] = [
  { path: "/app", label: "Home", implemented: true, plannedPhase: "1C" },
  {
    path: "/app/workspace",
    label: "Knowledge Workspace",
    implemented: true,
    plannedPhase: "1C (shell)",
  },
  {
    path: "/app/conversations",
    label: "Conversations",
    implemented: true,
    plannedPhase: "1C (shell)",
  },
  { path: "/app/agents", label: "Agents", implemented: true, plannedPhase: "1C (directory)" },
  {
    path: "/app/memory",
    label: "Memory & Revisions",
    implemented: true,
    plannedPhase: "Stage 4",
  },
  {
    path: "/app/sources",
    label: "Sources & Evidence",
    implemented: true,
    plannedPhase: "1C (shell)",
  },
  { path: "/app/settings", label: "Settings", implemented: true, plannedPhase: "1C" },
];
