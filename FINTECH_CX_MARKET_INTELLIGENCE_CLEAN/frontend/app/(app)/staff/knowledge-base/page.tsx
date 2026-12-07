"use client";

import { useEffect, useRef, useState } from "react";
import { IconCheck, IconDoc, IconPlus, IconUpload } from "@/components/icons";
import {
  ApiNotice,
  Empty,
  Field,
  PageHeader,
  Section,
  SourceBadge,
  StatusPill,
  fmtInt,
  inputClass,
} from "@/components/ui";
import { api, normalizeDocuments } from "@/lib/api";
import { demoDocuments } from "@/lib/demo";
import { useResource } from "@/lib/use-resource";
import type { DocType, KbDocument } from "@/lib/types";

const types: { value: DocType; label: string; note: string }[] = [
  { value: "company_policy", label: "Company policy", note: "Terms, fees, settlement rules" },
  { value: "market_report", label: "Market report", note: "Scraped and internal research" },
  { value: "faq", label: "FAQ", note: "Merchant and customer questions" },
];

export default function KnowledgeBasePage() {
  const docs = useResource(() => api.documents(), normalizeDocuments, demoDocuments);
  const [rows, setRows] = useState<KbDocument[]>(demoDocuments);
  const [docType, setDocType] = useState<DocType>("company_policy");
  const [dragging, setDragging] = useState(false);
  const [status, setStatus] = useState<{ kind: "idle" | "busy" | "ok" | "error"; text: string }>({
    kind: "idle",
    text: "",
  });
  const inputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (docs.source === "api") setRows(docs.data);
  }, [docs.data, docs.source]);

  async function upload(file: File | null) {
    if (!file) return;
    setStatus({ kind: "busy", text: `Uploading ${file.name}…` });
    const form = new FormData();
    form.append("file", file);
    form.append("doc_type", docType);
    try {
      await api.uploadDocument(form);
      setStatus({ kind: "ok", text: `${file.name} accepted. The list refreshes from GET /api/documents.` });
      docs.reload();
    } catch (error) {
      const queued: KbDocument = {
        id: `local-${Date.now()}`,
        name: file.name,
        docType,
        chunks: NaN,
        indexedAt: "–",
        status: "queued",
        sizeKb: Math.round(file.size / 1024),
      };
      setRows((prev) => [queued, ...prev]);
      setStatus({
        kind: "error",
        text: `${error instanceof Error ? error.message : "Upload failed."} It is listed as queued locally, not indexed.`,
      });
    }
  }

  const counts = types.map((t) => ({
    ...t,
    count: rows.filter((d) => d.docType === t.value).length,
    chunks: rows.filter((d) => d.docType === t.value).reduce((s, d) => s + (Number.isFinite(d.chunks) ? d.chunks : 0), 0),
  }));
  const totalChunks = rows.reduce((s, d) => s + (Number.isFinite(d.chunks) ? d.chunks : 0), 0);

  return (
    <div>
      <PageHeader
        eyebrow="Staff · knowledge base"
        title="What the retriever is allowed to read"
        sub="Policies, market reports and FAQs, chunked and embedded per tenant. A document that is not indexed here cannot be cited in a reply."
        source={<SourceBadge source={docs.source} error={docs.error} />}
        actions={
          <button onClick={() => inputRef.current?.click()} className="btn-ink">
            <IconPlus size={13} />
            Upload document
          </button>
        }
      />
      <ApiNotice source={docs.source} error={docs.error} onRetry={docs.reload} />

      <div className="mt-8 grid grid-cols-[1fr_360px] border-t border-hair pt-7">
        <div className="pr-10">
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragging(false);
              void upload(e.dataTransfer.files?.[0] ?? null);
            }}
            onClick={() => inputRef.current?.click()}
            className={`flex cursor-pointer items-center gap-5 border-2 border-dashed px-6 py-5 transition-colors ${
              dragging ? "border-purple bg-lilac/40" : "border-line hover:border-biscuit"
            }`}
          >
            <span className="grid h-12 w-12 shrink-0 place-items-center bg-yellow">
              <IconUpload size={20} />
            </span>
            <div className="min-w-0">
              <p className="text-[14px] font-medium">Drop a .md, .docx or .pdf</p>
              <p className="mt-0.5 text-[11.5px] leading-[16px] text-ash">
                One document type per upload. Chunk counts come back from the indexer, not from this
                screen.
              </p>
            </div>
            <span className="btn-quiet ml-auto shrink-0">Choose file</span>
            <input
              ref={inputRef}
              type="file"
              accept=".md,.docx,.pdf"
              className="hidden"
              onChange={(e) => void upload(e.target.files?.[0] ?? null)}
            />
          </div>

          <div className="mt-3 grid grid-cols-3 gap-3">
            {types.map((t) => (
              <button
                key={t.value}
                onClick={() => setDocType(t.value)}
                className={`border px-3 py-2 text-left transition-colors ${
                  docType === t.value ? "border-ink bg-beige" : "border-line hover:border-biscuit"
                }`}
              >
                <p className="text-[12px] font-medium">{t.label}</p>
                <p className="mt-0.5 text-[10.5px] leading-[14px] text-mist">{t.note}</p>
              </button>
            ))}
          </div>
          <p className="mt-2 text-[10.5px] text-mist">
            Selected type for the next upload: <span className="font-medium text-graphite">{docType}</span>
          </p>

          {status.kind !== "idle" ? (
            <p
              className={`mt-3 flex items-start gap-2 border-l-2 px-3 py-2 text-[11.5px] leading-[16px] ${
                status.kind === "error"
                  ? "border-flame bg-[#FFE7DF] text-graphite"
                  : status.kind === "ok"
                    ? "border-purple bg-lilac/50 text-graphite"
                    : "border-yellow bg-butter text-graphite"
              }`}
            >
              {status.kind === "ok" ? <IconCheck size={12} className="mt-[2px] shrink-0" /> : null}
              {status.text}
            </p>
          ) : null}

          <Section className="mt-8" eyebrow="Indexed corpus" title={`${rows.length} documents · ${fmtInt(totalChunks)} chunks`}>
            <div className="mt-4">
              {rows.length === 0 ? (
                <Empty title="No documents yet" body="Upload a policy file to give the retriever something to cite." />
              ) : (
                <table className="w-full border-collapse text-left">
                  <thead>
                    <tr className="border-b border-line">
                      {["Document", "Type", "Chunks", "Indexed", "Status"].map((h) => (
                        <th key={h} className="pb-1.5 text-[10px] font-medium uppercase tracking-[0.1em] text-mist">
                          {h}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((d) => (
                      <tr key={d.id} className="border-b border-hair">
                        <td className="py-2.5">
                          <div className="flex items-center gap-2.5">
                            <IconDoc size={14} className="shrink-0 text-ash" />
                            <div className="min-w-0">
                              <p className="truncate text-[12.5px] font-medium leading-4">{d.name}</p>
                              <p className="text-[10px] text-mist">
                                {Number.isFinite(d.sizeKb ?? NaN) ? `${fmtInt(d.sizeKb as number)} kB` : "size unknown"}
                              </p>
                            </div>
                          </div>
                        </td>
                        <td className="py-2.5 text-[11px] text-ash">{d.docType.replace(/_/g, " ")}</td>
                        <td className="num py-2.5 text-[12px]">{Number.isFinite(d.chunks) ? fmtInt(d.chunks) : "–"}</td>
                        <td className="num py-2.5 text-[11px] text-mist">{d.indexedAt || "–"}</td>
                        <td className="py-2.5">
                          <StatusPill status={d.status} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </Section>
        </div>

        <div className="border-l border-hair pl-8">
          <h2 className="text-title font-medium">By type</h2>
          <div className="mt-4 space-y-3">
            {counts.map((c) => (
              <div key={c.value} className="border-b border-hair pb-2.5">
                <div className="flex items-baseline justify-between">
                  <p className="text-[12.5px] font-medium">{c.label}</p>
                  <p className="num text-[12px]">{c.count}</p>
                </div>
                <p className="mt-0.5 text-[10.5px] text-mist">{fmtInt(c.chunks)} chunks</p>
              </div>
            ))}
          </div>

          <h2 className="mt-7 text-title font-medium">How retrieval uses this</h2>
          <ul className="mt-3 space-y-3">
            {[
              "Hybrid search: BM25 for exact numbers and clause names, dense vectors for paraphrase.",
              "Every chunk keeps its page number so a reply can cite the page, not just the file.",
              "Market reports are tagged separately so a rate question can prefer fresh scraped data.",
              "A document that is queued, not indexed, never reaches a reply.",
            ].map((t) => (
              <li key={t} className="flex gap-2.5 text-[11.5px] leading-[16px] text-ash">
                <span className="mt-[6px] h-[4px] w-[4px] shrink-0 rounded-full bg-purple" />
                {t}
              </li>
            ))}
          </ul>

          <div className="mt-6 border-t border-hair pt-4">
            <Field label="Upload target" hint="Sent as multipart form data: file + doc_type.">
              <select
                value={docType}
                onChange={(e) => setDocType(e.target.value as DocType)}
                className={inputClass}
              >
                {types.map((t) => (
                  <option key={t.value} value={t.value}>
                    {t.label}
                  </option>
                ))}
              </select>
            </Field>
          </div>
        </div>
      </div>
    </div>
  );
}
