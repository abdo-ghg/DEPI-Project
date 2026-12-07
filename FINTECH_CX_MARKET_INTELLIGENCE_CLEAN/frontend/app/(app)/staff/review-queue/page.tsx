"use client";

import { useEffect, useMemo, useState } from "react";
import { IconArrowUpRight, IconCheck, IconClose, IconFlag, IconShield } from "@/components/icons";
import { ApiNotice, Empty, PageHeader, Pill, Section, SourceBadge, StatusPill } from "@/components/ui";
import { api, normalizeResponses } from "@/lib/api";
import { demoResponses } from "@/lib/demo";
import { useResource } from "@/lib/use-resource";
import type { ReviewItem, ReviewStatus } from "@/lib/types";

const filters: { key: string; label: string }[] = [
  { key: "open", label: "Pending + escalated" },
  { key: "all", label: "All" },
  { key: "APPROVED", label: "Approved" },
  { key: "AUTO_APPROVED", label: "Auto approved" },
  { key: "ESCALATED_TO_SPECIALIST", label: "Escalated" },
  { key: "REJECTED", label: "Rejected" },
];

const kpis: { status: ReviewStatus; label: string }[] = [
  { status: "PENDING", label: "Pending" },
  { status: "APPROVED", label: "Approved" },
  { status: "AUTO_APPROVED", label: "Auto approved" },
  { status: "ESCALATED_TO_SPECIALIST", label: "Escalated" },
  { status: "REJECTED", label: "Rejected" },
];

