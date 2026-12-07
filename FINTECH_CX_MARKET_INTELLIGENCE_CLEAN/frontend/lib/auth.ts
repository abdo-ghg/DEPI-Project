"use client";

import { useCallback, useEffect, useState } from "react";
import type { Session } from "@/lib/types";

const KEY = "sanad.session";

export function getSession(): Session | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Session;
    if (!parsed?.user?.role) return null;
    return parsed;
  } catch {
    return null;
  }
}

export function setSession(session: Session) {
  window.localStorage.setItem(KEY, JSON.stringify(session));
  window.dispatchEvent(new Event("sanad:session"));
}

export function clearSession() {
  window.localStorage.removeItem(KEY);
  window.dispatchEvent(new Event("sanad:session"));
}

export function useSession() {
  const [session, setState] = useState<Session | null>(null);
  const [ready, setReady] = useState(false);

  const read = useCallback(() => {
    setState(getSession());
    setReady(true);
  }, []);

  useEffect(() => {
    read();
    window.addEventListener("sanad:session", read);
    window.addEventListener("storage", read);
    return () => {
      window.removeEventListener("sanad:session", read);
      window.removeEventListener("storage", read);
    };
  }, [read]);

  return { session, ready };
}
