"use client";

import type { ReactNode } from "react";
import { usePreferences } from "@/lib/preferences";

/* ---------------- formatting ---------------- */

export function fmt(n: number, digits = 2): string {
  if (!Number.isFinite(n)) return "–";
  return n.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

export function fmtInt(n: number): string {
  if (!Number.isFinite(n)) return "–";
  return Math.round(n).toLocaleString("en-US");
}

export function fmtPct(n: number, digits = 0): string {
  if (!Number.isFinite(n)) return "–";
  return `${n.toFixed(digits)}%`;
}

export function egp(n: number): string {
  if (!Number.isFinite(n)) return "–";
  return `${fmt(n)} EGP`;
}

export function compact(n: number): string {
  if (!Number.isFinite(n)) return "–";
  if (Math.abs(n) >= 1000) return `${(n / 1000).toFixed(n % 1000 === 0 ? 0 : 1)}k`;
  return String(Math.round(n));
}

/* ---------------- layout ---------------- */

export function PageHeader({
  eyebrow,
  title,
  sub,
  actions,
  source,
}: {
  eyebrow: string;
  title: string;
  sub?: string;
  actions?: ReactNode;
  source?: ReactNode;
}) {
  return (
    <div className="flex items-end justify-between gap-8">
      <div className="min-w-0">
        <div className="flex items-center gap-3">
          <p className="eyebrow">{eyebrow}</p>
          {source}
        </div>
        <h1 className="mt-2 max-w-[760px] text-hero font-medium">{title}</h1>
        {sub ? <p className="mt-3 max-w-[620px] text-[13px] leading-[19px] text-ash">{sub}</p> : null}
      </div>
      {actions ? <div className="flex shrink-0 items-center gap-2 pb-1">{actions}</div> : null}
    </div>
  );
}

export function Section({
  title,
  eyebrow,
  aside,
  children,
  className = "",
  top = true,
}: {
  title?: string;
  eyebrow?: string;
  aside?: ReactNode;
  children: ReactNode;
  className?: string;
  top?: boolean;
}) {
  return (
    <section className={`${top ? "border-t border-hair pt-7" : ""} ${className}`}>
      {title || eyebrow || aside ? (
        <div className="flex items-end justify-between gap-6">
          <div>
            {eyebrow ? <p className="eyebrow">{eyebrow}</p> : null}
            {title ? <h2 className="mt-1.5 text-title font-medium">{title}</h2> : null}
          </div>
          {aside ? <div className="shrink-0 pb-0.5">{aside}</div> : null}
        </div>
      ) : null}
      {children}
    </section>
  );
}

export function Stat({
  label,
  value,
  delta,
  tone = "ink",
}: {
  label: string;
  value: string;
  delta?: string;
  tone?: "ink" | "purple" | "flame" | "yellow";
}) {
  return (
    <div>
      <p className="text-[12px] text-ash">{label}</p>
      <p
        className={`num mt-1.5 text-[26px] font-medium leading-[28px] tracking-[-0.02em] ${
          tone === "purple" ? "text-plum" : tone === "flame" ? "text-flame" : "text-ink"
        }`}
      >
        {value}
      </p>
      {delta ? <p className="mt-1 text-[11px] text-mist">{delta}</p> : null}
    </div>
  );
}

/* ---------------- atoms ---------------- */

const tones: Record<string, string> = {
  purple: "bg-lilac text-plum",
  yellow: "bg-butter text-ink",
  flame: "bg-[#FFE7DF] text-flame",
  ink: "bg-ink text-cream",
  quiet: "bg-sand text-graphite",
  line: "bg-cream text-graphite border border-line",
};

export function Pill({
  tone = "quiet",
  dot,
  children,
  className = "",
}: {
  tone?: keyof typeof tones;
  dot?: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-[3px] text-[10.5px] font-medium ${tones[tone]} ${className}`}
    >
      {dot ? <span className={`dot ${dot}`} /> : null}
      {children}
    </span>
  );
}

const statusTone: Record<string, { tone: keyof typeof tones; dot: string }> = {
  PENDING: { tone: "yellow", dot: "bg-yellow" },
  APPROVED: { tone: "purple", dot: "bg-purple" },
  AUTO_APPROVED: { tone: "quiet", dot: "bg-mist" },
  ESCALATED_TO_SPECIALIST: { tone: "flame", dot: "bg-flame" },
  REJECTED: { tone: "line", dot: "bg-mist" },
  ACTIVE: { tone: "purple", dot: "bg-purple" },
  OUT_OF_STOCK: { tone: "flame", dot: "bg-flame" },
  LATE: { tone: "flame", dot: "bg-flame" },
  SETTLED: { tone: "quiet", dot: "bg-mist" },
  SUCCESSFUL: { tone: "purple", dot: "bg-purple" },
  FAILED: { tone: "flame", dot: "bg-flame" },
  PENDING_TX: { tone: "yellow", dot: "bg-yellow" },
  indexed: { tone: "purple", dot: "bg-purple" },
  queued: { tone: "yellow", dot: "bg-yellow" },
};

const STATUS_AR: Record<string, string> = {
  PENDING: "قيد الانتظار",
  SUCCESSFUL: "ناجحة",
  FAILED: "فاشلة",
  APPROVED: "تمت الموافقة",
  AUTO_APPROVED: "رد تلقائي",
  ESCALATED_TO_SPECIALIST: "مصعّدة للمختص",
  REJECTED: "مرفوض",
  ACTIVE: "نشط",
  OUT_OF_STOCK: "نفذ المخزون",
  LATE: "متأخر",
  SETTLED: "مكتمل",
  PENDING_TX: "معلقة",
  indexed: "مفهرس",
  queued: "بالانتظار",
};

export function StatusPill({ status }: { status: string }) {
  const { lang } = usePreferences();
  const key = status in statusTone ? status : status.toUpperCase() in statusTone ? status.toUpperCase() : "PENDING";
  const meta = statusTone[key] ?? { tone: "quiet" as const, dot: "bg-mist" };
  const label = lang === "ar" ? (STATUS_AR[key] ?? STATUS_AR[status.toLowerCase()] ?? status.replace(/_/g, " ")) : status.replace(/_/g, " ").toLowerCase();
  return (
    <Pill tone={meta.tone} dot={meta.dot}>
      {label}
    </Pill>
  );
}

export function SourceBadge({ source, error }: { source: string; error?: string }) {
  const { lang } = usePreferences();
  const isAr = lang === "ar";
  if (source === "api") {
    return (
      <Pill tone="quiet" dot="bg-purple">
        {isAr ? "متصل بالخادم" : "live API"}
      </Pill>
    );
  }
  if (source === "demo") {
    return (
      <span title={error}>
        <Pill tone="yellow" dot="bg-yellow">
          {isAr ? "بيانات تجريبية" : "demo data"}
        </Pill>
      </span>
    );
  }
  return <Pill tone="line">{isAr ? "جاري التحميل" : "loading"}</Pill>;
}

export function ApiNotice({
  source,
  error,
  onRetry,
}: {
  source: string;
  error?: string;
  onRetry?: () => void;
}) {
  const { lang } = usePreferences();
  const isAr = lang === "ar";
  if (source !== "demo") return null;
  return (
    <div className="mt-4 flex items-start gap-3 border-s-2 border-yellow bg-butter px-4 py-2.5">
      <span className="dot mt-[6px] bg-yellow" />
      <div className="min-w-0 flex-1">
        <p className="text-[12px] font-medium leading-4">
          {isAr ? "عرض البيانات التجريبية المحلية" : "Showing the seeded demo payload"}
        </p>
        <p className="mt-0.5 text-[11.5px] leading-[16px] text-graphite">
          {error || (isAr ? "تعذر الاتصال بالخادم حاليًا." : "The API did not answer.")}
        </p>
      </div>
      {onRetry ? (
        <button onClick={onRetry} className="shrink-0 text-[11.5px] font-medium text-graphite underline">
          {isAr ? "إعادة المحاولة" : "Retry"}
        </button>
      ) : null}
    </div>
  );
}

export function Field({
  label,
  hint,
  children,
  className = "",
}: {
  label: string;
  hint?: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <label className={`block ${className}`}>
      <span className="block text-[11px] font-medium uppercase tracking-[0.1em] text-mist">{label}</span>
      <span className="mt-1.5 block">{children}</span>
      {hint ? <span className="mt-1 block text-[10.5px] leading-[15px] text-mist">{hint}</span> : null}
    </label>
  );
}

export const inputClass =
  "w-full border border-line bg-cream px-3 py-2 text-[13px] outline-none transition-colors focus:border-ink/40";

export function Empty({ title, body }: { title: string; body: string }) {
  return (
    <div className="border border-dashed border-line px-5 py-8 text-center">
      <p className="text-[13px] font-medium">{title}</p>
      <p className="mx-auto mt-1 max-w-[380px] text-[11.5px] leading-[16px] text-mist">{body}</p>
    </div>
  );
}

export function Progress({ value, max, tone = "purple" }: { value: number; max: number; tone?: "purple" | "yellow" | "flame" }) {
  const pct = max > 0 ? Math.min(100, Math.max(0, (value / max) * 100)) : 0;
  return (
    <div className="h-[5px] w-full bg-biscuit">
      <div
        className={`h-full ${tone === "purple" ? "bg-purple" : tone === "yellow" ? "bg-yellow" : "bg-flame"}`}
        style={{ width: `${pct}%` }}
      />
    </div>
  );
}
