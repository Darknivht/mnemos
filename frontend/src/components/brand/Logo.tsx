/**
 * MNEMOS brand mark: an abstract "memory node" — a core with orbiting
 * evidence points. Original identity, not a generic chatbot glyph.
 */
export function Logo({ size = 28, className }: { size?: number; className?: string }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 32 32"
      fill="none"
      className={className}
      aria-hidden="true"
    >
      <circle cx="16" cy="16" r="5" fill="var(--color-accent)" />
      <circle
        cx="16"
        cy="16"
        r="10.5"
        stroke="var(--color-accent)"
        strokeOpacity="0.45"
        strokeWidth="1.4"
      />
      <circle cx="16" cy="5.5" r="2.1" fill="var(--color-node-evidence)" />
      <circle cx="26" cy="21" r="2.1" fill="var(--color-node-agent)" />
      <circle cx="6" cy="21" r="2.1" fill="var(--color-node-note)" />
      <path
        d="M16 10.5V7.6M20.6 18.6l3.6 1.6M11.4 18.6l-3.6 1.6"
        stroke="var(--color-accent)"
        strokeOpacity="0.6"
        strokeWidth="1.2"
      />
    </svg>
  );
}

export function Wordmark({ className }: { className?: string }) {
  return (
    <span
      className={className}
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: "0.5rem",
        fontWeight: 700,
        letterSpacing: "0.06em",
        fontSize: "1.05rem",
        color: "var(--color-text)",
      }}
    >
      <Logo size={26} />
      MNEMOS
    </span>
  );
}
