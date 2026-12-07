"use client";

import { useEffect, useState } from "react";
import { IconSearch } from "@/components/icons";
import {
  ApiNotice,
  Empty,
  PageHeader,
  Pill,
  Progress,
  Section,
  SourceBadge,
  StatusPill,
  egp,
  fmtInt,
} from "@/components/ui";
import { api, normalizeTransaction, normalizeTransactions } from "@/lib/api";
import { demoTransactions } from "@/lib/demo";
import { useResource } from "@/lib/use-resource";
import type { Transaction } from "@/lib/types";

export default function TransactionsPage() {
  const all = useResource(() => api.transactions(), normalizeTransactions, demoTransactions);
  const [rows, setRows] = useState<Transaction[]>(demoTransactions);
  const [selected, setSelected] = useState<Transaction | null>(demoTransactions[0]);
  const [query, setQuery] = useState("TX-1042");
  const [note, setNote] = useState<{ tone: "error" | "info"; text: string } | null>(null);

  useEffect(() => {
    if (all.source === "api" && all.data.length) {
      setRows(all.data);
      setSelected((cur) => (cur ? all.data.find((t) => t.id === cur.id) ?? all.data[0] : all.data[0]));
    }
  }, [all.data, all.source]);

  async function find(id: string) {
    const wanted = id.trim().toUpperCase();
    if (!wanted) return;
    setNote(null);
    try {
      const raw = await api.transaction(wanted);
      const found = normalizeTransaction(raw);
      if (found) {
        setSelected(found);
        setRows((prev) => (prev.some((r) => r.id === found.id) ? prev : [found, ...prev]));
        return;
      }
      setNote({ tone: "info", text: "The API answered but the payload had no transaction in it." });
    } catch (error) {
      const local = rows.find((r) => r.id.toUpperCase() === wanted);
      if (local) {
        setSelected(local);
        setNote({
          tone: "info",
          text: `${error instanceof Error ? error.message : "Lookup failed."} Showing the row from the loaded list instead.`,
        });
      } else {
        setNote({
          tone: "error",
          text: `${error instanceof Error ? error.message : "Lookup failed."} ${wanted} is not in the loaded list either.`,
        });
      }
    }
  }

  return (
    <div>
      <PageHeader
        eyebrow="Staff · transactions"
        title="One transaction, then all of them"
        sub="Search an id to open the card a customer is asking about, or scan the tenant's whole book below."
        source={<SourceBadge source={all.source} error={all.error} />}
        actions={
          <button onClick={all.reload} className="btn-quiet">
            Refresh list
          </button>
        }
      />
      <ApiNotice source={all.source} error={all.error} onRetry={all.reload} />

      <div className="mt-6 flex items-center gap-2">
        <div className="flex w-[320px] items-center gap-2 border border-line px-3 py-2">
          <IconSearch size={15} className="text-mist" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") void find(query);
            }}
            placeholder="TX-1042"
            className="w-full bg-transparent font-mono text-[12px] outline-none"
          />
        </div>
        <button onClick={() => void find(query)} className="btn-ink">
          Find transaction
        </button>
        <span className="text-[11px] text-mist">GET /api/transactions/{"{transaction_id}"}</span>
      </div>

      {note ? (
        <p
          className={`mt-3 border-l-2 px-3 py-2 text-[11.5px] leading-[16px] ${
            note.tone === "error"
              ? "border-flame bg-[#FFE7DF] text-graphite"
              : "border-yellow bg-butter text-graphite"
          }`}
        >
          {note.text}
        </p>
      ) : null}

      <div className="mt-7 grid grid-cols-[1fr_336px] border-t border-hair pt-7">
        <div className="pr-9">
          {selected ? (
            <div>
              <div className="flex items-start justify-between gap-6">
                <div>
                  <p className="eyebrow">Transaction</p>
                  <p className="num mt-1 font-mono text-[15px]">{selected.id}</p>
                  <p className="mt-2 text-[13px] text-ash">{selected.customer || "Customer not named"}</p>
                </div>
                <StatusPill status={selected.status || "ACTIVE"} />
              </div>

              <p className="num mt-5 text-[34px] font-medium leading-9 tracking-[-0.02em]">
                {egp(selected.amount)}
              </p>
              <p className="mt-1 text-[11.5px] text-mist">
                {Number.isFinite(selected.paid) ? `${selected.paid} of ${selected.months} instalments paid` : "instalment count missing"}
              </p>

              <div className="mt-4">
                <Progress
                  value={selected.paid}
                  max={selected.months}
                  tone={selected.status === "LATE" ? "flame" : selected.status === "SETTLED" ? "yellow" : "purple"}
                />
              </div>

              <dl className="mt-5 grid grid-cols-3 gap-x-8 gap-y-4">
                {[
                  ["Method", selected.method || "–"],
                  ["Category", selected.category || "–"],
                  ["City", selected.city || "–"],
                  ["Opened", selected.createdAt || "–"],
                  ["Next due", selected.nextDue || "–"],
                  [
                    "Remaining on sticker",
                    Number.isFinite(selected.amount) && Number.isFinite(selected.months) && Number.isFinite(selected.paid)
                      ? egp(selected.amount - (selected.amount / selected.months) * selected.paid)
                      : "–",
                  ],
                ].map(([k, v]) => (
                  <div key={k} className="border-b border-hair pb-2">
                    <dt className="text-[10px] uppercase tracking-[0.1em] text-mist">{k}</dt>
                    <dd className="mt-0.5 text-[12.5px]">{v}</dd>
                  </div>
                ))}
              </dl>
            </div>
          ) : (
            <Empty title="No transaction selected" body="Search an id above, or pick a row from the list." />
          )}

          <Section className="mt-8" eyebrow="Tenant book" title={`${rows.length} transactions`}>
            <table className="mt-4 w-full border-collapse text-left">
              <thead>
                <tr className="border-b border-line">
                  {["ID", "Customer", "Amount", "Progress", "Status", "Method"].map((h) => (
                    <th key={h} className="pb-1.5 text-[10px] font-medium uppercase tracking-[0.1em] text-mist">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((t) => (
                  <tr
                    key={t.id}
                    onClick={() => {
                      setSelected(t);
                      setQuery(t.id);
                      setNote(null);
                    }}
                    className={`cursor-pointer border-b border-hair transition-colors hover:bg-sand/60 ${
                      selected?.id === t.id ? "bg-beige" : ""
                    }`}
                  >
                    <td className="py-2.5 font-mono text-[11.5px]">{t.id}</td>
                    <td className="py-2.5 text-[12px]">{t.customer || "–"}</td>
                    <td className="num py-2.5 text-[12px]">{egp(t.amount)}</td>
                    <td className="num py-2.5 text-[11px] text-mist">
                      {Number.isFinite(t.paid) ? `${fmtInt(t.paid)}/${fmtInt(t.months)}` : "–"}
                    </td>
                    <td className="py-2.5">
                      <StatusPill status={t.status || "ACTIVE"} />
                    </td>
                    <td className="py-2.5 text-[11px] text-ash">{t.method || "–"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Section>
        </div>

        <div className="border-l border-hair pl-7">
          <h2 className="text-title font-medium">Reading a status</h2>
          <div className="mt-3 space-y-3">
            {[
              ["ACTIVE", "On schedule. Next due date is the one on the card.", "purple"],
              ["LATE", "One instalment is past its due date. The fee rule applies.", "flame"],
              ["SETTLED", "Closed. No further instalments are generated.", "quiet"],
              ["PENDING", "Signed but not disbursed. No schedule exists yet.", "yellow"],
            ].map(([status, text, tone]) => (
              <div key={status} className="border-b border-hair pb-2.5">
                <Pill tone={tone as "purple" | "flame" | "quiet" | "yellow"}>{status}</Pill>
                <p className="mt-1.5 text-[11px] leading-[16px] text-ash">{text}</p>
              </div>
            ))}
          </div>

          <div className="mt-6 border-t border-hair pt-4">
            <p className="eyebrow">What the card does not show</p>
            <ul className="mt-2 space-y-1.5">
              {[
                "The payment history per instalment. GET /api/transactions/{id} in this build returns the summary only.",
                "Refunds and reversals. A duplicate charge is visible in the analyzer's calculator, not here.",
                "Bureau data behind a limit change.",
              ].map((t) => (
                <li key={t} className="flex gap-2 text-[11px] leading-[16px] text-ash">
                  <span className="mt-[6px] h-[3px] w-[3px] shrink-0 rounded-full bg-mist" />
                  {t}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
