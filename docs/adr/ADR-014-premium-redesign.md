# ADR-014 — Premium product redesign: dark-first identity, motion, selected 3D

- **Date:** 2026-11-20
- **Status:** Accepted (Redesign milestone)

## Context

The Phase 1–4 application was functionally complete but visually average: no
public landing page, a utilitarian shell, no motion identity. The directive
requires a premium, distinctive product experience while preserving all
working functionality and backend contracts.

## Decision

1. **Identity:** dark-first deep-charcoal surfaces with a restrained luminous
   teal accent ("mnemos green"), delicate borders, layered depth. Original
   brand mark (memory core + orbiting evidence nodes). Complementary light
   theme retained via the existing ThemeProvider.
2. **Public landing page at `/`**; authenticated app moved to `/app/*`.
   Landing: hero with living 3D knowledge network, interactive labelled
   pipeline demonstration, varied feature layouts, agent showcase, evidence
   and memory sections, CTA + footer. Demonstrations are explicitly labelled
   illustrative — never implied as live execution.
3. **Toolset (small, coherent):** `motion` (one animation engine: scroll
   reveals, micro-interactions), `lucide-react` (icons), `@babylonjs/core`
   (one lazy-loaded hero scene). Babylon chosen over Three.js for its
   built-in GlowLayer and concise scene API; deep imports keep the bundle
   tree-shaken (~1.9 MB gzip total across lazy chunks, loaded only on the
   landing hero). No GSAP (no complex timeline need), no second engine.
4. **Motion primitives:** Reveal (staggered scroll entry), Spotlight
   (cursor radial light, pointer-events:none), Tilt (subtle perspective).
   All respect prefers-reduced-motion; cursor effects never block clicks.
5. **3D discipline:** one scene, lazy-loaded, IntersectionObserver-paused,
   disposed on unmount, static SVG fallback for reduced-motion/no-WebGL,
   canvas removed from tab order. Not loaded on app pages.
6. **Shell redesign:** collapsible icon sidebar, blurred sticky topbar,
   mobile drawer, real navigation only. Dashboard loads real data (sources,
   conversations, conflicts) with exceptional empty states; no fabricated
   statistics. Sign-in becomes a split brand/form experience.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Three.js / R3F | Equivalent capability; Babylon's GlowLayer + deep imports gave a smaller, simpler scene for this use |
| GSAP + motion | Two engines without a timeline need; violates coherent-toolset rule |
| CSS-only animation | Insufficient for scroll choreography and spring micro-interactions |
| Keep app at `/` | No room for a public landing page; `/app` split is clean and preserves contracts |

## Consequences

- Landing bundle is heavier but lazy; app pages unaffected.
- All backend contracts, auth, APIs unchanged; routes relocated only.
- Accessibility: main landmark, canvas tabindex −1, contrast tokens ≥4.5:1
  verified; Lighthouse best-practices 100.

## Verification

51 frontend tests (incl. new landing tests), 194 backend tests unchanged and
passing; lint/types/build clean; responsive checked at 1440/1024/768/390/360
(no overflow); live browser checks of hero WebGL, nav, dashboard, agents.
