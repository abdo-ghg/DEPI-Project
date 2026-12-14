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
import { usePreferences } from "@/lib/preferences";
import { useResource } from "@/lib/use-resource";

type NavItem = { href: string; labelAr: string; labelEn: string; icon: typeof IconInbox; badge?: string };

const customerNav: NavItem[] = [
  { href: "/marketplace", labelAr: "المتجر والعروض", labelEn: "Marketplace", icon: IconSpark },
  { href: "/chat", labelAr: "المساعد الذكي", labelEn: "Support & Sales AI", icon: IconInbox },
  { href: "/installments", labelAr: "الأقساط وحاسبة السداد", labelEn: "Instalments", icon: IconWallet },
  { href: "/feedback", labelAr: "تقييم الخدمة", labelEn: "Rate service", icon: IconStar },
];

const merchantNav: NavItem[] = [
  { href: "/merchant", labelAr: "بوابة التاجر والعروض", labelEn: "Merchant Portal", icon: IconMarket },
];

const staffNav: NavItem[] = [
  { href: "/staff/chat", labelAr: "المحادثة الذكية", labelEn: "Support chat", icon: IconInbox },
  { href: "/installments", labelAr: "حاسبة الأقساط", labelEn: "Instalments", icon: IconWallet },
  { href: "/merchant", labelAr: "بوابة التجار", labelEn: "Merchant Portal", icon: IconMarket },
  { href: "/staff/review-queue", labelAr: "طابور المراجعة", labelEn: "Review queue", icon: IconCheck },
  { href: "/staff/tickets/analyze", labelAr: "تحليل التذاكر", labelEn: "Ticket analyzer", icon: IconSpark },
  { href: "/staff/knowledge-base", labelAr: "قاعدة المعرفة", labelEn: "Knowledge base", icon: IconDoc },
  { href: "/staff/analytics", labelAr: "التحليلات والأرباح", labelEn: "Analytics", icon: IconMarket },
  { href: "/staff/market", labelAr: "مؤشرات السوق", labelEn: "Market", icon: IconGlobe },
  { href: "/staff/transactions", labelAr: "سجل المعاملات", labelEn: "Transactions", icon: IconList },
];

const CRUMB_MAP: Record<string, { ar: string; en: string }> = {
  marketplace: { ar: "المتجر والعروض", en: "Marketplace" },
  merchant: { ar: "بوابة التاجر", en: "Merchant Portal" },
  chat: { ar: "المساعد الذكي", en: "Support & Sales AI" },
  installments: { ar: "الأقساط وحاسبة السداد", en: "Instalments" },
  feedback: { ar: "تقييم الخدمة", en: "Feedback" },
  "review-queue": { ar: "طابور المراجعة", en: "Review queue" },
  analyze: { ar: "تحليل التذاكر", en: "Ticket analyzer" },
  "knowledge-base": { ar: "قاعدة المعرفة", en: "Knowledge base" },
  analytics: { ar: "التحليلات والأرباح", en: "Analytics" },
  market: { ar: "مؤشرات السوق", en: "Market" },
  transactions: { ar: "سجل المعاملات", en: "Transactions" },
};

const crumb = (path: string, lang: "ar" | "en") => {
  const parts = path.split("/").filter(Boolean);
  const last = parts[parts.length - 1] ?? "overview";
  const label = CRUMB_MAP[last]?.[lang] ?? last;
  const area = path.startsWith("/staff")
    ? lang === "ar"
      ? "لوحة الموظفين"
      : "Staff"
    : path.startsWith("/merchant")
      ? lang === "ar"
        ? "بوابة التاجر"
        : "Merchant"
      : lang === "ar"
        ? "بوابة العميل"
        : "Customer";
  return `${area} · ${label}`;
};

