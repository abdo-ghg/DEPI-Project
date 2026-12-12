"use client";

import { useState } from "react";
import Link from "next/link";
import { IconArrowUpRight } from "@/components/icons";
import { AreaChart, CityMap, Donut, HBars, ProfitChart } from "@/components/charts";
import {
  ApiNotice,
  PageHeader,
  Progress,
  Section,
  SourceBadge,
  egp,
  fmtInt,
  fmtPct,
} from "@/components/ui";
import { api, normalizeFeedbackAnalytics, normalizeFinancial, normalizePlans } from "@/lib/api";
import { demoFeedback, demoFinancial, demoPlans } from "@/lib/demo";
import { useResource } from "@/lib/use-resource";

const tabs = [
  { key: "financial", label: "Financial & CX" },
  { key: "feedback", label: "Customer feedback" },
  { key: "plans", label: "Plans & data" },
] as const;

function leastSquaresForecast(values: number[], steps: number): number[] {
  const n = values.length;
  if (n < 2) return Array.from({ length: steps }, () => values[0] ?? 0);
  const xs = values.map((_, i) => i + 1);
  const meanX = xs.reduce((a, b) => a + b, 0) / n;
  const meanY = values.reduce((a, b) => a + b, 0) / n;
  const denom = xs.reduce((s, x) => s + (x - meanX) ** 2, 0) || 1;
  const slope = xs.reduce((s, x, i) => s + (x - meanX) * (values[i] - meanY), 0) / denom;
  const intercept = meanY - slope * meanX;
  return Array.from({ length: steps }, (_, k) => slope * (n + k + 1) + intercept);
}

const DONUT = ["#8966BD", "#FFBC1A", "#FF562B", "#2C2C2C", "#B9B3A2"];

