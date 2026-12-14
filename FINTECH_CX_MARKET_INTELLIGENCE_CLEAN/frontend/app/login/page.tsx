"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { IconArrowUpRight, IconShield } from "@/components/icons";
import { IllustrationBank, IllustrationGrounded, IllustrationGrounded2 } from "@/components/illustrations";
import { API_BASE, api, pick, str } from "@/lib/api";
import { setSession } from "@/lib/auth";
import { usePreferences } from "@/lib/preferences";
import { useResource } from "@/lib/use-resource";
import type { Role } from "@/lib/types";

export default function LoginPage() {
  const router = useRouter();
  const { lang, toggleLang, theme, toggleTheme } = usePreferences();
  const isAr = lang === "ar";
  const [role, setRole] = useState<Role>("staff");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const health = useResource(
    () => api.health(),
    (raw) => {
      const status = str(raw, ["status", "state", "message"], "");
      const ok = pick(raw, ["ok"]) === true || /ok|healthy|up/i.test(status);
      return { ok, label: ok ? "الخادم متصل" : status || "استجابة الخادم", detail: str(raw, ["service", "version"], "") };
    },
    { ok: false, label: "الخادم غير متصل", detail: "" },
  );

  const provider = useResource(
    () => api.providerStatus(),
    (raw) => ({
      mode: str(raw, ["mode", "provider", "ai_provider"], "unknown"),
      model: str(raw, ["model", "model_name", "deployment"], ""),
    }),
    { mode: "غير متصل", model: "" },
  );

  const go = (nextRole: Role) =>
    router.replace(nextRole === "staff" ? "/staff/analytics" : nextRole === "merchant" ? "/merchant" : "/marketplace");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const raw = await api.login({ email, password, role });
      const userRaw = pick(raw, ["user", "profile", "account"]);
      const rawRole = str(userRaw, ["role"], role);
      const serverRole: Role = rawRole === "staff" ? "staff" : rawRole === "merchant" ? "merchant" : "client";
      const token = str(raw, ["token", "access_token"], "");
      setSession({
        token: token || undefined,
        user: {
          name: str(userRaw, ["name", "full_name", "email"], email || "مستخدم مسجل"),
          email,
          role: serverRole,
          merchantId: str(userRaw, ["merchant_id"], "") || undefined,
        },
        demo: false,
      });
      go(serverRole);
    } catch (err) {
      setError(err instanceof Error ? err.message : "فشل تسجيل الدخول.");
    } finally {
      setBusy(false);
    }
  }

  function enterDemo() {
    setSession({
      token: "demo-session",
      user: {
        name:
          role === "staff"
            ? "فريق الدعم والإدارة"
            : role === "merchant"
              ? "CairoTech Electronics"
              : "عميل المنصة",
        email: email || (role === "staff" ? "staff" : role === "merchant" ? "merchant" : "client"),
        role,
        merchantId: role === "merchant" ? "MER-TECH-01" : undefined,
      },
      demo: true,
    });
    go(role);
  }

  return (
    <div className="flex min-h-screen bg-cream lg:min-w-[1280px]">
      <div className="relative flex flex-1 flex-col px-14 py-10">
        <div className="flex items-center justify-between">
          <div className="flex items-center">
            <span className="text-[26px] font-semibold leading-none tracking-[-0.04em]">FinPulse</span>
            <span className="ms-2 mt-[3px] text-[10px] font-medium uppercase tracking-[0.16em] text-mist">FinTech CX</span>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={toggleLang}
              className="border border-line bg-sand px-3 py-1.5 text-[11.5px] font-medium text-ink transition-colors hover:border-ink/40"
            >
              🌐 {isAr ? "EN" : "عربي"}
            </button>
            <button
              type="button"
              onClick={toggleTheme}
              className="border border-line bg-sand px-3 py-1.5 text-[11.5px] font-medium text-ink transition-colors hover:border-ink/40"
            >
              {theme === "dark" ? (isAr ? "☀️ نهاري" : "☀️ Light") : (isAr ? "🌙 ليلي" : "🌙 Dark")}
            </button>
          </div>
        </div>

        <div className="mt-16 max-w-[620px]">
          <p className="eyebrow">منصة خدمة العملاء والذكاء المالي</p>
          <h1 className="mt-3 text-display font-medium">
            دعم ذكي يستند
            <br />
            إلى سياسات الشركة
            <br />
            وحسابات دقيقة
          </h1>
          <p className="mt-5 max-w-[470px] text-[13.5px] leading-[22px] text-ash">
            مساحة عمل موحدة لبوابة العملاء، طابور مراجعة الموظفين، ولوحات الذكاء المالي.
            كل رد مرتبط بالمستند والفقرة الرسمية من قاعدة المعرفة.
          </p>
        </div>

        <div className="mt-auto grid max-w-[620px] grid-cols-3 gap-3 pt-12">
          {[
            { n: "01", title: "ردود موثقة من السياسات", art: <IllustrationGrounded className="w-[96px]" />, bg: "bg-beige" },
            { n: "02", title: "حاسبة وأسعار دقيقة", art: <IllustrationBank className="w-[96px]" />, bg: "bg-yellow" },
            { n: "03", title: "مراجعة بشرية ذكية", art: <IllustrationGrounded2 className="w-[96px]" />, bg: "bg-purple text-cream" },
          ].map((tile) => (
            <div key={tile.n} className={`relative h-[150px] ${tile.bg} px-4 pt-3`}>
              <p className="num text-[10px] tracking-[0.12em] opacity-70">{tile.n}</p>
              <p className="mt-1 text-[13px] font-medium leading-4">{tile.title}</p>
              <div className="absolute bottom-1 left-0 right-0 grid place-items-center">{tile.art}</div>
            </div>
          ))}
        </div>
      </div>

      <div className="flex w-[440px] shrink-0 flex-col border-s border-hair bg-beige px-10 py-10">
        <h2 className="text-title font-medium">تسجيل الدخول</h2>
        <p className="mt-1.5 text-[12px] leading-[18px] text-ash">
          حساب العميل وحساب الموظف يدخلان من نفس البوابة، والصلاحية تحدد الواجهة المناسبة.
        </p>

        <form onSubmit={submit} className="mt-7 space-y-4">
          <div className="inline-flex w-full border border-line bg-cream">
            {(["client", "merchant", "staff"] as Role[]).map((r) => (
              <button
                key={r}
                type="button"
                onClick={() => setRole(r)}
                className={`flex-1 px-2 py-2 text-[11.5px] transition-colors ${
                  role === r ? "bg-ink text-cream" : "text-ash hover:text-ink"
                }`}
              >
                {r === "client" ? (isAr ? "عميل (Client)" : "Client") : r === "merchant" ? (isAr ? "تاجر (Merchant)" : "Merchant") : (isAr ? "موظف (Staff)" : "Staff")}
              </button>
            ))}
          </div>

          <label className="block">
            <span className="block text-[11px] font-medium text-mist">اسم المستخدم</span>
            <input
              type="text"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder={role === "staff" ? "staff" : role === "merchant" ? "merchant" : "client"}
              className="mt-1.5 w-full border border-line bg-cream px-3 py-2 text-[13px] outline-none focus:border-ink/40"
              autoComplete="username"
            />
          </label>

          <label className="block">
            <span className="block text-[11px] font-medium text-mist">كلمة المرور</span>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder={role === "staff" ? "admin" : role === "merchant" ? "merchant123" : "123"}
              className="mt-1.5 w-full border border-line bg-cream px-3 py-2 text-[13px] outline-none focus:border-ink/40"
              autoComplete="current-password"
            />
          </label>

          {error ? (
            <p className="border-s-2 border-flame bg-[#FFE7DF] px-3 py-2 text-[11.5px] leading-[16px] text-graphite">
              {error}
            </p>
          ) : null}

          <button type="submit" disabled={busy} className="btn-ink w-full justify-center disabled:opacity-60">
            {busy ? "جاري تسجيل الدخول…" : "دخول"}
            <IconArrowUpRight size={13} />
          </button>
        </form>

        <div className="my-5 flex items-center gap-3">
          <span className="h-px flex-1 bg-biscuit" />
          <span className="text-[10px] text-mist">أو</span>
          <span className="h-px flex-1 bg-biscuit" />
        </div>

        <button onClick={enterDemo} className="btn-quiet w-full justify-center">
          الدخول ببيانات العرض التجريبية (Offline Demo)
        </button>
        <p className="mt-2 text-[11px] leading-[16px] text-mist">
          بيانات الخادم الحي: العميل <code className="font-mono">client / 123</code> — التاجر <code className="font-mono">merchant / merchant123</code> — الموظف <code className="font-mono">staff / admin</code>
        </p>

        <div className="mt-auto space-y-2.5 border-t border-biscuit pt-5">
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-2 text-[11.5px] text-graphite">
              <span className={`dot ${health.data.ok ? "bg-purple" : "bg-flame"}`} />
              {health.data.label}
            </span>
            <span className="font-mono text-[10px] text-mist">{API_BASE}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-2 text-[11.5px] text-graphite">
              <span className="dot bg-yellow" />
              {isAr ? "المساعد الذكي نشط" : "AI Assistant active"}
            </span>
            <span className="font-mono text-[10px] text-mist">{provider.data.mode !== "غير متصل" && provider.data.mode !== "unreachable" ? "✓" : "–"}</span>
          </div>
          <p className="flex items-start gap-1.5 pt-1 text-[10px] leading-[14px] text-mist">
            <IconShield size={11} className="mt-[1px] shrink-0" />
            تسجيل الدخول يتصل بـ /api/auth/login مع التحقق الكامل من الصلاحيات على الخادم.
          </p>
        </div>
      </div>
    </div>
  );
}