export function AppShell({ children }: { children: React.ReactNode }) {
  const { session, ready } = useSession();
  const { lang, toggleLang, theme, toggleTheme } = usePreferences();
  const router = useRouter();
  const pathname = usePathname();
  const isAr = lang === "ar";

  useEffect(() => {
    if (!ready) return;
    if (!session) {
      router.replace("/login");
      return;
    }
    if (session.user.role === "client" && (pathname.startsWith("/staff") || pathname.startsWith("/merchant"))) {
      router.replace("/marketplace");
    }
    if (session.user.role === "merchant" && !pathname.startsWith("/merchant")) {
      router.replace("/merchant");
    }
    if (session.user.role === "staff" && ["/chat", "/feedback", "/marketplace"].includes(pathname)) {
      router.replace("/staff/chat");
    }
  }, [ready, session, pathname, router]);

  const nav = useMemo(
    () =>
      session?.user.role === "staff"
        ? staffNav
        : session?.user.role === "merchant"
          ? merchantNav
          : customerNav,
    [session],
  );

  const health = useResource(
    () => api.health(),
    (raw) => {
      const status = str(raw, ["status", "state", "message"], "");
      const ok = pick(raw, ["ok"]) === true || /ok|healthy|up/i.test(status);
      return {
        ok,
        label: ok ? (isAr ? "الخادم متصل" : "API connected") : status || (isAr ? "استجابة الخادم" : "API answered"),
        detail: str(raw, ["service", "version", "detail"], ""),
      };
    },
    { ok: false, label: isAr ? "الخادم غير متصل" : "API offline", detail: "" },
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
  const isMerchant = session.user.role === "merchant";

  return (
    <div className="flex min-h-screen bg-cream lg:min-w-[1280px]">
      <aside className="sticky top-0 flex h-screen w-[256px] shrink-0 flex-col border-e border-hair bg-cream">
        <div className="flex h-[78px] items-center px-7">
          <span className="text-[26px] font-semibold leading-none tracking-[-0.04em]">FinPulse</span>
          <span className="ms-2 mt-[3px] text-[10px] font-medium uppercase tracking-[0.16em] text-mist">
            {isStaff ? (isAr ? "موظف" : "staff") : isMerchant ? (isAr ? "تاجر" : "merchant") : (isAr ? "عميل" : "client")}
          </span>
        </div>

        <div className="px-4">
          <div className="border border-line bg-sand/60 px-3 py-2.5">
            <p className="text-[12.5px] font-medium leading-4">
              {isStaff
                ? isAr ? "مكتب العمليات والدعم" : "Operations desk"
                : isMerchant
                  ? isAr ? "بوابة التاجر والكتالوج" : "Merchant catalog"
                  : isAr ? "بوابة العميل والمتجر" : "Customer portal"}
            </p>
            <p className="mt-0.5 text-[10.5px] leading-4 text-mist">
              {isStaff
                ? isAr ? "المساعد الذكي، المراجعة والتحليلات" : "Copilot, queue and analytics"
                : isMerchant
                  ? isAr ? "المنتجات، الرفع الجماعي والعروض" : "Products, bulk sync & BNPL offers"
                  : isAr ? "العروض، الأقساط والمساعد الذكي" : "Marketplace, plans & AI"}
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
                <span className="flex-1 truncate">{isAr ? item.labelAr : item.labelEn}</span>
                {item.badge ? (
                  <span className="num text-[10.5px] text-mist">{item.badge}</span>
                ) : null}
              </Link>
            );
          })}
        </nav>

        <div className="mt-auto px-4 pb-5">
          <div className="mb-4 bg-yellow px-4 py-3.5 text-ink">
            <p className="flex items-center gap-1.5 text-[11px] font-medium">
              <IconShield size={13} />
              {isAr ? "ردود موثقة فقط" : "Grounded replies only"}
            </p>
            <p className="mt-1.5 text-[11px] leading-[16px] text-ink/80">
              {isAr
                ? "يُرسل الرد تلقائيًا فقط عند استناده لسياسة واضحة، وما عدا ذلك يُحوّل للمراجعة."
                : "Auto-replies ship only when backed by company policy. Sensitive cases go to human review."}
            </p>
            {isStaff ? (
              <Link href="/staff/review-queue" className="mt-2.5 flex items-center gap-1 text-[11px] font-medium">
                {isAr ? "فتح طابور المراجعة" : "Open review queue"}
                <IconArrowUpRight size={12} />
              </Link>
            ) : null}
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
                {isStaff
                  ? isAr ? "موظف" : "Staff"
                  : isMerchant
                    ? isAr ? "تاجر" : "Merchant"
                    : isAr ? "عميل" : "Customer"}{" "}
                · {isAr ? "جلسة نشطة" : "Signed in"}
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
              aria-label="تسجيل الخروج"
              title="تسجيل الخروج"
              className="text-mist transition-colors hover:text-ink"
            >
              <IconLogout size={16} />
            </button>
          </div>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-[72px] items-center gap-4 border-b border-hair px-10">
          <p className="text-[12px] text-mist">{crumb(pathname, lang)}</p>
          <div className="ms-auto flex items-center gap-2.5">
            <button
              type="button"
              onClick={toggleLang}
              className="border border-line bg-sand/70 px-2.5 py-[6px] text-[11.5px] font-medium text-ink transition-colors hover:border-ink/40"
              title={isAr ? "تبديل اللغة إلى الإنجليزية" : "Switch language to Arabic"}
            >
              🌐 {isAr ? "EN" : "عربي"}
            </button>
            <button
              type="button"
              onClick={toggleTheme}
              className="border border-line bg-sand/70 px-2.5 py-[6px] text-[11.5px] font-medium text-ink transition-colors hover:border-ink/40"
              title={isAr ? "تبديل الوضع الليلي / النهاري" : "Toggle Dark / Light mode"}
            >
              {theme === "dark" ? (isAr ? "☀️ نهاري" : "☀️ Light") : (isAr ? "🌙 ليلي" : "🌙 Dark")}
            </button>
            <span
              className="flex items-center gap-2 border border-line px-2.5 py-[6px] text-[11.5px] text-graphite"
              title={health.data.detail}
            >
              <span className={`dot ${health.data.ok ? "bg-purple" : "bg-flame"}`} />
              {health.data.ok
                ? isAr ? "الخادم متصل" : "API connected"
                : isAr ? "الخادم غير متصل" : "API offline"}
            </span>
            <span className="flex items-center gap-2 border border-line px-2.5 py-[6px] text-[11.5px] text-graphite">
              <IconServer size={12} className="text-mist" />
              <span>{provider.data.mode !== "unreachable" ? (isAr ? "المساعد الذكي نشط" : "AI Assistant active") : (isAr ? "المساعد غير متصل" : "AI offline")}</span>
            </span>
          </div>
        </header>

        <main className="flex-1 px-10 pb-14 pt-7">{children}</main>
      </div>
    </div>
  );
}