export default function AnalyticsPage() {
  const [tab, setTab] = useState<(typeof tabs)[number]["key"]>("financial");
  const [filters, setFilters] = useState({ status: "all", payment_type: "all", category: "all" });
  const [ratingFilter, setRatingFilter] = useState<string>("all");
  const [planStatusFilter, setPlanStatusFilter] = useState<string>("all");
  const hasActiveFilters = filters.status !== "all" || filters.payment_type !== "all" || filters.category !== "all";

  const fin = useResource(() => api.analytics(filters), normalizeFinancial, demoFinancial, [filters]);
  const fb = useResource(() => api.feedbackAnalytics(), normalizeFeedbackAnalytics, demoFeedback);
  const plans = useResource(() => api.installmentPlans(), normalizePlans, demoPlans);

  const f = fin.data;
  const months = f.monthly.map((m) => ({ label: m.month, value: m.volume }));
  const hasServerForecast = f.monthly.some((m) => m.forecast);
  const lastTarget = f.monthly.length ? f.monthly[f.monthly.length - 1].target : 500;
  const forecast = hasServerForecast ? [] : leastSquaresForecast(f.monthly.map((m) => m.profit), 3);
  const profitSeries = hasServerForecast
    ? f.monthly.map((m) => ({ month: m.month, profit: m.profit, target: m.target, forecast: Boolean(m.forecast) }))
    : [
        ...f.monthly.map((m) => ({ month: m.month, profit: m.profit, target: m.target, forecast: false })),
        ...forecast.map((profit, i) => ({
          month: `+${i + 1}`,
          profit,
          target: lastTarget * Math.pow(1.02, i + 1),
          forecast: true,
        })),
      ];

  return (
    <div>
      <PageHeader
        eyebrow="الموظف · التحليلات والأرباح"
        title="لوحة الذكاء المالي وتحليلات العملاء"
        sub="ثلاث لوحات متكاملة: التحليلات المالية والتذاكر، تقييمات وآراء العملاء، ومعالجة بيانات خطط التقسيط."
        source={<SourceBadge source={fin.source} error={fin.error} />}
        actions={
          <button onClick={fin.reload} className="btn-quiet">
            تحديث
            <IconArrowUpRight size={13} />
          </button>
        }
      />

      <div className="mt-6 flex gap-6 border-b border-hair">
        {tabs.map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`-mb-px border-b-2 pb-2.5 text-[13px] transition-colors ${
              tab === t.key ? "border-ink font-medium text-ink" : "border-transparent text-ash hover:text-ink"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "financial" ? (
        <div className="pt-6">
          <ApiNotice source={fin.source} error={fin.error} onRetry={fin.reload} />

          <div className="mt-4 flex flex-wrap items-end gap-3">
            {[
              { key: "status", label: "Status", options: ["all", "Successful", "Pending", "Failed"] },
              { key: "payment_type", label: "Payment type", options: ["all", "instapay", "credit_card", "fawry_cash", "debit_card", "bank_transfer"] },
              {
                key: "category",
                label: "Category",
                options: [
                  "all",
                  "policy_question",
                  "payment_status",
                  "failed_payment_dispute",
                  "installment_inquiry",
                  "financial_calculation",
                  "complaint_escalation",
                  "financial_hardship",
                ],
              },
            ].map((sel) => (
              <label key={sel.key} className="block">
                <span className="block text-[10px] uppercase tracking-[0.1em] text-mist">{sel.label}</span>
                <select
                  value={filters[sel.key as keyof typeof filters]}
                  onChange={(e) => setFilters({ ...filters, [sel.key]: e.target.value })}
                  className="mt-1 w-[150px] border border-line bg-cream px-2.5 py-1.5 text-[12px] outline-none focus:border-ink/40"
                >
                  {sel.options.map((o) => (
                    <option key={o} value={o}>
                      {o.replace(/_/g, " ")}
                    </option>
                  ))}
                </select>
              </label>
            ))}
            {hasActiveFilters ? (
              <button
                type="button"
                onClick={() => setFilters({ status: "all", payment_type: "all", category: "all" })}
                className="btn-quiet py-1.5 text-[11.5px]"
              >
                إعادة ضبط الفلاتر
              </button>
            ) : null}
            <p className="ms-1 pb-1.5 text-[10.5px] leading-[14px] text-mist">
              {fin.source === "loading"
                ? "جاري إعادة حساب المؤشرات..."
                : "تُرسل الفلاتر مباشرة إلى الخادم لإعادة حساب المؤشرات والرسوم البيانية لحظيًا."}
            </p>
          </div>

          <div className="mt-6 grid grid-cols-4 gap-8 border-y border-hair py-4">
            {f.kpis.map((k) => (
              <div key={k.label}>
                <p className="text-[11.5px] text-ash">{k.label}</p>
                <p className="num mt-1 text-[24px] font-medium leading-7">{k.value}</p>
                {k.delta ? <p className="mt-0.5 text-[10.5px] text-mist">{k.delta}</p> : null}
              </div>
            ))}
          </div>

          <div className="mt-7 grid grid-cols-[1fr_356px]">
            <div className="pe-9">
              <Section top={false} eyebrow="Volume" title="Tickets per month">
                <div className="mt-3">
                  <AreaChart data={months} width={640} height={186} />
                </div>
              </Section>

              <Section className="mt-7" eyebrow="Profit vs target" title="The gap closes in December">
                <div className="mt-3 flex items-center gap-5 text-[10.5px] text-mist">
                  <span className="flex items-center gap-1.5">
                    <span className="h-[8px] w-[8px] bg-purple" />
                    profit
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="h-[8px] w-[8px] bg-biscuit" />
                    target
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="h-px w-[16px] border-t border-dashed border-ink" />
                    forecast (least squares)
                  </span>
                </div>
                <div className="mt-2">
                  <ProfitChart data={profitSeries} width={640} height={206} />
                </div>
                <ul className="mt-4 space-y-2 border-t border-hair pt-3">
                  {f.recommendations.map((r) => (
                    <li key={r} className="flex gap-2 text-[11.5px] leading-[16px] text-ash">
                      <span className="mt-[6px] h-[4px] w-[4px] shrink-0 rounded-full bg-yellow" />
                      {r}
                    </li>
                  ))}
                </ul>
              </Section>
            </div>

            <div className="border-s border-hair ps-7">
              <Section top={false} eyebrow="Geography" title="Tickets by city">
                <div className="mt-2">
                  <CityMap cities={f.cities} width={316} height={300} />
                </div>
                <div className="mt-1 space-y-1">
                  {f.cities.slice(0, 3).map((c) => (
                    <div key={c.name} className="flex items-baseline justify-between text-[11.5px]">
                      <span className="text-ash">{c.name}</span>
                      <span className="num">{fmtInt(c.volume)}</span>
                    </div>
                  ))}
                </div>
              </Section>

              <Section className="mt-7" eyebrow="Payments" title="How they pay">
                <div className="mt-3 flex items-center gap-5">
                  <Donut data={f.paymentMethods} size={116} />
                  <div className="flex-1 space-y-1.5">
                    {f.paymentMethods.map((p, i) => (
                      <div key={p.name} className="flex items-center gap-2 text-[11.5px]">
                        <span
                          className="h-[8px] w-[8px] shrink-0"
                          style={{ backgroundColor: DONUT[i % DONUT.length] }}
                        />
                        <span className="flex-1 text-ash">{p.name}</span>
                        <span className="num">{fmtPct(p.value)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </Section>

              <Section className="mt-7" eyebrow="Risk" title="Ticket risk bands">
                <div className="mt-3">
                  <HBars
                    data={f.ticketRisk.map((r) => ({ label: r.band, value: r.count }))}
                    tone="flame"
                    format={(v) => fmtInt(v)}
                  />
                </div>
              </Section>
            </div>
          </div>

          <Section className="mt-8" eyebrow="Preprocessing" title="What the cleaning pass removed">
            <div className="mt-3 grid grid-cols-[220px_1fr] gap-8">
              <div className="grid grid-cols-3 gap-4">
                {[
                  ["Rows in", f.preprocessing.rowsIn],
                  ["Rows out", f.preprocessing.rowsOut],
                  ["Dropped", f.preprocessing.dropped],
                ].map(([label, value]) => (
                  <div key={String(label)}>
                    <p className="text-[10.5px] text-mist">{label}</p>
                    <p className="num mt-0.5 text-[15px]">{fmtInt(Number(value))}</p>
                  </div>
                ))}
              </div>
              <ul className="space-y-1.5">
                {f.preprocessing.notes.map((n) => (
                  <li key={n} className="flex gap-2 text-[11px] leading-[16px] text-ash">
                    <span className="mt-[6px] h-[3px] w-[3px] shrink-0 rounded-full bg-mist" />
                    {n}
                  </li>
                ))}
              </ul>
            </div>
          </Section>
        </div>
      ) : null}

      {tab === "feedback" ? (
        <div className="pt-6">
          <ApiNotice source={fb.source} error={fb.error} onRetry={fb.reload} />
          <div className="mt-4 grid grid-cols-3 gap-8 border-y border-hair py-4">
            <div>
              <p className="text-[11.5px] text-ash">Average rating</p>
              <p className="num mt-1 text-[26px] font-medium leading-7">
                {Number.isFinite(fb.data.average) ? fb.data.average.toFixed(2) : "–"}
                <span className="text-[13px] font-normal text-mist"> / 5</span>
              </p>
            </div>
            <div>
              <p className="text-[11.5px] text-ash">Positive share</p>
              <p className="num mt-1 text-[26px] font-medium leading-7">{fmtPct(fb.data.positivePct)}</p>
            </div>
            <div>
              <p className="text-[11.5px] text-ash">NPS</p>
              <p className="num mt-1 text-[26px] font-medium leading-7">{Number.isFinite(fb.data.nps) ? fb.data.nps : "–"}</p>
            </div>
          </div>

          <div className="mt-7 grid grid-cols-[1fr_1fr] gap-9">
            <Section top={false} eyebrow="Distribution" title="How the stars fall">
              <div className="mt-4">
                <HBars
                  data={fb.data.stars.map((s) => ({ label: `${s.star} stars`, value: s.count }))}
                  format={(v) => fmtInt(v)}
                />
              </div>
            </Section>
            <Section top={false} eyebrow="Aspects" title="What people score you on">
              <div className="mt-4">
                <HBars
                  data={fb.data.aspects.map((a) => ({ label: a.name, value: a.score }))}
                  tone="yellow"
                  format={(v) => (Number.isFinite(v) ? v.toFixed(1) : "–")}
                />
              </div>
            </Section>
          </div>

          <Section className="mt-8" eyebrow="Reviews" title={`${fb.data.reviews.filter((r) => ratingFilter === "all" || String(r.rating) === ratingFilter).length} written in the last 30 days`}>
            <div className="mt-3 flex items-center gap-3">
              <label className="text-[11px] text-mist">
                تصفية حسب التقييم:
                <select
                  value={ratingFilter}
                  onChange={(e) => setRatingFilter(e.target.value)}
                  className="ms-2 border border-line bg-cream px-2 py-1 text-[12px] text-ink outline-none"
                >
                  <option value="all">الكل</option>
                  {["5", "4", "3", "2", "1"].map((star) => (
                    <option key={star} value={star}>
                      {star} نجوم
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <table className="mt-4 w-full border-collapse text-start">
              <thead>
                <tr className="border-b border-line">
                  {["Customer", "Rating", "Aspect", "Comment", "When"].map((h) => (
                    <th key={h} className="pb-1.5 text-[10px] font-medium uppercase tracking-[0.1em] text-mist">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {fb.data.reviews
                  .filter((r) => ratingFilter === "all" || String(r.rating) === ratingFilter)
                  .map((r) => (
                  <tr key={r.id} className="border-b border-hair">
                    <td className="py-2.5 text-[12.5px] font-medium">{r.customer}</td>
                    <td className="num py-2.5 text-[12px]">{Number.isFinite(r.rating) ? r.rating : "–"}</td>
                    <td className="py-2.5 text-[11.5px] text-ash">{r.aspect}</td>
                    <td className="max-w-[420px] py-2.5 text-[12px] leading-[17px] text-graphite">{r.comment}</td>
                    <td className="num py-2.5 text-[11px] text-mist">{r.at}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Section>
        </div>
      ) : null}

      {tab === "plans" ? (
        <div className="pt-6">
          <ApiNotice source={plans.source} error={plans.error} onRetry={plans.reload} />
          <Section top={false} eyebrow="Tenant plans" title={`${plans.data.filter((p) => planStatusFilter === "all" || p.status.toLowerCase() === planStatusFilter).length} plans on file`}>
            <div className="mt-3 flex items-center gap-3">
              <label className="text-[11px] text-mist">
                حالة الخطة:
                <select
                  value={planStatusFilter}
                  onChange={(e) => setPlanStatusFilter(e.target.value)}
                  className="ms-2 border border-line bg-cream px-2 py-1 text-[12px] text-ink outline-none"
                >
                  <option value="all">الكل</option>
                  {Array.from(new Set(plans.data.map((p) => p.status.toLowerCase()))).map((st) => (
                    <option key={st} value={st}>
                      {st}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <table className="mt-4 w-full border-collapse text-start">
              <thead>
                <tr className="border-b border-line">
                  {["Plan", "Merchant", "Total", "Financed", "Monthly", "Progress", "Status"].map((h) => (
                    <th key={h} className="pb-1.5 text-[10px] font-medium uppercase tracking-[0.1em] text-mist">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {plans.data
                  .filter((p) => planStatusFilter === "all" || p.status.toLowerCase() === planStatusFilter)
                  .map((p) => (
                  <tr key={p.id} className="border-b border-hair">
                    <td className="py-2.5 text-[12.5px] font-medium">{p.id}</td>
                    <td className="py-2.5 text-[11.5px] text-ash">{p.merchant || "–"}</td>
                    <td className="num py-2.5 text-[12px]">{egp(p.totalPrice)}</td>
                    <td className="num py-2.5 text-[12px]">{egp(p.financed)}</td>
                    <td className="num py-2.5 text-[12px]">{egp(p.monthly)}</td>
                    <td className="w-[140px] py-2.5 pe-4">
                      <Progress value={p.paid} max={p.months} />
                      <p className="num mt-1 text-[10px] text-mist">
                        {Number.isFinite(p.paid) ? `${p.paid}/${p.months}` : "–"}
                      </p>
                    </td>
                    <td className="py-2.5 text-[11px] text-graphite">{p.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Section>

          <div className="mt-8 grid grid-cols-[1fr_360px] gap-9">
            <Section top={false} eyebrow="Data quality" title="Pandas and NumPy cleaning report">
              <div className="mt-4 grid grid-cols-3 gap-6">
                {[
                  ["Rows in", f.preprocessing.rowsIn],
                  ["Rows out", f.preprocessing.rowsOut],
                  ["Dropped", f.preprocessing.dropped],
                ].map(([label, value]) => (
                  <div key={String(label)} className="border-s-2 border-biscuit ps-3">
                    <p className="text-[10.5px] text-mist">{label}</p>
                    <p className="num mt-0.5 text-[18px]">{fmtInt(Number(value))}</p>
                  </div>
                ))}
              </div>
              <ul className="mt-4 space-y-1.5">
                {f.preprocessing.notes.map((n) => (
                  <li key={n} className="flex gap-2 text-[11.5px] leading-[16px] text-ash">
                    <span className="mt-[6px] h-[3px] w-[3px] shrink-0 rounded-full bg-mist" />
                    {n}
                  </li>
                ))}
              </ul>
            </Section>

            <div className="border-s border-hair ps-7">
              <p className="eyebrow">Simulator</p>
              <p className="mt-2 text-[12px] leading-[18px] text-ash">
                The same simulator the customer sees, on the tenant's own rate sheet.
              </p>
              <Link href="/installments" className="btn-quiet mt-4">
                Open the simulator
                <IconArrowUpRight size={13} />
              </Link>
              <p className="mt-4 border-t border-hair pt-3 text-[10.5px] leading-[15px] text-mist">
                Committed monthly across active plans:{" "}
                <span className="num text-graphite">
                  {egp(plans.data.filter((p) => p.status === "active").reduce((s, p) => s + p.monthly, 0))}
                </span>
              </p>
            </div>
          </div>
        </div>
      ) : null}

      <p className="mt-10 border-t border-hair pt-4 text-[10.5px] text-mist">
        Source: {fin.source === "api" ? "GET /api/analytics/intelligence" : "lib/demo.ts"} · feedback{" "}
        {fb.source === "api" ? "GET /api/feedback/analytics" : "demo"} · plans{" "}
        {plans.source === "api" ? "GET /api/installments/plans" : "demo"} · total financed{" "}
        {egp(plans.data.reduce((s, p) => s + p.financed, 0))}
      </p>
    </div>
  );
}
