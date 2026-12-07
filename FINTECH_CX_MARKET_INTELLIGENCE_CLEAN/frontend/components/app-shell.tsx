"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useMemo } from "react";
import {
  IconArrowUpRight,
  IconCheck,
  IconDoc,
  IconGlobe,
  IconInbox,
  IconList,
  IconLogout,
  IconMarket,
  IconServer,
  IconShield,
  IconSpark,
  IconStar,
  IconWallet,
} from "@/components/icons";
import { api, num, pick, str } from "@/lib/api";
import { clearSession, useSession } from "@/lib/auth";
import { useResource } from "@/lib/use-resource";

type NavItem = { href: string; label: string; icon: typeof IconInbox; badge?: string };

const customerNav: NavItem[] = [
  { href: "/chat", label: "Support chat", icon: IconInbox },
  { href: "/installments", label: "Instalments", icon: IconWallet },
  { href: "/feedback", label: "Rate the service", icon: IconStar },
];

const staffNav: NavItem[] = [
  { href: "/staff/chat", label: "Support chat", icon: IconInbox },
  { href: "/staff/review-queue", label: "Review queue", icon: IconCheck, badge: "6" },
  { href: "/staff/tickets/analyze", label: "Ticket analyzer", icon: IconSpark },
  { href: "/staff/knowledge-base", label: "Knowledge base", icon: IconDoc },
  { href: "/staff/analytics", label: "Analytics", icon: IconMarket },
  { href: "/staff/market", label: "Market", icon: IconGlobe },
  { href: "/staff/transactions", label: "Transactions", icon: IconList },
];

const crumb = (path: string) => {
  const parts = path.split("/").filter(Boolean);
  const last = parts[parts.length - 1] ?? "overview";
  const label = last
    .replace(/-/g, " ")
    .replace(/^./, (c) => c.toUpperCase());
  const area = path.startsWith("/staff") ? "Staff" : "Customer";
  return `${area} · ${label}`;
};

