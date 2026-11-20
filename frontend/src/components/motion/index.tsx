/**
 * Motion primitives (Redesign Stage D).
 * - Reveal: scroll-triggered staggered entry (IntersectionObserver via motion).
 * - Spotlight: cursor-responsive radial highlight on cards (pointer-safe).
 * - All respect prefers-reduced-motion; cursor effects never block clicks.
 */
import { motion, useReducedMotion } from "motion/react";
import { useRef, useState } from "react";
import type { CSSProperties, PointerEvent, ReactNode } from "react";

export function Reveal({
  children,
  delay = 0,
  y = 24,
  className,
}: {
  children: ReactNode;
  delay?: number;
  y?: number;
  className?: string;
}) {
  const reduce = useReducedMotion();
  if (reduce) return <div className={className}>{children}</div>;
  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, y }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-80px" }}
      transition={{ duration: 0.55, delay, ease: [0.2, 0, 0, 1] }}
    >
      {children}
    </motion.div>
  );
}

/**
 * Cursor spotlight: a soft radial light follows the pointer across a surface.
 * Purely decorative (pointer-events: none on the light layer); the container
 * remains fully interactive. Disabled under reduced motion.
 */
export function Spotlight({
  children,
  className,
  style,
}: {
  children: ReactNode;
  className?: string;
  style?: CSSProperties;
}) {
  const reduce = useReducedMotion();
  const ref = useRef<HTMLDivElement>(null);
  const [pos, setPos] = useState<{ x: number; y: number } | null>(null);

  const onMove = (event: PointerEvent<HTMLDivElement>) => {
    if (reduce || !ref.current) return;
    const rect = ref.current.getBoundingClientRect();
    setPos({ x: event.clientX - rect.left, y: event.clientY - rect.top });
  };

  return (
    <div
      ref={ref}
      className={className}
      style={{ position: "relative", overflow: "hidden", ...style }}
      onPointerMove={onMove}
      onPointerLeave={() => setPos(null)}
    >
      {pos && !reduce && (
        <div
          aria-hidden="true"
          style={{
            position: "absolute",
            inset: 0,
            pointerEvents: "none",
            background: `radial-gradient(420px circle at ${pos.x}px ${pos.y}px, var(--color-accent-glow), transparent 65%)`,
            transition: "opacity 200ms",
            zIndex: 0,
          }}
        />
      )}
      <div style={{ position: "relative", zIndex: 1 }}>{children}</div>
    </div>
  );
}

/** Subtle perspective tilt for showcase elements (pointer-safe, reduced-motion aware). */
export function Tilt({
  children,
  className,
  max = 5,
}: {
  children: ReactNode;
  className?: string;
  max?: number;
}) {
  const reduce = useReducedMotion();
  const ref = useRef<HTMLDivElement>(null);
  const [transform, setTransform] = useState("perspective(900px) rotateX(0deg) rotateY(0deg)");

  const onMove = (event: PointerEvent<HTMLDivElement>) => {
    if (reduce || !ref.current) return;
    const rect = ref.current.getBoundingClientRect();
    const px = (event.clientX - rect.left) / rect.width - 0.5;
    const py = (event.clientY - rect.top) / rect.height - 0.5;
    setTransform(
      `perspective(900px) rotateX(${(-py * max).toFixed(2)}deg) rotateY(${(px * max).toFixed(2)}deg)`,
    );
  };

  return (
    <div
      ref={ref}
      className={className}
      style={{ transform, transition: "transform 180ms ease-out", willChange: "transform" }}
      onPointerMove={onMove}
      onPointerLeave={() => setTransform("perspective(900px) rotateX(0deg) rotateY(0deg)")}
    >
      {children}
    </div>
  );
}
