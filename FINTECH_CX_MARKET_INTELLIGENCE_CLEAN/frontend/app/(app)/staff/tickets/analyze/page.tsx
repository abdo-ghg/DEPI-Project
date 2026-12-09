"use client";

import { useState } from "react";
import Link from "next/link";
import { IconArrowUpRight, IconCheck, IconCopy, IconSpark } from "@/components/icons";
import { Field, PageHeader, Pill, Section, inputClass } from "@/components/ui";
import { api, normalizeTicket } from "@/lib/api";
import { demoTicket, samplePrompts } from "@/lib/demo";
import { usePreferences } from "@/lib/preferences";
import type { TicketAnalysis } from "@/lib/types";

const STEP_AR: Record<string, string> = {
  Router: "التصنيف",
  RAG: "استرجاع السياسة",
  Calculator: "الحاسبة",
  Guardrail: "بوابة الأمان",
  "Human review": "المراجعة البشرية",
};

const AR_PROMPTS = [
  "دفعت القسط ومسمعش في حسابي، أعمل إيه؟",
  "عملية الدفع فشلت لكن المبلغ اتخصم من حسابي! رقم العملية TX-9003",
  "هل توجد رسوم أو غرامة عند السداد المبكر للأقساط؟",
  "احسب إجمالي 6 أقساط إذا كان القسط الواحد 1250 جنيه (6 x 1250)",
];

