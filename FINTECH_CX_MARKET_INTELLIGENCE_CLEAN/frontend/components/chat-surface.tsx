"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { IconArrowUpRight, IconClock, IconPlus, IconSend, IconShield } from "@/components/icons";
import { ApiNotice, Pill, StatusPill, inputClass } from "@/components/ui";
import { api, normalizeConversation, normalizeConversations } from "@/lib/api";
import { demoConversations, quickActions } from "@/lib/demo";
import { usePreferences } from "@/lib/preferences";
import { useResource } from "@/lib/use-resource";
import type { ChatMessage, Conversation } from "@/lib/types";

const statePill = (state: ChatMessage["state"], lang: "ar" | "en") => {
  if (state === "auto") return <Pill tone="purple" dot="bg-purple">{lang === "ar" ? "رد تلقائي" : "auto reply"}</Pill>;
  if (state === "pending") return <Pill tone="yellow" dot="bg-yellow">{lang === "ar" ? "قيد المراجعة" : "pending review"}</Pill>;
  if (state === "escalated") return <Pill tone="flame" dot="bg-flame">{lang === "ar" ? "مصعّدة" : "escalated"}</Pill>;
  return null;
};

function renderFormattedText(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, idx) =>
    part.startsWith("**") && part.endsWith("**") && part.length > 4 ? (
      <strong key={idx} className="font-semibold text-ink">
        {part.slice(2, -2)}
      </strong>
    ) : (
      <span key={idx}>{part}</span>
    ),
  );
}

