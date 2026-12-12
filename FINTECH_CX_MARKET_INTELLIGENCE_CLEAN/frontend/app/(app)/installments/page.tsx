"use client";

import { useEffect, useMemo, useState } from "react";
import { IconArrowUpRight, IconCheck, IconClock } from "@/components/icons";
import {
  ApiNotice,
  Field,
  PageHeader,
  Progress,
  Section,
  SourceBadge,
  StatusPill,
  egp,
  fmt,
  inputClass,
} from "@/components/ui";
import { api, normalizePlans, normalizeSimulation } from "@/lib/api";
import { demoPlans, demoTotals, fmtDate, simulateLocally } from "@/lib/demo";
import { usePreferences } from "@/lib/preferences";
import { useResource } from "@/lib/use-resource";
import type { SimulationResult } from "@/lib/types";

const today = "2026-12-15";

export default function InstallmentsPage() {
  const { lang } = usePreferences();
  const isAr = lang === "ar";
  const plans = useResource(() => api.installmentPlans(), normalizePlans, demoPlans);
  const [activeId, setActiveId] = useState(demoPlans[0].id);

  const list = plans.data.length ? plans.data : demoPlans;
  const active = useMemo(() => list.find((p) => p.id === activeId) ?? list[0], [list, activeId]);
  const totals = useMemo(() => {
    if (plans.source !== "api") return demoTotals;
    const activeOnly = list.filter((p) => p.status !== "settled");
    return {
      activePlans: activeOnly.length,
      monthlyCommitment: activeOnly.reduce((s, p) => s + (Number.isFinite(p.monthly) ? p.monthly : 0), 0),
      financed: list.reduce((s, p) => s + (Number.isFinite(p.financed) ? p.financed : 0), 0),
    };
  }, [list, plans.source]);

  const [form, setForm] = useState({
    total: 60000,
    down: 10000,
    rate: 24,
    months: 12,
    start: today,
  });
  const [result, setResult] = useState<SimulationResult | null>(null);
  const [simSource, setSimSource] = useState<"idle" | "api" | "local" | "busy">("idle");
  const [simError, setSimError] = useState<string | null>(null);

  useEffect(() => {
    setResult(simulateLocally({ total: 60000, down: 10000, rate: 24, months: 12, startDate: today }));
  }, []);

  async function run() {
    setSimSource("busy");
    setSimError(null);
    try {
      const raw = await api.simulate({
        total_price_egp: form.total,
        down_payment_egp: form.down,
        annual_rate_percent: form.rate,
        months: form.months,
        start_date: form.start,
      });
      setResult(normalizeSimulation(raw));
      setSimSource("api");
    } catch (error) {
      setResult(simulateLocally({ total: form.total, down: form.down, rate: form.rate, months: form.months, startDate: form.start }));
      setSimSource("local");
      setSimError(error instanceof Error ? error.message : "Simulation call failed.");
    }
  }

  return (
    <div>
      <PageHeader
        eyebrow={isAr ? "الأقساط وحاسبة السداد" : "Instalments & Calculator"}
        title={isAr ? "خطط التقسيط ومواعيد السداد" : "Installment plans & due dates"}
        sub={isAr ? "متابعة التقدم، مواعيد الاستحقاق والجدول التفصيلي لكل خطة، مع حاسبة تفاعلية لأي تمويل جديد." : "Progress, due dates, exact schedule for each plan, plus an interactive 1–120 month simulator."}
        source={<SourceBadge source={plans.source} error={plans.error} />}
      />
      <ApiNotice source={plans.source} error={plans.error} onRetry={plans.reload} />

      <div className="mt-8 grid grid-cols-[1fr_392px] border-t border-hair pt-7">
        <div className="pe-10">
          <div className="grid grid-cols-3 gap-8">
            <div>
              <p className="text-[12px] text-ash">{isAr ? "الخطط النشطة" : "Active plans"}</p>
              <p className="num mt-1.5 text-[26px] font-medium leading-7">{totals.activePlans}</p>
            </div>
            <div>
              <p className="text-[12px] text-ash">{isAr ? "الالتزام الشهري" : "Monthly commitment"}</p>
              <p className="num mt-1.5 text-[26px] font-medium leading-7">{egp(totals.monthlyCommitment)}</p>
            </div>
            <div>
              <p className="text-[12px] text-ash">{isAr ? "إجمالي التمويل" : "Financed in total"}</p>
              <p className="num mt-1.5 text-[26px] font-medium leading-7">{egp(totals.financed)}</p>
            </div>
          </div>

          <div className="mt-7 space-y-2.5">
            {list.map((p) => {
              const isActive = p.id === active?.id;
              return (
                <button
                  key={p.id}
                  onClick={() => setActiveId(p.id)}
                  className={`block w-full border px-4 py-3.5 text-start transition-colors ${
                    isActive ? "border-ink/25 bg-beige" : "border-line hover:border-biscuit"
                  }`}
                >
                  <div className="flex items-baseline justify-between gap-4">
                    <div className="min-w-0">
                      <p className="truncate text-[14.5px] font-medium leading-5">{p.label}</p>
                      <p className="mt-0.5 text-[11px] text-mist">
                        {p.id} · {p.merchant || "FinPulse"} · {Number.isFinite(p.months) ? `${p.months} شهرًا` : "–"}
                      </p>
                    </div>
                    <div className="text-end">
                      <p className="num text-[14px] font-medium">{egp(p.monthly)}</p>
                      <p className="text-[10.5px] text-mist">شهريًا</p>
                    </div>
                  </div>
                  <div className="mt-2.5 flex items-center gap-3">
                    <Progress value={p.paid} max={p.months} tone={p.status === "settled" ? "yellow" : "purple"} />
                    <span className="num shrink-0 text-[10.5px] text-mist">
                      {Number.isFinite(p.paid) ? `${p.paid}/${p.months} مدفوع` : "–"}
                    </span>
                  </div>
                </button>
              );
            })}
          </div>

          {active ? (
            <Section
              className="mt-8"
              eyebrow={`جدول السداد · ${active.id}`}
              title={`${active.label} · الاستحقاق القادم ${active.schedule.find((r) => r.status === "due")?.due ?? active.nextDue ?? "–"}`}
              aside={
                <span className="text-[11px] text-mist">
                  {Number.isFinite(active.financed) ? `${egp(active.financed)} مموّل` : "–"}
                </span>
              }
            >
              <table className="mt-4 w-full border-collapse text-start">
                <thead>
                  <tr className="border-b border-line">
                    {(isAr ? ["#", "تاريخ الاستحقاق", "المبلغ", "الحالة"] : ["#", "Due", "Amount", "Status"]).map((h) => (
                      <th key={h} className="pb-1.5 text-[10.5px] font-medium text-mist">
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {active.schedule.map((row) => (
                    <tr key={row.n} className="border-b border-hair">
                      <td className="num py-2 text-[11.5px] text-mist">{row.n}</td>
                      <td className="py-2 text-[12px]">{row.due || "–"}</td>
                      <td className="num py-2 text-[12px]">{egp(row.amount)}</td>
                      <td className="py-2">
                        <span className="flex items-center gap-1.5 text-[11px] text-graphite">
                          <span
                            className={`dot ${
                              row.status === "paid" ? "bg-purple" : row.status === "due" ? "bg-yellow" : "bg-biscuit"
                            }`}
                          />
                          {isAr
                            ? row.status === "paid"
                              ? "مدفوع"
                              : row.status === "due"
                                ? "مستحق قريبًا"
                                : "قادم"
                            : row.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Section>
          ) : null}
        </div>

        <div className="border-s border-hair ps-8">
          <h2 className="text-title font-medium">{isAr ? "حاسبة الأقساط التفاعلية" : "Installment Simulator"}</h2>
          <p className="mt-1.5 text-[12px] leading-[18px] text-ash">
            {isAr
              ? "حساب دقيق للأقساط الشهرية ومواعيد السداد من 1 إلى 120 شهرًا (10 سنوات)."
              : "Simple flat annual rate, rounded HALF_UP to 0.01 EGP across 1 to 120 months."}
          </p>

          <div className="mt-5 space-y-3.5">
            <div className="grid grid-cols-2 gap-3">
              <Field label={isAr ? "إجمالي السعر (ج.م)" : "Total price (EGP)"}>
                <input
                  type="number"
                  value={form.total}
                  onChange={(e) => setForm({ ...form, total: Number(e.target.value) })}
                  className={inputClass}
                />
              </Field>
              <Field label={isAr ? "المقدم (ج.م)" : "Down payment (EGP)"}>
                <input
                  type="number"
                  value={form.down}
                  onChange={(e) => setForm({ ...form, down: Number(e.target.value) })}
                  className={inputClass}
                />
              </Field>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <Field label={isAr ? "الفائدة السنوية %" : "Annual rate %"}>
                <input
                  type="number"
                  step="0.25"
                  value={form.rate}
                  onChange={(e) => setForm({ ...form, rate: Number(e.target.value) })}
                  className={inputClass}
                />
              </Field>
              <Field label={isAr ? "عدد الشهور" : "Months"} hint={isAr ? "من 1 إلى 120 شهرًا" : "1 to 120"}>
                <input
                  type="number"
                  min={1}
                  max={120}
                  value={form.months}
                  onChange={(e) =>
                    setForm({ ...form, months: Math.min(120, Math.max(1, Number(e.target.value) || 1)) })
                  }
                  className={inputClass}
                />
              </Field>
            </div>
            <input
              type="range"
              min={1}
              max={120}
              value={form.months}
              onChange={(e) => setForm({ ...form, months: Number(e.target.value) })}
              className="w-full accent-[#8966BD]"
            />
            <Field label={isAr ? "تاريخ أول قسط" : "Start date"}>
              <input
                type="date"
                value={form.start}
                onChange={(e) => setForm({ ...form, start: e.target.value })}
                className={inputClass}
              />
            </Field>
            <button onClick={run} disabled={simSource === "busy"} className="btn-ink w-full justify-center disabled:opacity-60">
              {simSource === "busy" ? (isAr ? "جاري الحساب…" : "Running…") : (isAr ? "احسب القسط والجدول" : "Run simulation")}
              <IconArrowUpRight size={13} />
            </button>
          </div>

          {result ? (
            <div className="mt-6 border-t border-hair pt-5">
              <div className="flex items-baseline justify-between">
                <p className="eyebrow">{isAr ? "النتيجة" : "Result"}</p>
                <span className="text-[10.5px] text-mist">
                  {simSource === "api" ? (isAr ? "محسوب عبر الخادم" : "from server") : (isAr ? "حساب فوري" : "instant calculation")}
                </span>
              </div>
              <p className="num mt-2 text-[30px] font-medium leading-8 tracking-[-0.02em]">{egp(result.monthly)}</p>
              <p className="mt-0.5 text-[11.5px] text-mist">
                {isAr ? `شهريًا لمدة ${Number.isFinite(result.months) ? result.months : "–"} شهرًا` : `per month for ${Number.isFinite(result.months) ? result.months : "–"} months`}
              </p>

              <dl className="mt-4 space-y-2">
                {[
                  [isAr ? "المبلغ المموّل" : "Financed", egp(result.financed)],
                  [isAr ? "إجمالي الفائدة" : "Total interest", egp(result.totalInterest)],
                  [isAr ? "إجمالي السداد" : "Total payable", egp(result.totalPayable)],
                  [isAr ? "تاريخ أول قسط" : "First due", result.startDate || "–"],
                  [isAr ? "تاريخ آخر قسط" : "Last due", result.lastDue || "–"],
                ].map(([k, v]) => (
                  <div key={k} className="flex items-baseline justify-between border-b border-hair pb-1.5">
                    <dt className="text-[12px] text-ash">{k}</dt>
                    <dd className="num text-[12px]">{v}</dd>
                  </div>
                ))}
              </dl>

              {result.rows.length ? (
                <div className="mt-4">
                  <p className="text-[10.5px] text-mist">{isAr ? "أول 3 أقساط" : "First three instalments"}</p>
                  <div className="mt-1.5 space-y-1">
                    {result.rows.slice(0, 3).map((r) => (
                      <div key={r.n} className="flex items-baseline justify-between text-[11.5px]">
                        <span className="text-ash">
                          {r.n}. {r.due}
                        </span>
                        <span className="num">{egp(r.amount)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}
            </div>
          ) : null}

          <p className="mt-5 flex items-start gap-2 border-t border-hair pt-4 text-[10.5px] leading-[15px] text-mist">
            <IconCheck size={12} className="mt-[2px] shrink-0 text-purple" />
            {isAr ? "يتم احتساب جدول السداد بدقة مالية كاملة بناءً على تاريخ البدء المحدد." : "Schedule assumes the start date is the first due date."}
          </p>
        </div>
      </div>
    </div>
  );
}
