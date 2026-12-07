"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { IconArrowUpRight, IconShield } from "@/components/icons";
import { IllustrationBank, IllustrationGrounded, IllustrationGrounded2 } from "@/components/illustrations";
import { API_BASE, api, pick, str } from "@/lib/api";
import { setSession } from "@/lib/auth";
import { useResource } from "@/lib/use-resource";
import type { Role } from "@/lib/types";

export default function LoginPage() {
  const router = useRouter();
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
      return { ok, label: ok ? "API connected" : status || "API answered", detail: str(raw, ["service", "version"], "") };
    },
    { ok: false, label: "API unreachable", detail: "" },
  );

  const provider = useResource(
    () => api.providerStatus(),
    (raw) => ({
      mode: str(raw, ["mode", "provider", "ai_provider"], "unknown"),
      model: str(raw, ["model", "model_name", "deployment"], ""),
    }),
    { mode: "unreachable", model: "" },
  );

  const go = (nextRole: Role) => router.replace(nextRole === "staff" ? "/staff/analytics" : "/chat");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const raw = await api.login({ email, password, role });
      const userRaw = pick(raw, ["user", "profile", "account"]);
      const serverRole = str(userRaw, ["role"], role) === "staff" ? "staff" : "client";
      setSession({
        user: {
          name: str(userRaw, ["name", "full_name", "email"], email || "Signed in"),
          email,
          role: serverRole,
        },
        demo: false,
      });
      go(serverRole);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed.");
    } finally {
      setBusy(false);
    }
  }

  function enterDemo() {
    setSession({
      token: "demo-session",
      user: {
        name: role === "staff" ? "Hana Sabry" : "Aya Mostafa",
        email: email || (role === "staff" ? "hana@nuqta.demo" : "aya@nuqta.demo"),
        role,
      },
      demo: true,
    });
    go(role);
  }

  return (
    <div className="flex min-h-screen bg-cream lg:min-w-[1280px]">
      <div className="relative flex flex-1 flex-col px-14 py-10">
        <div className="flex items-center">
          <span className="text-[26px] font-semibold leading-none tracking-[-0.04em]">Sanad</span>
          <span className="ml-2 mt-[3px] text-[10px] font-medium uppercase tracking-[0.16em] text-mist">cx</span>
        </div>

        <div className="mt-16 max-w-[620px]">
          <p className="eyebrow">FinTech CX &amp; market intelligence</p>
          <h1 className="mt-3 text-display font-medium">
            Support that cites
            <br />
            the paragraph, and
            <br />
            the maths behind it
          </h1>
          <p className="mt-5 max-w-[470px] text-[13.5px] leading-[20px] text-ash">
            One workspace for the customer portal, the copilot review queue and the intelligence
            dashboards. Every reply carries the policy chunk it came from.
          </p>
        </div>

        <div className="mt-auto grid max-w-[620px] grid-cols-3 gap-3 pt-12">
          {[
            { n: "01", title: "Grounded replies", art: <IllustrationGrounded className="w-[96px]" />, bg: "bg-beige" },
            { n: "02", title: "Live rates", art: <IllustrationBank className="w-[96px]" />, bg: "bg-yellow" },
            { n: "03", title: "Human review", art: <IllustrationGrounded2 className="w-[96px]" />, bg: "bg-purple text-cream" },
          ].map((tile) => (
            <div key={tile.n} className={`relative h-[150px] ${tile.bg} px-4 pt-3`}>
              <p className="num text-[10px] tracking-[0.12em] opacity-70">{tile.n}</p>
              <p className="mt-1 text-[13px] font-medium leading-4">{tile.title}</p>
              <div className="absolute bottom-1 left-0 right-0 grid place-items-center">{tile.art}</div>
            </div>
          ))}
        </div>
      </div>

      <div className="flex w-[440px] shrink-0 flex-col border-l border-hair bg-beige px-10 py-10">
        <h2 className="text-title font-medium">Sign in</h2>
        <p className="mt-1.5 text-[12px] leading-[17px] text-ash">
          Customer and staff accounts share one door. The role decides which workspace opens.
        </p>

        <form onSubmit={submit} className="mt-7 space-y-4">
          <div className="inline-flex w-full border border-line bg-cream">
            {(["client", "staff"] as Role[]).map((r) => (
              <button
                key={r}
                type="button"
                onClick={() => setRole(r)}
                className={`flex-1 px-3 py-2 text-[12px] capitalize transition-colors ${
                  role === r ? "bg-ink text-cream" : "text-ash hover:text-ink"
                }`}
              >
                {r === "client" ? "Customer" : "Staff"}
              </button>
            ))}
          </div>

          <label className="block">
            <span className="block text-[11px] font-medium uppercase tracking-[0.1em] text-mist">Email</span>
            <input
              type="text"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder={role === "staff" ? "hana@nuqta.example" : "aya@nuqta.example"}
              className="mt-1.5 w-full border border-line bg-cream px-3 py-2 text-[13px] outline-none focus:border-ink/40"
              autoComplete="username"
            />
          </label>

          <label className="block">
            <span className="block text-[11px] font-medium uppercase tracking-[0.1em] text-mist">Password</span>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="mt-1.5 w-full border border-line bg-cream px-3 py-2 text-[13px] outline-none focus:border-ink/40"
              autoComplete="current-password"
            />
          </label>

          {error ? (
            <p className="border-l-2 border-flame bg-[#FFE7DF] px-3 py-2 text-[11.5px] leading-[16px] text-graphite">
              {error}
            </p>
          ) : null}

          <button type="submit" disabled={busy} className="btn-ink w-full justify-center disabled:opacity-60">
            {busy ? "Signing in…" : "Sign in"}
            <IconArrowUpRight size={13} />
          </button>
        </form>

        <div className="my-5 flex items-center gap-3">
          <span className="h-px flex-1 bg-biscuit" />
          <span className="text-[10px] uppercase tracking-[0.12em] text-mist">or</span>
          <span className="h-px flex-1 bg-biscuit" />
        </div>

        <button onClick={enterDemo} className="btn-quiet w-full justify-center">
          Continue with demo data
        </button>
        <p className="mt-2 text-[10.5px] leading-[15px] text-mist">
          Demo mode signs in locally and every screen reads from the seeded payload in lib/demo.ts.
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
              AI provider · {provider.data.mode}
            </span>
            <span className="font-mono text-[10px] text-mist">{provider.data.model || "–"}</span>
          </div>
          <p className="flex items-start gap-1.5 pt-1 text-[10px] leading-[14px] text-mist">
            <IconShield size={11} className="mt-[1px] shrink-0" />
            Login posts to /api/auth/login. Production sessions rely on an HttpOnly cookie.
          </p>
        </div>
      </div>
    </div>
  );
}
