"use client";

import { useCallback, useEffect, useState } from "react";

export type Source = "loading" | "api" | "demo";

export type Resource<T> = {
  data: T;
  source: Source;
  error?: string;
  reload: () => void;
};

/**
 * Loads one endpoint, normalises it, and falls back to the seeded demo payload when the
 * request fails so every screen still renders without a backend.
 */
export function useResource<T>(
  load: () => Promise<unknown>,
  normalize: (raw: unknown) => T,
  fallback: T,
  deps: unknown[] = [],
): Resource<T> {
  const [state, setState] = useState<{ data: T; source: Source; error?: string }>({
    data: fallback,
    source: "loading",
  });
  const [nonce, setNonce] = useState(0);

  const reload = useCallback(() => setNonce((n) => n + 1), []);

  useEffect(() => {
    let alive = true;
    setState((s) => ({ ...s, source: "loading" }));
    load()
      .then((raw) => {
        if (!alive) return;
        const data = normalize(raw);
        setState({ data, source: "api" });
      })
      .catch((error: Error) => {
        if (!alive) return;
        setState({ data: fallback, source: "demo", error: error.message });
      });
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, nonce]);

  return { ...state, reload };
}
