# ADR-008 — Design system foundation: CSS Modules + design tokens

- **Date:** 2026-11-19
- **Status:** Accepted (Phase 1A)

## Context

Phase 1A requires a polished, restrained design foundation (tokens, themes,
breakpoints, accessible controls) without unnecessary dependencies or generic
AI-dashboard styling. The stack is React 19 + Vite 7.

## Decision

1. **CSS Modules** for component styles (Vite-native, zero dependencies,
   scoped class names, no runtime cost).
2. **Design tokens** as CSS custom properties in `src/styles/tokens.css`:
   colour (semantic roles), typography, 4px spacing scale, radius, borders,
   shadows, motion durations/easing, layout dimensions, touch-target size.
3. **Light/dark/system themes** via `[data-theme]` on `<html>`, a small
   ThemeProvider with localStorage persistence and `prefers-color-scheme`
   tracking. No flash: preference read before first paint of the provider.
4. **Breakpoint contract** (mobile-first): 480 / 768 / 1024 / 1440 px,
   documented in tokens.css (custom properties cannot be used in media
   queries, so the values are the contract).
5. **Accessibility defaults**: `:focus-visible` rings, 44px touch targets,
   `prefers-reduced-motion` collapse, `.sr-only` utility, semantic landmarks.
6. **UI primitives** in `src/components/ui/`: Button, Badge, Spinner,
   EmptyState, ErrorState — honest states only, no decorative effects.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Tailwind CSS | Utility-class density hurts readability for a small team; extra build dependency; tokens+modules achieve the same with less |
| CSS-in-JS (styled-components/emotion) | Runtime cost, React-19 compatibility churn, extra dependency |
| Component library (MUI/Chakra/shadcn) | Heavy visual opinion + dependency surface; MNEMOS needs a restrained custom identity, and shadcn-style copying can come later if useful |
| Single global stylesheet | Class collisions and duplicated styles as the app grows |

## Consequences

- Zero new runtime dependencies for styling; build stays fast.
- Theme switching is a data attribute; tokens keep contrast consistent.
- Risk: manual responsive discipline (no utility framework) — mitigated by
  the documented breakpoint contract and layout primitives.

**Replaceability:** tokens are plain CSS variables; a future utility framework
could consume them unchanged.

## Verification

Phase 1A: ThemeProvider tests (persistence, resolved theme), AppShell tests
(nav, drawer, Escape), production build includes compiled modules; visual
identity reviewed in Phase 1C responsive checks.
