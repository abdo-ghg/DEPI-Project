"use client";

import { useState } from "react";
import Link from "next/link";
import { IconArrowUpRight, IconCheck, IconCopy, IconSpark } from "@/components/icons";
import { Field, PageHeader, Pill, Section, inputClass } from "@/components/ui";
import { api, normalizeTicket } from "@/lib/api";
import { demoTicket, samplePrompts } from "@/lib/demo";
import type { TicketAnalysis } from "@/lib/types";

export default function TicketAnalyzerPage() {
  const [message, setMessage] = useState(samplePrompts[0]);
  const [tx, setTx] = useState("TX-1042");
  const [result, setResult] = useState<TicketAnalysis>(demoTicket);
  const [state, setState] = useState<"idle" | "busy" | "api" | "demo">("idle");
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  async function analyze() {
    if (!message.trim()) {
      setError("Write a message first, or pick one of the presets.");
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
      setError(err instanceof Error ? err.message : "The analyzer call failed.");
    }
  }

  const sentimentTone = result.sentiment < -0.2 ? "flame" : result.sentiment > 0.2 ? "purple" : "quiet";

  return (
    <div>
      <PageHeader
        eyebrow="Staff · ticket analyzer"
        title="Run one message through the whole workflow"
        sub="Router, retrieval, calculator and guardrail in one pass. This is the view to open when a reply looks wrong."
        actions={
          <Link href="/staff/review-queue" className="btn-quiet">
            Open review queue
            <IconArrowUpRight size={13} />
          </Link>
        }
      />

      <div className="mt-8 grid grid-cols-[392px_1fr] border-t border-hair pt-7">
        <div className="pr-9">
          <Field label="Customer message">
            <textarea
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              rows={6}
              className={`${inputClass} resize-none leading-[19px]`}
            />
          </Field>

          <div className="mt-3">
            <Field label="Transaction" hint="Optional. Attaches the plan and the calculator context.">
              <input
                value={tx}
                onChange={(e) => setTx(e.target.value)}
                placeholder="TX-1042"
                className={`${inputClass} font-mono text-[12px]`}
              />
            </Field>
          </div>

          <div className="mt-5">
            <p className="eyebrow">Sample messages</p>
            <div className="mt-2 space-y-1.5">
              {samplePrompts.map((p, i) => (
                <button
                  key={p}
                  onClick={() => {
                    setMessage(p);
                    setState("idle");
                  }}
                  className={`block w-full border px-3 py-2 text-left text-[11.5px] leading-[16px] transition-colors ${
                    message === p ? "border-ink/30 bg-beige text-ink" : "border-line text-graphite hover:border-biscuit"
                  }`}
                >
                  <span className="num mr-2 text-[10px] text-mist">0{i + 1}</span>
                  {p}
                </button>
              ))}
            </div>
          </div>

          <button onClick={analyze} disabled={state === "busy"} className="btn-ink mt-5 w-full justify-center disabled:opacity-60">
            <IconSpark size={13} />
            {state === "busy" ? "Running the workflow…" : "Analyze message"}
          </button>

          {error ? (
            <p className="mt-3 border-l-2 border-yellow bg-butter px-3 py-2 text-[11px] leading-[16px] text-graphite">
              {error} The panel below is the seeded example, labelled demo.
            </p>
          ) : null}

          <p className="mt-4 border-t border-hair pt-3 text-[10.5px] leading-[15px] text-mist">
            Posts to <span className="font-mono">POST /api/tickets</span> with{" "}
            <span className="font-mono">message</span> and an optional{" "}
            <span className="font-mono">transaction_id</span>. Nothing is sent to the customer from this
            screen.
          </p>
        </div>

        <div>
          <div className="flex flex-wrap items-center gap-2">
            <Pill tone="ink">{result.workflowState.replace(/_/g, " ")}</Pill>
            <Pill tone="quiet">{result.category || "uncategorised"}</Pill>
            <Pill tone={sentimentTone as "flame" | "purple" | "quiet"} dot={sentimentTone === "flame" ? "bg-flame" : sentimentTone === "purple" ? "bg-purple" : "bg-mist"}>
              sentiment {Number.isFinite(result.sentiment) ? result.sentiment.toFixed(2) : "–"}
            </Pill>
            <Pill tone="yellow" dot="bg-yellow">
              {result.priority || "no priority"}
            </Pill>
            <span className="ml-auto text-[10.5px] text-mist">
              {state === "api" ? "live from the API" : state === "busy" ? "running" : "seeded example"}
            </span>
          </div>

          <div className="relative mt-6">
            <span className="absolute left-3 right-3 top-[9px] h-px bg-line" aria-hidden="true" />
            <div className="relative grid grid-cols-5 gap-3">
              {result.steps.map((s) => (
                <div key={s.name}>
                  <span
                    className={`grid h-[18px] w-[18px] place-items-center rounded-full border ${
                      s.state === "done"
                        ? "border-purple bg-purple text-cream"
                        : s.state === "running"
                          ? "border-ink bg-yellow text-ink"
                          : "border-line bg-cream text-mist"
                    }`}
                  >
                    {s.state === "done" ? <IconCheck size={10} /> : <span className="h-[4px] w-[4px] rounded-full bg-current" />}
                  </span>
                  <p className="mt-2 text-[11.5px] font-medium leading-4">{s.name}</p>
                  <p className="mt-0.5 text-[10px] leading-[14px] text-mist">{s.detail}</p>
                </div>
              ))}
            </div>
          </div>

          <Section className="mt-7" eyebrow="Draft reply" title="What the copilot would send">
            <div className="mt-3 bg-beige px-5 py-4">
              <p className="max-w-[640px] text-[14px] leading-[22px]">{result.draft || "No draft was returned."}</p>
              <div className="mt-3 flex items-center gap-3">
                <button
                  onClick={async () => {
                    try {
                      await navigator.clipboard.writeText(result.draft);
                    } catch {
                      /* clipboard blocked in the preview */
                    }
                    setCopied(true);
                  }}
                  className="flex items-center gap-1.5 text-[11px] text-graphite hover:text-ink"
                >
                  {copied ? <IconCheck size={12} className="text-purple" /> : <IconCopy size={12} />}
                  {copied ? "Copied" : "Copy draft"}
                </button>
                <span className="text-[10.5px] text-mist">Nothing is sent until a human approves it in the queue.</span>
              </div>
            </div>
          </Section>

          <div className="mt-7 grid grid-cols-[1fr_1fr] gap-8 border-t border-hair pt-6">
            <div>
              <p className="eyebrow">Verified facts</p>
              <ul className="mt-2.5 space-y-2">
                {result.facts.length ? (
                  result.facts.map((f) => (
                    <li key={f} className="flex gap-2 text-[11.5px] leading-[16px] text-graphite">
                      <IconCheck size={12} className="mt-[2px] shrink-0 text-purple" />
                      {f}
                    </li>
                  ))
                ) : (
                  <li className="text-[11.5px] text-mist">The API returned no fact list.</li>
                )}
              </ul>

              {result.calculator ? (
                <div className="mt-5 border border-line">
                  <div className="flex items-center justify-between border-b border-line px-3.5 py-2">
                    <p className="text-[11.5px] font-medium">{result.calculator.label}</p>
                    <Pill tone="quiet" dot="bg-yellow">
                      calculator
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
                      <span className="text-[11.5px] font-medium">{result.calculator.total.k}</span>
                      <span className="num text-[13px] font-medium">{result.calculator.total.v}</span>
                    </div>
                  ) : null}
                </div>
              ) : null}
            </div>

            <div>
              <p className="eyebrow">RAG snippets</p>
              <div className="mt-2.5 space-y-2">
                {result.snippets.length ? (
                  result.snippets.map((s, i) => (
                    <div key={`${s.document}-${i}`} className="border border-line px-3 py-2">
                      <div className="flex items-center gap-2">
                        <p className="truncate text-[11px] font-medium">{s.document}</p>
                        {Number.isFinite(s.score ?? NaN) ? (
                          <span className="num ml-auto text-[10px] text-mist">{(s.score as number).toFixed(2)}</span>
                        ) : null}
                      </div>
                      <p className="mt-1 text-[11px] leading-[15px] text-ash">{s.snippet}</p>
                    </div>
                  ))
                ) : (
                  <p className="text-[11.5px] text-mist">No passage came back above the threshold.</p>
                )}
              </div>
              {result.snippets.length === 0 ? (
                <p className="mt-2 border-l-2 border-flame bg-[#FFE7DF] px-3 py-2 text-[10.5px] leading-[15px] text-graphite">
                  Without a passage the reply cannot ship. This is the case that should end in a human
                  handoff, not a guess.
                </p>
              ) : null}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
