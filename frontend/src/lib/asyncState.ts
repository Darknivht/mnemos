/**
 * Async state convention (RULES: explicit loading / error / empty states).
 * Every data-driven view models its state as this discriminated union.
 */
export type AsyncState<T> =
  | { kind: "loading" }
  | { kind: "error"; message: string; code?: string }
  | { kind: "ready"; data: T };

export const loading = { kind: "loading" } as const;

export function toErrorState(err: unknown): AsyncState<never> {
  if (err instanceof Error) {
    const code = "code" in err && typeof err.code === "string" ? err.code : undefined;
    return { kind: "error", message: err.message, code };
  }
  return { kind: "error", message: "Unknown error." };
}
