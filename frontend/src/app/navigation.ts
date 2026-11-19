/**
 * Navigation model — single source of truth for destinations.
 * `implemented: false` areas render honest "coming in a later phase"
 * placeholders; they are never presented as working features.
 */
export interface NavItem {
  path: string;
  label: string;
  implemented: boolean;
  plannedPhase: string;
}

export const NAV_ITEMS: NavItem[] = [
  { path: "/", label: "Home", implemented: true, plannedPhase: "1C" },
  {
    path: "/workspace",
    label: "Knowledge Workspace",
    implemented: true,
    plannedPhase: "1C (shell)",
  },
  { path: "/conversations", label: "Conversations", implemented: true, plannedPhase: "1C (shell)" },
  { path: "/agents", label: "Agents", implemented: true, plannedPhase: "1C (directory)" },
  { path: "/sources", label: "Sources & Evidence", implemented: true, plannedPhase: "1C (shell)" },
  { path: "/settings", label: "Settings", implemented: true, plannedPhase: "1C" },
];