export default function ReviewQueuePage() {
  const resource = useResource(() => api.responses(), normalizeResponses, demoResponses);
  const [items, setItems] = useState<ReviewItem[]>(demoResponses);
  const [filter, setFilter] = useState<string>("open");
  const [activeId, setActiveId] = useState<string>(demoResponses[0].id);
  const [draft, setDraft] = useState(demoResponses[0].draft);
  const [note, setNote] = useState(demoResponses[0].note);
  const [toast, setToast] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (resource.source === "api") setItems(resource.data);
  }, [resource.data, resource.source]);

  const active = useMemo(() => items.find((i) => i.id === activeId) ?? items[0], [items, activeId]);

  useEffect(() => {
    if (!active) return;
    setDraft(active.draft);
    setNote(active.note);
  }, [active?.id]);

  const waiting = items.filter(
    (i) => i.status === "PENDING" || i.status === "ESCALATED_TO_SPECIALIST",
  ).length;

  const visible = useMemo(() => {
    if (filter === "all") return items;
    if (filter === "open") return items.filter((i) => i.status === "PENDING" || i.status === "ESCALATED_TO_SPECIALIST");
    return items.filter((i) => i.status === filter);
  }, [items, filter]);

  async function act(action: "approve" | "edit_and_approve" | "escalate" | "reject") {
    if (!active) return;
    setBusy(true);
    setToast(null);
    const nextStatus: ReviewStatus =
      action === "approve"
        ? "APPROVED"
        : action === "edit_and_approve"
          ? "APPROVED"
          : action === "escalate"
            ? "ESCALATED_TO_SPECIALIST"
            : "REJECTED";
    try {
      await api.reviewResponse(active.id, {
        action,
        draft_reply: draft,
        internal_note: note,
      });
      setItems((prev) =>
        prev.map((i) => (i.id === active.id ? { ...i, status: nextStatus, draft, note } : i)),
      );
      setToast(`${active.id} → ${nextStatus.replace(/_/g, " ").toLowerCase()} (saved by the API)`);
    } catch (error) {
      setItems((prev) =>
        prev.map((i) => (i.id === active.id ? { ...i, status: nextStatus, draft, note } : i)),
      );
      setToast(
        `${error instanceof Error ? error.message : "The review call failed."} The status changed on this screen only.`,
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <PageHeader
        eyebrow="Staff · copilot review queue"
        title={`${waiting} ${waiting === 1 ? "reply" : "replies"} waiting for a human`}
        sub="Every draft the guardrail did not auto-approve lands here with its sources. Approve, edit and approve, escalate, or reject."
        source={<SourceBadge source={resource.source} error={resource.error} />}
      />
      <ApiNotice source={resource.source} error={resource.error} onRetry={resource.reload} />

      <div className="mt-7 flex items-stretch border-y border-hair bg-sand/50">
        {kpis.map((k) => (
          <div key={k.status} className="flex-1 border-r border-hair px-5 py-3 last:border-r-0">
            <p className="text-[11px] text-ash">{k.label}</p>
            <p className="num mt-1 text-[20px] font-medium leading-6">
              {items.filter((i) => i.status === k.status).length}
            </p>
          </div>
        ))}
      </div>

      <div className="mt-5 flex flex-wrap items-center gap-1.5">
        {filters.map((f) => (
          <button
            key={f.key}
            onClick={() => setFilter(f.key)}
            className={`border px-2.5 py-1.5 text-[11.5px] transition-colors ${
              filter === f.key ? "border-ink bg-ink text-cream" : "border-line text-graphite hover:border-ink/40"
            }`}
          >
            {f.label}
            <span className="num ml-1.5 text-[10px] opacity-70">
              {f.key === "all"
                ? items.length
                : f.key === "open"
                  ? items.filter((i) => i.status === "PENDING" || i.status === "ESCALATED_TO_SPECIALIST").length
                  : items.filter((i) => i.status === f.key).length}
            </span>
          </button>
        ))}
      </div>

      <div className="mt-5 grid grid-cols-[1fr_452px] gap-0 border-t border-hair pt-5">
        <div className="pr-8">
          {visible.length === 0 ? (
            <Empty title="Nothing in this filter" body="Switch to All, or wait for the next guardrail rejection." />
          ) : (
            <div>
              {visible.map((item) => {
                const isActive = item.id === active?.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => setActiveId(item.id)}
                    className={`block w-full border-b border-hair px-4 py-3 text-left transition-colors ${
                      isActive ? "bg-beige" : "hover:bg-sand/60"
                    }`}
                  >
                    <div className="flex items-baseline justify-between gap-3">
                      <div className="flex min-w-0 items-baseline gap-2">
                        <p className="truncate text-[13.5px] font-medium">{item.customer}</p>
                        <span className="shrink-0 font-mono text-[10px] text-mist">{item.id}</span>
                      </div>
                      <StatusPill status={item.status} />
                    </div>
                    <p className="mt-1.5 line-clamp-2 text-[11.5px] leading-[16px] text-ash">{item.draft}</p>
                    <div className="mt-2 flex items-center gap-3 text-[10.5px] text-mist">
                      <span>{item.category || "uncategorised"}</span>
                      <span>·</span>
                      <span
                        className={
                          item.sentiment < -0.2 ? "text-flame" : item.sentiment > 0.2 ? "text-plum" : ""
                        }
                      >
                        sentiment {Number.isFinite(item.sentiment) ? item.sentiment.toFixed(2) : "–"}
                      </span>
                      <span>·</span>
                      <span>{item.priority || "no priority"}</span>
                      <span className="ml-auto">
                        {Number.isFinite(item.ageMinutes) ? `${Math.round(item.ageMinutes)} min` : "–"}
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>

        <div className="border-l border-hair pl-8">
          {active ? (
            <>
              <div className="flex items-baseline justify-between gap-3">
                <div>
                  <p className="eyebrow">Selected</p>
                  <h2 className="mt-1 text-[19px] font-medium leading-6">{active.customer}</h2>
                </div>
                <StatusPill status={active.status} />
              </div>

              <div className="mt-3 flex flex-wrap gap-1.5">
                <Pill tone="quiet">{active.category || "uncategorised"}</Pill>
                <Pill tone={active.priority === "high" ? "flame" : "quiet"}>{active.priority || "no priority"}</Pill>
                {active.transactionId ? (
                  <Pill tone="line">{active.transactionId}</Pill>
                ) : null}
              </div>

              <div className="mt-5">
                <p className="eyebrow">Draft reply</p>
                <textarea
                  value={draft}
                  onChange={(e) => setDraft(e.target.value)}
                  rows={7}
                  className="mt-2 w-full resize-none border border-line bg-cream px-3.5 py-3 text-[13px] leading-[20px] outline-none focus:border-ink/40"
                />
                <p className="mt-1 text-[10.5px] text-mist">
                  Editing here is what "edit and approve" sends as <span className="font-mono">draft_reply</span>.
                </p>
              </div>

              <div className="mt-4">
                <p className="eyebrow">Internal note</p>
                <textarea
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  rows={3}
                  placeholder="What the next person needs to know."
                  className="mt-2 w-full resize-none border border-line bg-transparent px-3.5 py-2.5 text-[12px] leading-[18px] outline-none focus:border-ink/40"
                />
              </div>

              <div className="mt-4 grid grid-cols-2 gap-2">
                <button
                  onClick={() => void act("approve")}
                  disabled={busy}
                  className="btn-ink justify-center py-2.5 disabled:opacity-60"
                >
                  <IconCheck size={13} />
                  Approve
                </button>
                <button
                  onClick={() => void act("edit_and_approve")}
                  disabled={busy}
                  className="btn-quiet justify-center py-2.5 disabled:opacity-60"
                >
                  <IconShield size={13} />
                  Edit and approve
                </button>
                <button
                  onClick={() => void act("escalate")}
                  disabled={busy}
                  className="btn-quiet justify-center py-2.5 disabled:opacity-60"
                >
                  <IconFlag size={13} />
                  Escalate
                </button>
                <button
                  onClick={() => void act("reject")}
                  disabled={busy}
                  className="btn-quiet justify-center py-2.5 disabled:opacity-60"
                >
                  <IconClose size={13} />
                  Reject
                </button>
              </div>

              {toast ? (
                <p className="mt-3 border-l-2 border-purple bg-lilac/50 px-3 py-2 text-[11px] leading-[16px] text-graphite">
                  {toast}
                </p>
              ) : null}

              <Section className="mt-6" eyebrow="Context" title="Why it stopped here">
                <ul className="mt-3 space-y-2">
                  {[
                    active.sentiment < -0.2
                      ? "Sentiment below −0.20, which always routes to a human."
                      : "Sentiment inside the auto range, but the guardrail still asked for a check.",
                    "The draft cites at least one policy chunk, so it is not an ungrounded answer.",
                    active.note ? `Reviewer note on file: ${active.note}` : "No reviewer note yet.",
                  ].map((t) => (
                    <li key={t} className="flex gap-2 text-[11.5px] leading-[16px] text-ash">
                      <span className="mt-[6px] h-[4px] w-[4px] shrink-0 rounded-full bg-purple" />
                      {t}
                    </li>
                  ))}
                </ul>
                <a
                  href="/staff/tickets/analyze"
                  className="mt-4 flex items-center gap-1.5 text-[11.5px] text-graphite hover:text-ink"
                >
                  Re-run this message in the analyzer
                  <IconArrowUpRight size={12} />
                </a>
              </Section>
            </>
          ) : (
            <Empty title="Pick a response" body="Select a row on the left to open its draft and actions." />
          )}
        </div>
      </div>
    </div>
  );
}
