"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useSession } from "@/lib/auth";

export default function IndexPage() {
  const router = useRouter();
  const { session, ready } = useSession();

  useEffect(() => {
    if (!ready) return;
    if (!session) {
      router.replace("/login");
      return;
    }
    router.replace(session.user.role === "staff" ? "/staff/analytics" : "/chat");
  }, [ready, session, router]);

  return <div className="min-h-screen bg-cream" />;
}