export function ChatSurface({
  variant,
  initialProductId,
}: {
  variant: "client" | "staff";
  initialProductId?: string;
}) {
  const { lang } = usePreferences();
  const isAr = lang === "ar";
  const resource = useResource(
    () => api.conversations(),
    (raw) => normalizeConversations(raw),
    demoConversations,
  );
  const [convs, setConvs] = useState<Conversation[]>([
    {
      id: "local-init",
      title: "محادثة جديدة",
      updatedAt: "الآن",
      status: "open",
      messages: [],
    },
  ]);
  const [activeId, setActiveId] = useState<string>("local-init");
  const [draft, setDraft] = useState("");
  const [txId, setTxId] = useState("");
  const [productCtx, setProductCtx] = useState<string>(initialProductId ?? "");
  const [sendError, setSendError] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const scroller = useRef<HTMLDivElement | null>(null);
  const autoTriggeredRef = useRef<string | null>(null);

  useEffect(() => {
    if (resource.source === "api") {
      if (resource.data.length) {
        setConvs((prev) => {
          const prevMap = new Map(prev.map((c) => [c.id, c]));
          const localPending = prev.filter((c) => c.id.startsWith("local-prod-") || (c.id.startsWith("local-") && c.messages.length > 0));
          const merged = resource.data.map((c) => {
            const existing = prevMap.get(c.id);
            return existing && existing.messages.length > c.messages.length
              ? { ...c, messages: existing.messages }
              : c;
          });
          const mergedIds = new Set(merged.map((c) => c.id));
          return [...localPending.filter((c) => !mergedIds.has(c.id)), ...merged];
        });
        setActiveId((id) => {
          if (id.startsWith("local-prod-") || autoTriggeredRef.current) return id;
          return resource.data.some((c) => c.id === id) ? id : resource.data[0].id;
        });
      } else if (!autoTriggeredRef.current) {
        setConvs([
          {
            id: "local-init",
            title: "New conversation",
            updatedAt: "now",
            status: "open",
            messages: [],
          },
        ]);
        setActiveId("local-init");
      }
    } else if (resource.data.length && !autoTriggeredRef.current) {
      setConvs(resource.data);
      setActiveId(resource.data[0].id);
    }
  }, [resource.data, resource.source]);

  const active = useMemo(
    () => convs.find((c) => c.id === activeId) ?? convs[0],
    [convs, activeId],
  );

  useEffect(() => {
    if (!activeId || activeId.startsWith("local-") || resource.source !== "api") return;
    let alive = true;
    api
      .conversation(activeId)
      .then((raw) => {
        if (!alive) return;
        const full = normalizeConversation(raw, activeId);
        setConvs((prev) =>
          prev.map((c) => (c.id === activeId ? { ...c, messages: full.messages } : c)),
        );
      })
      .catch(() => {
        /* ignore fetch error for thread details */
      });
    return () => {
      alive = false;
    };
  }, [activeId, resource.source]);

  useEffect(() => {
    scroller.current?.scrollTo({ top: scroller.current.scrollHeight });
  }, [active?.messages.length, activeId]);

  function newConversation() {
    const id = `local-${Date.now()}`;
    const fresh: Conversation = {
      id,
      title: "محادثة جديدة",
      updatedAt: "الآن",
      status: "open",
      messages: [],
    };
    setConvs((prev) => [fresh, ...prev]);
    setActiveId(id);
  }

  async function send(text: string, overrideProductId?: string) {
    if (!text.trim() || !active) return;
    const pidToSend = (overrideProductId ?? productCtx).trim() || undefined;
    const message: ChatMessage = {
      id: `local-${Date.now()}`,
      role: "user",
      text: text.trim(),
      at: "now",
      transactionId: txId.trim() || undefined,
    };
    setConvs((prev) =>
      prev.map((c) => (c.id === active.id ? { ...c, messages: [...c.messages, message] } : c)),
    );
    setDraft("");
    setSendError(null);
    setSending(true);
    try {
      const raw = await api.sendMessage({
        conversation_id: active.id.startsWith("local-") || active.id.startsWith("conv-") ? undefined : active.id,
        message: message.text,
        transaction_id: message.transactionId,
        product_id: pidToSend,
      });
      const updated = normalizeConversation(raw, active.id);
      const nextId = updated.id || active.id;
      if (nextId !== active.id) setActiveId(nextId);
      setConvs((prev) =>
        prev.map((c) =>
          c.id === active.id
            ? {
                ...c,
                id: nextId,
                title: c.title === "محادثة جديدة" || c.title === "New conversation" ? message.text.slice(0, 60) : c.title,
                messages: [...c.messages, ...updated.messages.filter((m) => m.role !== "user")],
              }
            : c,
        ),
      );
    } catch (error) {
      setSendError(
        error instanceof Error
          ? `${error.message}`
          : isAr
            ? "تعذر إرسال الرسالة."
            : "The message was not delivered.",
      );
    } finally {
      setSending(false);
    }
  }

  // Auto-open a fresh Sales Agent consultation when arriving from Marketplace "Ask AI / Calculate Installment"
  useEffect(() => {
    if (!initialProductId || autoTriggeredRef.current === initialProductId) return;
    autoTriggeredRef.current = initialProductId;
    setProductCtx(initialProductId);
    const id = `local-prod-${Date.now()}`;
    const promptText = isAr
      ? `احسب لي خطة التقسيط والعروض المتاحة على المنتج (${initialProductId})`
      : `Calculate installment plans and active offers for product (${initialProductId})`;
    const fresh: Conversation = {
      id,
      title: isAr ? `تقسيط ${initialProductId}` : `Installments · ${initialProductId}`,
      updatedAt: isAr ? "الآن" : "now",
      status: "open",
      messages: [
        {
          id: `local-u-${Date.now()}`,
          role: "user",
          text: promptText,
          at: isAr ? "الآن" : "now",
        },
      ],
    };
    setConvs((prev) => [fresh, ...prev]);
    setActiveId(id);
    setSending(true);
    api
      .sendMessage({ message: promptText, product_id: initialProductId })
      .then((raw) => {
        const updated = normalizeConversation(raw, id);
        const nextId = updated.id || id;
        setActiveId(nextId);
        setConvs((prev) =>
          prev.map((c) =>
            c.id === id
              ? { ...c, id: nextId, messages: [...c.messages, ...updated.messages.filter((m) => m.role !== "user")] }
              : c,
          ),
        );
      })
      .catch((err) => {
        setSendError(err instanceof Error ? err.message : "Failed to load product context.");
      })
      .finally(() => setSending(false));
  }, [initialProductId, isAr]);

  return (
    <div className="grid h-[calc(100vh-72px)] grid-cols-[304px_1fr] overflow-hidden">
      <div className="flex min-h-0 flex-col border-e border-hair">
        <div className="flex items-center justify-between px-6 pb-3 pt-5">
          <div>
            <h1 className="text-title font-medium">{isAr ? "المحادثة الذكية" : "Support chat"}</h1>
            <p className="mt-1 text-[11px] text-mist">
              {variant === "staff"
                ? isAr
                  ? "مساحة اختبار الموظف"
                  : "staff test surface"
                : isAr
                  ? "الردود موثقة من السياسات"
                  : "answers cite your policy"}
            </p>
          </div>
          <button onClick={newConversation} className="btn-quiet px-2.5 py-1.5">
            <IconPlus size={13} />
            {isAr ? "جديدة" : "New"}
          </button>
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto border-t border-hair">
          {convs.map((c) => {
            const isActive = c.id === active?.id;
            return (
              <button
                key={c.id}
                onClick={() => setActiveId(c.id)}
                className={`block w-full border-b border-hair px-6 py-3.5 text-start transition-colors ${
                  isActive ? "bg-beige" : "hover:bg-sand/60"
                }`}
              >
                <div className="flex items-baseline justify-between gap-2">
                  <p className="truncate text-[13px] font-medium leading-[18px]">{c.title}</p>
                  <span className="num shrink-0 text-[10.5px] text-mist">{c.updatedAt}</span>
                </div>
                <div className="mt-1.5 flex items-center gap-2">
                  <span className="text-[10.5px] text-mist">
                    {isAr ? `${c.messages.length} رسالة` : `${c.messages.length} messages`}
                  </span>
                  <span className="ms-auto">
                    <StatusPill status={c.status === "open" ? "ACTIVE" : c.status.toUpperCase()} />
                  </span>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      <div className="flex min-h-0 flex-col">
        <div className="flex items-center gap-4 border-b border-hair px-8 py-3.5">
          <div className="min-w-0">
            <div className="flex items-center gap-2.5">
              <h2 className="truncate text-[16px] font-medium leading-6">{active?.title ?? "المحادثة"}</h2>
              {active ? <span className="text-[10.5px] text-mist">#{active.id}</span> : null}
            </div>
            <p className="mt-0.5 text-[11px] text-mist">
              {variant === "staff"
                ? isAr ? "عرض الموظف · نفس المحادثة التي يراها العميل" : "Staff view · mirrors customer conversation"
                : isAr ? "FinPulse للتمويل · المساعد الذكي للدعم والمبيعات" : "FinPulse · Support & Sales AI"}
            </p>
          </div>
          <div className="ms-auto flex items-center gap-2">
            <span className="flex items-center gap-1.5 border border-line px-2 py-1 text-[10.5px] text-graphite">
              <IconShield size={11} className="text-purple" />
              {isAr ? "موثّق من السياسات" : "Policy grounded"}
            </span>
            {variant === "staff" ? (
              <Link href="/staff/tickets/analyze" className="btn-quiet py-1.5">
                {isAr ? "فتح في المحلل" : "Open in analyzer"}
                <IconArrowUpRight size={12} />
              </Link>
            ) : null}
          </div>
        </div>

        <div ref={scroller} className="min-h-0 flex-1 overflow-y-auto px-8 py-6">
          {resource.source === "demo" ? (
            <div className="-mt-2 mb-4">
              <ApiNotice source={resource.source} error={resource.error} onRetry={resource.reload} />
            </div>
          ) : null}

          <div className="space-y-5">
            {(active?.messages ?? []).length === 0 ? (
              <div className="border border-dashed border-line px-5 py-8 text-center">
                <p className="text-[13px] font-medium">{isAr ? "لا توجد رسائل بعد" : "No messages yet"}</p>
                <p className="mx-auto mt-1 max-w-[340px] text-[11.5px] leading-[16px] text-mist">
                  {isAr
                    ? "اكتب سؤالك بالأسفل أو اختر أحد الاختصارات السريعة."
                    : "Type your question below or pick one of the quick shortcuts."}
                </p>
              </div>
            ) : null}

            {(active?.messages ?? []).map((msg) => {
              if (msg.role === "user") {
                return (
                  <div key={msg.id} className="flex justify-end">
                    <div className="max-w-[520px]">
                      <div className="mb-1 flex items-center justify-end gap-2 text-[10.5px] text-mist">
                        {msg.transactionId ? (
                          <span className="font-mono text-[10px] text-graphite">{msg.transactionId}</span>
                        ) : null}
                        <span>{msg.at}</span>
                      </div>
                      <p className="bg-sand px-4 py-2.5 text-[14px] leading-[21px]">{msg.text}</p>
                    </div>
                  </div>
                );
              }
              if (msg.role === "system") {
                return (
                  <p key={msg.id} className="text-center text-[11px] text-mist">
                    {msg.text}
                  </p>
                );
              }
              return (
                <div key={msg.id} className="flex gap-3">
                  <span className="mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-full bg-purple text-[10px] font-medium text-cream">
                    FP
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <span className="text-[10.5px] text-mist">FinPulse · {msg.at}</span>
                      {statePill(msg.state, lang)}
                    </div>
                    <div className="mt-1.5 border-s-2 border-purple/45 ps-3.5">
                      <p className="max-w-[620px] whitespace-pre-line text-[14px] leading-[23px]">{renderFormattedText(msg.text)}</p>
                      {msg.productCards && msg.productCards.length > 0 ? (
                        <div className="mt-3 grid max-w-[680px] gap-3 sm:grid-cols-2">
                          {msg.productCards.map((card) => (
                            <div
                              key={`${msg.id}-${card.product_id}`}
                              className="flex flex-col overflow-hidden border border-line bg-cream transition-colors hover:border-ink/40"
                            >
                              <div className="relative h-[128px] w-full bg-sand">
                                {card.image ? (
                                  // eslint-disable-next-line @next/next/no-img-element
                                  <img
                                    src={card.image}
                                    alt={card.title}
                                    className="h-full w-full object-cover"
                                  />
                                ) : null}
                                {card.offer_badge ? (
                                  <span className="absolute start-2 top-2 bg-yellow px-2 py-0.5 text-[10px] font-semibold text-ink">
                                    {card.offer_badge}
                                  </span>
                                ) : null}
                              </div>
                              <div className="flex flex-1 flex-col p-3.5">
                                <p className="text-[13px] font-medium leading-4 text-ink">{card.title}</p>
                                {card.merchant_name ? (
                                  <p className="mt-0.5 text-[10.5px] text-mist">{card.merchant_name}</p>
                                ) : null}
                                <div className="mt-2.5 flex items-baseline justify-between gap-2 bg-sand/70 px-2.5 py-2">
                                  <div>
                                    <p className="num text-[16px] font-semibold leading-5 text-plum">
                                      {card.monthly_installment} {isAr ? "ج.م/شهر" : "EGP/mo"}
                                    </p>
                                    <p className="mt-0.5 text-[10px] text-graphite">{card.plan_label}</p>
                                  </div>
                                  <div className="text-end">
                                    <p className="num text-[11px] text-mist">
                                      {isAr ? "الإجمالي" : "Total"}
                                    </p>
                                    <p className="num text-[11.5px] font-medium text-ink">
                                      {card.total_price} EGP
                                    </p>
                                  </div>
                                </div>
                                <Link
                                  href={card.checkout_url}
                                  className="btn-ink mt-3 w-full justify-center py-1.5 text-[11.5px]"
                                >
                                  {isAr ? "اطلب الآن بالتقسيط" : "Order Now with Installments"}
                                  <IconArrowUpRight size={12} />
                                </Link>
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : null}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="border-t border-hair px-8 py-3.5">
          {sendError ? (
            <p className="mb-2 flex items-center gap-2 text-[11px] text-flame">
              <IconClock size={12} />
              {sendError}
            </p>
          ) : null}

          <div className="mb-2.5 flex flex-wrap gap-1.5">
            {(isAr
              ? [
                  "عندكم عروض على موبايلات سامسونج؟",
                  "عايز لابتوب في حدود 15 ألف بالتقسيط",
                  ...quickActions.slice(0, 4),
                ]
              : [
                  "Do you have 0% BNPL offers on Samsung phones?",
                  "I need a laptop under 15,000 EGP with installments",
                  "I paid my installment and it hasn't appeared, what should I do?",
                  "What are the due dates and grace period?",
                  "What are the early settlement terms and fees?",
                ]
            ).map((q) => (
              <button
                key={q}
                onClick={() => void send(q)}
                className="border border-line px-2 py-1 text-[10.5px] text-graphite transition-colors hover:border-ink/40 hover:text-ink"
              >
                {q}
              </button>
            ))}
          </div>

          <div className="flex items-end gap-2">
            <div className="flex-1 border border-line focus-within:border-ink/40">
              <textarea
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    void send(draft);
                  }
                }}
                rows={2}
                placeholder={isAr ? "اسأل عن خطة تقسيط، رسوم، أو عملية دفع…" : "Ask about a plan, a fee, or a payment…"}
                className="block w-full resize-none bg-transparent px-3.5 pt-2.5 text-[13px] leading-5 outline-none"
              />
              <div className="flex items-center gap-2 px-3 pb-2">
                <span className="text-[10px] uppercase tracking-[0.1em] text-mist">{isAr ? "معاملة" : "TX"}</span>
                <input
                  value={txId}
                  onChange={(e) => setTxId(e.target.value)}
                  placeholder="TX-9001"
                  className="w-[92px] border-b border-line bg-transparent py-0.5 font-mono text-[11px] outline-none focus:border-ink/40"
                />
                {productCtx ? (
                  <span className="inline-flex items-center gap-1 bg-lilac px-2 py-0.5 text-[10px] font-medium text-plum">
                    {productCtx}
                    <button
                      type="button"
                      onClick={() => setProductCtx("")}
                      className="ms-1 text-plum/70 hover:text-plum"
                      title={isAr ? "إزالة سياق المنتج" : "Clear product context"}
                    >
                      ×
                    </button>
                  </span>
                ) : (
                  <span className="text-[10.5px] text-mist">
                    {isAr ? "اختياري، يربط رقم المعاملة بالرسالة" : "optional, attaches transaction ID"}
                  </span>
                )}
                <button
                  onClick={() => void send(draft)}
                  disabled={sending}
                  className="btn-ink ms-auto py-1.5 disabled:opacity-60"
                >
                  {sending ? (isAr ? "جاري الإرسال…" : "Sending…") : (isAr ? "إرسال" : "Send")}
                  <IconSend size={12} />
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