export function AppShell({ children }: { children: React.ReactNode }) {
  const { session, ready } = useSession();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (!ready) return;
    if (!session) {
      router.replace("/login");
      return;
    }
    if (session.user.role === "client" && pathname.startsWith("/staff")) {
      router.replace("/chat");
    }
    if (session.user.role === "staff" && ["/chat", "/installments", "/feedback"].includes(pathname)) {
      router.replace("/staff/chat");
    }
  }, [ready, session, pathname, router]);

  const nav = useMemo(() => (session?.user.role === "staff" ? staffNav : customerNav), [session]);

  const health = useResource(
    () => api.health(),
    (raw) => {
      const status = str(raw, ["status", "state", "message"], "");
      const ok = pick(raw, ["ok"]) === true || /ok|healthy|up/i.test(status);
      return {
        ok,
        label: ok ? "API connected" : status || "API answered",
        detail: str(raw, ["service", "version", "detail"], ""),
      };
    },
    { ok: false, label: "API offline", detail: "" },
  );

  const provider = useResource(
    () => api.providerStatus(),
    (raw) => ({
      mode: str(raw, ["mode", "provider", "ai_provider"], "unknown"),
      model: str(raw, ["model", "model_name", "deployment"], ""),
      live: pick(raw, ["is_live", "live", "real"]) === true,
      notes: str(raw, ["notes", "detail"], ""),
    }),
    { mode: "unreachable", model: "", live: false, notes: "" },
  );

  if (!ready || !session) {
    return <div className="min-h-screen bg-cream" />;
  }

  const isStaff = session.user.role === "staff";

  return (
    <div className="flex min-h-screen bg-cream lg:min-w-[1280px]">
      <aside className="sticky top-0 flex h-screen w-[256px] shrink-0 flex-col border-r border-hair bg-cream">
        <div className="flex h-[78px] items-center px-7">
          <span className="text-[26px] font-semibold leading-none tracking-[-0.04em]">Sanad</span>
          <span className="ml-2 mt-[3px] text-[10px] font-medium uppercase tracking-[0.16em] text-mist">
            {isStaff ? "staff" : "client"}
          </span>
        </div>

        <div className="px-4">
          <div className="border border-line bg-sand/60 px-3 py-2.5">
            <p className="text-[12.5px] font-medium leading-4">
              {isStaff ? "Operations desk" : "Nuqta Finance"}
            </p>
            <p className="mt-0.5 text-[10.5px] leading-4 text-mist">
              {isStaff ? "Copilot, queue and analytics" : "Your plans and support"}
            </p>
          </div>
        </div>

        <nav className="mt-6 flex flex-col gap-0.5 px-3">
          {nav.map((item) => {
            const active =
              pathname === item.href ||
              (item.href !== "/staff/chat" && pathname.startsWith(`${item.href}/`));
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`group flex h-[44px] items-center gap-3 px-3 text-[14px] transition-colors ${
                  active ? "bg-beige font-medium text-ink" : "text-ash hover:text-ink"
                }`}
              >
                <Icon size={18} className={active ? "text-purple" : "text-purple/55 group-hover:text-purple"} />
                <span className="flex-1 truncate">{item.label}</span>
                {item.badge ? (
                  <span className="num text-[10.5px] text-mist">{item.badge}</span>
                ) : null}
              </Link>
            );
          })}
        </nav>

        <div className="mt-auto px-4 pb-5">
          <div className="mb-4 bg-yellow px-4 py-3.5">
            <p className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-[0.1em]">
              <IconShield size={13} />
              Grounded only
            </p>
            <p className="mt-1.5 text-[11px] leading-[15px] text-ink/75">
              A reply ships only with a policy chunk behind it. Everything else goes to the queue.
            </p>
            <Link href="/staff/review-queue" className="mt-2.5 flex items-center gap-1 text-[11px] font-medium">
              Open the queue
              <IconArrowUpRight size={12} />
            </Link>
          </div>

          <div className="flex items-center gap-2.5 border-t border-hair pt-4">
            <span className="grid h-9 w-9 place-items-center rounded-full bg-ink text-[11px] font-medium text-cream">
              {session.user.name
                .split(" ")
                .map((p) => p[0])
                .join("")
                .slice(0, 2)
                .toUpperCase()}
            </span>
            <span className="min-w-0 flex-1">
              <span className="block truncate text-[12.5px] font-medium leading-4">{session.user.name}</span>
              <span className="block truncate text-[10.5px] leading-4 text-mist">
                {isStaff ? "Staff" : "Customer"} · {session.demo ? "demo session" : "signed in"}
              </span>
            </span>
            <button
              onClick={async () => {
                try {
                  await api.logout();
                } catch {
                  // Ignore API logout errors and always clear local session state.
                }
                clearSession();
                router.replace("/login");
              }}
              aria-label="Sign out"
              className="text-mist transition-colors hover:text-ink"
            >
              <IconLogout size={16} />
            </button>
          </div>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-[72px] items-center gap-6 border-b border-hair px-10">
          <p className="text-[12px] text-mist">{crumb(pathname)}</p>
          <div className="ml-auto flex items-center gap-2.5">
            <span
              className="flex items-center gap-2 border border-line px-2.5 py-[6px] text-[11.5px] text-graphite"
              title={health.data.detail}
            >
              <span className={`dot ${health.data.ok ? "bg-purple" : "bg-flame"}`} />
              {health.data.label}
            </span>
            <span className="flex items-center gap-2 border border-line px-2.5 py-[6px] text-[11.5px] text-graphite">
              <IconServer size={12} className="text-mist" />
              <span className="text-mist">AI</span>
              {provider.data.mode}
              {provider.data.model ? (
                <span className="font-mono text-[10.5px] text-mist">{provider.data.model}</span>
              ) : null}
            </span>
            <span className="ml-1 text-[11px] text-mist">{session.demo ? "demo session" : "signed in"}</span>
          </div>
        </header>

        <main className="flex-1 px-10 pb-14 pt-7">{children}</main>
      </div>
    </div>
  );
}