export default function TicketAnalyzerPage() {
  const { lang } = usePreferences();
  const isAr = lang === "ar";
  const prompts = isAr ? AR_PROMPTS : samplePrompts;

  const [message, setMessage] = useState(AR_PROMPTS[0]);
  const [tx, setTx] = useState("TX-9001");
  const [result, setResult] = useState<TicketAnalysis>(demoTicket);
  const [state, setState] = useState<"idle" | "busy" | "api" | "demo">("idle");
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  async function analyze() {
    if (!message.trim()) {
      setError(isAr ? "اكتب رسالة العميل أولاً أو اختر مثالاً جاهزًا." : "Write a message first, or pick one of the presets.");
      return;
    }
    setState("busy");
    setError(null);
    try {
      const raw = await api.analyzeTicket({ message, transaction_id: tx || undefined });
      setResult(normalizeTicket(raw, message));
      setState("api");
    } catch (err) {
      setResult({ ...demoTicket, message });
      setState("demo");
      setError(err instanceof Error ? err.message : isAr ? "فشل تحليل التذكرة." : "The analyzer call failed.");
    }
  }

  const sentimentTone = result.sentiment < -0.2 ? "flame" : result.sentiment > 0.2 ? "purple" : "quiet";

  return (
    <div>
      <PageHeader
        eyebrow={isAr ? "الموظف · تحليل التذاكر" : "Staff · ticket analyzer"}
        title={isAr ? "تشخيص وتحليل رسالة العميل بالكامل" : "Run one message through the whole workflow"}
        sub={
          isAr
            ? "يعرض التصنيف، استرجاع السياسات، الحاسبة المالية، وبوابة الأمان في خطوة واحدة قبل الرد على العميل."
            : "Router, retrieval, calculator and guardrail in one pass. This is the view to open when a reply looks wrong."
        }
        actions={
          <Link href="/staff/review-queue" className="btn-quiet">
            {isAr ? "فتح طابور المراجعة" : "Open review queue"}
            <IconArrowUpRight size={13} />
          </Link>
        }
      />

      <div className="mt-8 grid grid-cols-1 gap-8 border-t border-hair pt-7 lg:grid-cols-[380px_1fr]">
        <div className="border-b border-hair pb-7 lg:border-b-0 lg:border-e lg:pb-0 lg:pe-8">
          <Field label={isAr ? "نص رسالة العميل" : "Customer message"}>
            <textarea
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              rows={5}
              className={`${inputClass} resize-none leading-[21px]`}
            />
          </Field>

          <div className="mt-3">
            <Field label={isAr ? "رقم المعاملة" : "Transaction ID"} hint={isAr ? "اختياري، يربط بيانات المعاملة والحاسبة بالتحليل." : "Optional. Attaches transaction and calculator context."}>
              <input
                value={tx}
                onChange={(e) => setTx(e.target.value)}
                placeholder="TX-9001"
                className={`${inputClass} font-mono text-[12px]`}
              />
            </Field>
          </div>

          <div className="mt-5">
            <p className="eyebrow">{isAr ? "أمثلة جاهزة للتجربة" : "Sample messages"}</p>
            <div className="mt-2 space-y-1.5">
              {prompts.map((p, i) => (
                <button
                  key={p}
                  onClick={() => {
                    setMessage(p);
                    setState("idle");
                  }}
                  className={`block w-full border px-3 py-2 text-start text-[12px] leading-[18px] transition-colors ${
                    message === p ? "border-ink/30 bg-beige text-ink" : "border-line text-graphite hover:border-biscuit"
                  }`}
                >
                  <span className="num me-2 text-[10px] text-mist">0{i + 1}</span>
                  {p}
                </button>
              ))}
            </div>
          </div>

          <button onClick={analyze} disabled={state === "busy"} className="btn-ink mt-5 w-full justify-center disabled:opacity-60">
            <IconSpark size={13} />
            {state === "busy" ? (isAr ? "جاري التحليل…" : "Running the workflow…") : (isAr ? "تحليل الرسالة" : "Analyze message")}
          </button>

          {error ? (
            <p className="mt-3 border-s-2 border-yellow bg-butter px-3 py-2 text-[11px] leading-[16px] text-graphite">
              {error}
            </p>
          ) : null}

          <p className="mt-4 border-t border-hair pt-3 text-[11px] leading-[16px] text-mist">
            {isAr
              ? "يتم اختبار الرسالة داخليًا عبر الخادم ولا يُرسل أي رد للعميل من هذه الشاشة."
              : "Posts to POST /api/tickets internally. Nothing is sent to the customer from this screen."}
          </p>
        </div>

        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <Pill tone="ink">{result.workflowState.replace(/_/g, " ")}</Pill>
            <Pill tone="quiet">{result.category || (isAr ? "غير مصنف" : "uncategorised")}</Pill>
            <Pill tone={sentimentTone as "flame" | "purple" | "quiet"} dot={sentimentTone === "flame" ? "bg-flame" : sentimentTone === "purple" ? "bg-purple" : "bg-mist"}>
              {isAr ? "المشاعر" : "sentiment"} {Number.isFinite(result.sentiment) ? result.sentiment.toFixed(2) : "–"}
            </Pill>
            <Pill tone="yellow" dot="bg-yellow">
              {result.priority || (isAr ? "عادي" : "no priority")}
            </Pill>
            <span className="ms-auto text-[11px] text-mist">
              {state === "api" ? (isAr ? "نتيجة مباشرة من الخادم" : "live from the API") : state === "busy" ? (isAr ? "جاري التنفيذ" : "running") : (isAr ? "مثال استرشادي" : "seeded example")}
            </span>
          </div>

          <div className="relative mt-6 border border-hair bg-sand/40 p-4">
            <div className="grid grid-cols-5 gap-3">
              {result.steps.map((s) => (
                <div key={s.name} className="min-w-0">
                  <span
                    className={`grid h-[20px] w-[20px] place-items-center rounded-full border ${
                      s.state === "done"
                        ? "border-purple bg-purple text-cream"
                        : s.state === "running"
                          ? "border-ink bg-yellow text-ink"
                          : "border-line bg-cream text-mist"
                    }`}
                  >
                    {s.state === "done" ? <IconCheck size={10} /> : <span className="h-[4px] w-[4px] rounded-full bg-current" />}
                  </span>
                  <p className="mt-2 text-[12px] font-medium leading-4">{isAr ? (STEP_AR[s.name] ?? s.name) : s.name}</p>
                  <p className="mt-0.5 break-words text-[10.5px] leading-[15px] text-mist">{s.detail}</p>
                </div>
              ))}
            </div>
          </div>

          <Section className="mt-7" eyebrow={isAr ? "الرد المقترح" : "Draft reply"} title={isAr ? "الرد الذي سيصل للعميل" : "What the copilot would send"}>
            <div className="mt-3 bg-beige px-5 py-4">
              <p className="max-w-[680px] whitespace-pre-line text-[14px] leading-[23px]">{result.draft || (isAr ? "لم يتم توليد رد." : "No draft was returned.")}</p>
              <div className="mt-3 flex flex-wrap items-center gap-3">
                <button
                  onClick={async () => {
                    try {
                      await navigator.clipboard.writeText(result.draft);
                    } catch {
                      /* clipboard blocked */
                    }
                    setCopied(true);
                  }}
                  className="flex items-center gap-1.5 text-[11.5px] text-graphite hover:text-ink"
                >
                  {copied ? <IconCheck size={12} className="text-purple" /> : <IconCopy size={12} />}
                  {copied ? (isAr ? "تم النسخ" : "Copied") : (isAr ? "نسخ الرد" : "Copy draft")}
                </button>
                <span className="text-[11px] text-mist">
                  {isAr ? "لا يُرسل للعميل في الحالات الحساسة إلا بعد موافقة الموظف." : "Nothing is sent until a human approves it in the queue."}
                </span>
              </div>
            </div>
          </Section>

          <div className="mt-7 grid grid-cols-1 gap-8 border-t border-hair pt-6 md:grid-cols-2">
            <div>
              <p className="eyebrow">{isAr ? "الحقائق الموثّقة" : "Verified facts"}</p>
              <ul className="mt-2.5 space-y-2">
                {result.facts.length ? (
                  result.facts.map((f) => (
                    <li key={f} className="flex gap-2 text-[12px] leading-[18px] text-graphite">
                      <IconCheck size={12} className="mt-[3px] shrink-0 text-purple" />
                      <span className="min-w-0 break-words">{f}</span>
                    </li>
                  ))
                ) : (
                  <li className="text-[12px] text-mist">{isAr ? "لا توجد حقائق إضافية لهذه الرسالة." : "The API returned no fact list."}</li>
                )}
              </ul>

              {result.calculator ? (
                <div className="mt-5 border border-line">
                  <div className="flex items-center justify-between border-b border-line px-3.5 py-2">
                    <p className="text-[12px] font-medium">{result.calculator.label}</p>
                    <Pill tone="quiet" dot="bg-yellow">
                      {isAr ? "الحاسبة" : "calculator"}
                    </Pill>
                  </div>
                  <dl className="px-3.5 py-2.5">
                    {result.calculator.rows.map((r) => (
                      <div key={r.k} className="flex items-baseline justify-between py-[2px]">
                        <dt className="text-[11.5px] text-ash">{r.k}</dt>
                        <dd className="num text-[11.5px]">{r.v}</dd>
                      </div>
                    ))}
                  </dl>
                  {result.calculator.total ? (
                    <div className="flex items-baseline justify-between border-t border-line px-3.5 py-2">
                      <span className="text-[12px] font-medium">{result.calculator.total.k}</span>
                      <span className="num text-[13px] font-medium">{result.calculator.total.v}</span>
                    </div>
                  ) : null}
                </div>
              ) : null}
            </div>

            <div>
              <p className="eyebrow">{isAr ? "مقاطع السياسات المسترجعة (RAG)" : "RAG snippets"}</p>
              <div className="mt-2.5 space-y-2">
                {result.snippets.length ? (
                  result.snippets.map((s, i) => (
                    <div key={`${s.document}-${i}`} className="border border-line px-3 py-2">
                      <div className="flex items-center gap-2">
                        <p className="truncate text-[11.5px] font-medium">{s.document}</p>
                        {Number.isFinite(s.score ?? NaN) ? (
                          <span className="num ms-auto text-[10px] text-mist">{(s.score as number).toFixed(2)}</span>
                        ) : null}
                      </div>
                      <p className="mt-1 text-[11.5px] leading-[17px] text-ash">{s.snippet}</p>
                    </div>
                  ))
                ) : (
                  <p className="text-[12px] text-mist">{isAr ? "لم يتم استرجاع مقاطع سياسات مطابقة." : "No passage came back above the threshold."}</p>
                )}
              </div>
              {result.snippets.length === 0 ? (
                <p className="mt-2 border-s-2 border-flame bg-[#FFE7DF] px-3 py-2 text-[11px] leading-[16px] text-graphite">
                  {isAr
                    ? "بدون نص سياسة مطابق، لا يتم الرد تلقائيًا وتُحوّل الحالة للمراجعة البشرية."
                    : "Without a passage the reply cannot ship. This is the case that should end in a human handoff."}
                </p>
              ) : null}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
