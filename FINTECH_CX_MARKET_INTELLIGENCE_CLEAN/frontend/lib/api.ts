"use client";

import { getSession } from "@/lib/auth";
import type {
  ChatMessage,
  Citation,
  Conversation,
  DocType,
  FeedbackAnalytics,
  FinancialAnalytics,
  InstallmentPlan,
  KbDocument,
  MarketData,
  ReviewItem,
  ReviewStatus,
  SimulationResult,
  TicketAnalysis,
  Transaction,
} from "@/lib/types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") || "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status = 0) {
    super(message);
    this.status = status;
  }
}

/* ------------------------------------------------------------------ */
/* transport                                                          */
/* ------------------------------------------------------------------ */

type RequestOptions = {
  method?: "GET" | "POST" | "PUT" | "DELETE";
  body?: unknown;
  form?: FormData;
  timeoutMs?: number;
  anonymous?: boolean;
};

async function request(path: string, opts: RequestOptions = {}): Promise<unknown> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), opts.timeoutMs ?? 60000);
  const headers: Record<string, string> = {};
  if (!opts.anonymous) {
    const session = getSession();
    if (session) {
      const effectiveToken =
        session.token && session.token !== "demo-session"
          ? session.token
          : session.user.role === "staff"
            ? "token-staff-ten-demo-01"
            : session.user.role === "merchant"
              ? "token-merchant-001-ten-demo-01"
              : "token-cust-001-ten-demo-01";
      headers.Authorization = `Bearer ${effectiveToken}`;
    }
  }
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";

  try {
    const res = await fetch(`${API_BASE}${path}`, {
      method: opts.method ?? "GET",
      headers,
      credentials: "include",
      body: opts.form ?? (opts.body !== undefined ? JSON.stringify(opts.body) : undefined),
      signal: controller.signal,
      cache: "no-store",
    });
    const text = await res.text();
    let parsed: unknown = null;
    if (text) {
      try {
        parsed = JSON.parse(text);
      } catch {
        parsed = { detail: text.slice(0, 400) };
      }
    }
    if (!res.ok) {
      let detail = `HTTP ${res.status}`;
      if (isRec(parsed)) {
        if (typeof parsed.detail === "string") detail = parsed.detail;
        else if (isRec(parsed.detail) && typeof parsed.detail.message === "string") detail = parsed.detail.message;
      }
      throw new ApiError(detail, res.status);
    }
    return parsed;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError("The API did not answer in time.", 0);
    }
    throw new ApiError(
      `Could not reach the API at ${API_BASE}. Is uvicorn running?`,
      0,
    );
  } finally {
    clearTimeout(timer);
  }
}

/* ------------------------------------------------------------------ */
/* defensive readers                                                  */
/* ------------------------------------------------------------------ */

type Rec = Record<string, unknown>;
const isRec = (v: unknown): v is Rec => typeof v === "object" && v !== null && !Array.isArray(v);

export function pick(o: unknown, keys: string[]): unknown {
  if (!isRec(o)) return undefined;
  for (const k of keys) {
    const v = o[k];
    if (v !== undefined && v !== null && v !== "") return v;
  }
  return undefined;
}

export function str(o: unknown, keys: string[], fallback = ""): string {
  const v = pick(o, keys);
  if (typeof v === "string") return v;
  if (typeof v === "number") return String(v);
  return fallback;
}

/** Returns NaN when the field is absent, so the UI can print a dash instead of a made-up number. */
export function num(o: unknown, keys: string[], fallback = NaN): number {
  const v = pick(o, keys);
  if (typeof v === "number" && Number.isFinite(v)) return v;
  if (typeof v === "string") {
    const n = Number(v.replace(/[^0-9.\-]/g, ""));
    if (Number.isFinite(n)) return n;
  }
  return fallback;
}

export function listOf(raw: unknown, keys: string[]): unknown[] {
  if (Array.isArray(raw)) return raw;
  if (isRec(raw)) {
    for (const k of keys) {
      const v = raw[k];
      if (Array.isArray(v)) return v;
    }
  }
  return [];
}

function sentimentToScore(v: unknown): number {
  if (typeof v === "number" && Number.isFinite(v)) return v;
  const s = String(v ?? "").toLowerCase().trim();
  if (s === "positive") return 0.7;
  if (s === "neutral" || s === "unknown") return 0.0;
  if (s === "negative") return -0.5;
  if (s === "very_negative") return -0.9;
  const parsed = Number(s);
  return Number.isFinite(parsed) ? parsed : NaN;
}

/* ------------------------------------------------------------------ */
/* normalizers: aligned with FastAPI src/api/app.py payloads          */
/* ------------------------------------------------------------------ */

const messageRole = (v: unknown): ChatMessage["role"] => {
  const s = String(v ?? "").toLowerCase();
  if (["user", "customer", "client", "human"].includes(s)) return "user";
  if (["system", "tool"].includes(s)) return "system";
  return "assistant";
};

const messageState = (v: unknown): ChatMessage["state"] | undefined => {
  const s = String(v ?? "").toLowerCase();
  if (["auto", "auto_reply", "answered", "auto_approved", "approved"].includes(s)) return "auto";
  if (["pending", "pending_review", "pending_human_review", "awaiting_human_review", "draft", "queued", "rejected_needs_followup"].includes(s)) {
    return "pending";
  }
  if (["escalated", "escalated_to_specialist", "handoff"].includes(s)) return "escalated";
  return undefined;
};

const normalizeCitations = (raw: unknown): Citation[] =>
  listOf(raw, ["policy_references", "citations", "sources", "snippets", "context", "chunks"]).map((c, i) => ({
    document: str(c, ["section_ref", "document", "source", "doc", "title", "file", "doc_id"], `Source ${i + 1}`),
    docType: str(c, ["doc_type", "type", "doc_id"]) || undefined,
    snippet: str(c, ["snippet", "text", "content", "chunk"], ""),
    score: num(c, ["score", "similarity", "distance"]),
  }));

const normalizeProductCards = (raw: unknown): ChatMessage["productCards"] => {
  if (!Array.isArray(raw)) return undefined;
  const cards = raw
    .filter((c) => isRec(c))
    .map((c) => ({
      product_id: str(c, ["product_id", "id"], ""),
      title: str(c, ["title", "name"], ""),
      merchant_name: str(c, ["merchant_name"], "") || undefined,
      category: str(c, ["category"], "") || undefined,
      image: str(c, ["image", "image_url"], ""),
      total_price: str(c, ["total_price", "effective_price_egp", "price_egp"], "0.00"),
      original_price: str(c, ["original_price"], "") || undefined,
      monthly_installment: str(c, ["monthly_installment", "monthly_installment_egp"], "0.00"),
      plan_id: str(c, ["plan_id"], ""),
      plan_label: str(c, ["plan_label"], ""),
      months: Number.isFinite(num(c, ["months"])) ? num(c, ["months"]) : undefined,
      is_zero_interest: Boolean(pick(c, ["is_zero_interest"])),
      offer_badge: str(c, ["offer_badge"], "") || null,
      offer_title: str(c, ["offer_title"], "") || null,
      offer_ends_at: str(c, ["offer_ends_at"], "") || null,
      affordable: pick(c, ["affordable"]) !== false,
      checkout_url: str(c, ["checkout_url"], "/marketplace"),
      key_selling_points: str(c, ["key_selling_points"], "") || undefined,
    }));
  return cards.length ? cards : undefined;
};

const normalizeMessages = (raw: unknown): ChatMessage[] =>
  listOf(raw, ["messages", "thread", "history"]).map((m, i) => ({
    id: str(m, ["id", "message_id"], `m-${i}`),
    role: messageRole(pick(m, ["sender_role", "role", "author", "sender", "from"])),
    text: str(m, ["content", "text", "message", "body", "reply"], ""),
    at: str(m, ["at", "created_at", "timestamp", "ts", "time"], ""),
    state: messageState(pick(m, ["status", "state"])),
    citations: normalizeCitations(pick(m, ["policy_references", "citations", "sources", "snippets"])),
    transactionId: str(m, ["transaction_id", "tx_id"]) || undefined,
    activeAgent: str(m, ["active_agent"], "") || undefined,
    productCards: normalizeProductCards(pick(m, ["product_cards"])),
  }));

export const normalizeConversations = (raw: unknown): Conversation[] =>
  listOf(raw, ["conversations", "items", "data", "results", "chats"]).map((c, i) => ({
    id: str(c, ["conversation_id", "id", "conversationId"], `conv-${i + 1}`),
    title: str(c, ["title", "subject", "name", "summary"], `Conversation ${i + 1}`),
    updatedAt: str(c, ["updated_at", "updatedAt", "created_at", "ts", "last_message_at"], ""),
    status: str(c, ["status", "state"], "open"),
    messages: normalizeMessages(pick(c, ["messages", "thread", "history"])),
  }));

export const normalizeConversation = (raw: unknown, fallbackId: string): Conversation => {
  const source = isRec(raw) && isRec(raw.conversation) ? raw.conversation : raw;
  const msgs = normalizeMessages(pick(source, ["messages", "thread", "history"]));

  // Handle POST /api/chat/messages flat response shape
  if (msgs.length === 0 && isRec(source) && typeof source.assistant_placeholder_message === "string") {
    msgs.push({
      id: str(source, ["ai_response_id", "ticket_id"], `m-${Date.now()}`),
      role: "assistant",
      text: source.assistant_placeholder_message,
      at: "now",
      state: messageState(pick(source, ["customer_visible_status", "status"])),
      citations: normalizeCitations(pick(source, ["policy_references", "citations"])),
      activeAgent: str(source, ["active_agent"], "") || undefined,
      productCards: normalizeProductCards(pick(source, ["product_cards"])),
    });
  }

  return {
    id: str(source, ["conversation_id", "id"], fallbackId),
    title: str(source, ["title", "subject", "name"], "Conversation"),
    updatedAt: str(source, ["updated_at", "created_at", "ts"], ""),
    status: str(source, ["status", "state", "customer_visible_status"], "open"),
    messages: msgs,
  };
};

type ScheduleRowStatus = "paid" | "due" | "upcoming";
const planStatus = (v: unknown): ScheduleRowStatus => {
  const s = String(v ?? "").toLowerCase();
  if (s.includes("paid") || s.includes("settled") || s.includes("مدفوع")) return "paid";
  if (s.includes("due") || s.includes("current") || s.includes("القادم")) return "due";
  return "upcoming";
};

const normalizeSchedule = (raw: unknown) =>
  listOf(raw, ["schedule", "installments", "rows", "plan"]).map((r, i) => ({
    n: num(r, ["installment_number", "n", "number", "index", "installment_no"], i + 1),
    due: str(r, ["due_date", "due", "date"], ""),
    amount: num(r, ["amount_due_egp", "amount", "amount_egp", "value"]),
    status: planStatus(pick(r, ["status", "state"])),
  }));

export const normalizePlans = (raw: unknown): InstallmentPlan[] =>
  listOf(raw, ["plans", "items", "data", "installment_plans", "results"]).map((p, i) => {
    const months = num(p, ["months", "tenor", "term"]);
    const paid = num(p, ["paid_installments", "paid_count", "paid", "installments_paid"]);
    const defaultStatus = Number.isFinite(months) && Number.isFinite(paid) && paid >= months ? "settled" : "active";
    return {
      id: str(p, ["plan_id", "id", "transaction_id"], `plan-${i + 1}`),
      label: str(p, ["product_name", "label", "name", "product", "title"], "Instalment plan"),
      merchant: str(p, ["merchant", "store", "vendor", "customer_id"], ""),
      totalPrice: num(p, ["total_price_egp", "total_price", "total"]),
      financed: num(p, ["financed_amount_egp", "financed_egp", "financed", "principal"]),
      monthly: num(p, ["monthly_installment_egp", "monthly_instalment_egp", "monthly", "instalment", "monthly_amount"]),
      months,
      paid,
      nextDue: str(p, ["next_due_date", "next_due", "due_date"], ""),
      status: str(p, ["status", "state"], defaultStatus),
      schedule: normalizeSchedule(pick(p, ["schedule", "installments", "rows"])),
    };
  });

export const normalizeSimulation = (raw: unknown): SimulationResult => {
  const source = isRec(raw) && isRec(raw.result) ? raw.result : raw;
  const rows = normalizeSchedule(pick(source, ["schedule", "installments", "rows"]));
  const firstDue = rows[0]?.due ?? "";
  const lastDue = rows[rows.length - 1]?.due ?? "";
  return {
    financed: num(source, ["financed_amount_egp", "financed_egp", "financed", "principal"]),
    monthly: num(source, ["monthly_installment_egp", "monthly_instalment_egp", "monthly_instalment", "monthly"]),
    totalInterest: num(source, ["total_interest_egp", "total_interest", "interest"]),
    totalPayable: num(source, ["exact_total_payable_egp", "total_payable_egp", "total_payable", "total"]),
    months: num(source, ["months", "tenor"]),
    rate: num(source, ["annual_rate_percent", "annual_rate", "rate"]),
    startDate: str(source, ["start_date"], firstDue),
    lastDue: str(source, ["last_due", "last_due_date"], lastDue),
    rows,
  };
};

export const normalizeDocuments = (raw: unknown): KbDocument[] =>
  listOf(raw, ["documents", "items", "data", "results"]).map((d, i) => ({
    id: str(d, ["id", "document_id", "doc_id"], `doc-${i + 1}`),
    name: str(d, ["title", "name", "filename", "file_name"], "Document"),
    docType: (str(d, ["doc_type", "type", "category"], "company_policy") as DocType) ?? "company_policy",
    chunks: num(d, ["indexed_chunks", "chunks", "chunk_count", "num_chunks", "n_chunks"]),
    indexedAt: str(d, ["created_at", "indexed_at", "uploaded_at", "updated_at"], "").slice(0, 10),
    status: str(d, ["status", "state"], "indexed"),
    sizeKb: num(d, ["size_kb", "size"]),
  }));

const normalizeSteps = (raw: unknown): TicketAnalysis["steps"] =>
  listOf(raw, ["steps", "workflow", "trace", "agents"]).map((s) => {
    const state = String(pick(s, ["state", "status"]) ?? "").toLowerCase();
    return {
      name: str(s, ["name", "agent", "step"], "step"),
      state: state.includes("done") || state.includes("complete")
        ? "done"
        : state.includes("run") || state.includes("active")
          ? "running"
          : "waiting",
      detail: str(s, ["detail", "note", "message", "output"], ""),
    };
  });

export const normalizeTicket = (raw: unknown, message: string): TicketAnalysis => {
  const source =
    isRec(raw) && isRec(raw.analysis)
      ? raw.analysis
      : isRec(raw) && isRec(raw.result)
        ? raw.result
        : raw;

  const calcRaw = pick(source, ["calculation_result", "calculator", "calculation", "calc_result"]);
  let calculator: TicketAnalysis["calculator"] | undefined;
  if (isRec(calcRaw)) {
    if (Array.isArray(calcRaw.rows)) {
      calculator = {
        label: str(calcRaw, ["label", "title", "name"], "Calculator"),
        rows: listOf(calcRaw, ["rows", "lines", "items"]).map((r) => ({
          k: str(r, ["k", "label", "name"], ""),
          v: str(r, ["v", "value", "amount"], ""),
        })),
        total: isRec(calcRaw.total)
          ? { k: str(calcRaw.total, ["k", "total_label"], "Total"), v: str(calcRaw.total, ["v", "total_value"], "") }
          : undefined,
      };
    } else if (calcRaw.calculation_success) {
      const rows: { k: string; v: string }[] = [];
      if (calcRaw.formula_used) rows.push({ k: "Formula", v: String(calcRaw.formula_used) });
      if (calcRaw.indicative_monthly_egp) rows.push({ k: "Indicative monthly", v: `${calcRaw.indicative_monthly_egp} EGP` });
      if (calcRaw.rounding_difference_egp) rows.push({ k: "Rounding diff", v: `${calcRaw.rounding_difference_egp} EGP` });
      calculator = {
        label: str(calcRaw, ["calculation_type"], "Decimal calculator").replace(/_/g, " "),
        rows,
        total: calcRaw.exact_total_egp
          ? { k: "Exact total", v: `${calcRaw.exact_total_egp} EGP` }
          : undefined,
      };
    }
  }

  const facts = listOf(source, ["verified_facts", "facts", "checks"]).map((f) =>
    typeof f === "string" ? f : str(f, ["statement", "fact", "text", "label"], ""),
  );
  const snippets = normalizeCitations(pick(source, ["policy_references", "snippets", "citations", "rag_snippets", "context"]));
  const rawSteps = normalizeSteps(pick(source, ["steps", "workflow", "trace"]));
  const category = str(source, ["ticket_category", "category", "intent", "topic"], "");
  const workflowState = str(source, ["workflow_state", "state", "status"], "unknown");
  const providerMode = str(source, ["ai_provider_mode"], "deterministic");

  const steps: TicketAnalysis["steps"] = rawSteps.length
    ? rawSteps
    : [
        { name: "Router", state: "done", detail: `${category || "classified"} (${providerMode})` },
        {
          name: "Transaction",
          state: facts.some((f) => f.toLowerCase().includes("transaction")) ? "done" : "waiting",
          detail: facts.some((f) => f.toLowerCase().includes("transaction")) ? "ownership verified" : "no TX id",
        },
        {
          name: "RAG",
          state: snippets.length ? "done" : "waiting",
          detail: `${snippets.length} snippet${snippets.length === 1 ? "" : "s"}`,
        },
        {
          name: "Calculator",
          state: calculator ? "done" : "waiting",
          detail: calculator?.total?.v || "not triggered",
        },
        {
          name: "Guardrail",
          state: "done",
          detail: workflowState.replace(/_/g, " ").toLowerCase(),
        },
      ];

  return {
    id: str(source, ["ticket_id", "id", "response_id"], "ticket"),
    message,
    workflowState,
    category,
    sentiment: sentimentToScore(pick(source, ["sentiment", "sentiment_score"])),
    priority: str(source, ["priority", "urgency"], ""),
    draft: str(source, ["draft_reply", "draft", "reply", "answer"], ""),
    calculator,
    facts,
    snippets,
    steps,
  };
};

const reviewStatus = (v: unknown): ReviewStatus => {
  const s = String(v ?? "").toUpperCase();
  if (s === "AWAITING_HUMAN_REVIEW" || s === "ESCALATED") return "PENDING";
  const allowed: ReviewStatus[] = [
    "PENDING",
    "APPROVED",
    "AUTO_APPROVED",
    "ESCALATED_TO_SPECIALIST",
    "REJECTED",
  ];
  return (allowed.find((a) => a === s) ?? "PENDING") as ReviewStatus;
};

export const normalizeResponses = (raw: unknown): ReviewItem[] =>
  listOf(raw, ["responses", "items", "data", "queue", "results"]).map((r, i) => {
    const analysis = isRec(r) && isRec(r.analysis) ? r.analysis : undefined;
    const facts = analysis && Array.isArray(analysis.verified_facts) ? analysis.verified_facts : [];
    const txFact = facts.find((f) => isRec(f) && f.fact_type === "transaction");
    const txId =
      str(r, ["transaction_id", "tx_id"]) ||
      (isRec(txFact) && isRec(txFact.provenance) ? str(txFact.provenance, ["source_id"]) : "");

    return {
      id: str(r, ["response_id", "id"], `resp-${i + 1}`),
      customer: str(r, ["customer", "customer_name", "user", "name", "customer_message", "ticket_id"], "Customer"),
      category: str(analysis ?? r, ["ticket_category", "category", "intent", "topic"], ""),
      sentiment: sentimentToScore(pick(analysis ?? r, ["sentiment", "sentiment_score"])),
      priority: str(analysis ?? r, ["priority", "urgency"], ""),
      status: reviewStatus(pick(r, ["review_status", "status"])),
      draft: str(r, ["final_reply", "draft_reply", "draft"], "") || str(analysis, ["draft_reply", "draft"], ""),
      note: str(r, ["internal_note", "note", "reviewed_by"], ""),
      ageMinutes: num(r, ["age_minutes", "age", "minutes_waiting", "wait_minutes"]),
      transactionId: txId || undefined,
    };
  });

const CITY_XY: Record<string, [number, number]> = {
  cairo: [0.56, 0.34],
  giza: [0.51, 0.38],
  alexandria: [0.34, 0.16],
  mansoura: [0.58, 0.22],
  tanta: [0.50, 0.24],
};

export const normalizeFinancial = (raw: unknown): FinancialAnalytics => {
  const source = isRec(raw) && isRec(raw.analytics) ? raw.analytics : raw;

  // FastAPI returns kpis as a summary dict + transactions_cleaned + tickets_cleaned + profit_target_forecast
  if (isRec(source) && isRec(source.kpis) && !Array.isArray(source.kpis)) {
    const k = source.kpis;
    const txs = Array.isArray(source.transactions_cleaned) ? source.transactions_cleaned : [];
    const tks = Array.isArray(source.tickets_cleaned) ? source.tickets_cleaned : [];
    const pf = isRec(source.profit_target_forecast) ? source.profit_target_forecast : {};
    const prepRoot = isRec(source.preprocessing_report) ? source.preprocessing_report : {};
    const prepTx = isRec(prepRoot.transactions) ? prepRoot.transactions : {};
    const prepTk = isRec(prepRoot.tickets) ? prepRoot.tickets : {};

    const totalVol = Number(k.total_volume_egp ?? 0);
    const totalRem = Number(k.total_remaining_egp ?? 0);
    const avgInst = Number(k.avg_installments ?? 0);
    const sat = Number(k.satisfaction_level ?? 0);
    const escPct = Number(k.escalation_rate_pct ?? 0);

    const kpis = [
      { label: "Total volume", value: `${Math.round(totalVol).toLocaleString("en-US")} EGP`, delta: `Remaining ${Math.round(totalRem).toLocaleString("en-US")} EGP` },
      { label: "Avg instalments", value: avgInst.toFixed(1), delta: `${Number(k.total_transactions ?? txs.length)} transactions` },
      { label: "Ticket satisfaction", value: `${sat.toFixed(2)} / 5`, delta: `${Number(k.total_tickets ?? tks.length)} tickets` },
      { label: "Escalation rate", value: `${escPct.toFixed(1)}%`, delta: "HITL review share" },
    ];

    const cityMap = new Map<string, number>();
    const payMap = new Map<string, number>();
    const volByMonth = new Map<string, number>();
    for (const row of txs) {
      if (!isRec(row)) continue;
      const city = String(row.customer_city || "Cairo");
      const amt = Number(row.amount_egp ?? 0);
      cityMap.set(city, (cityMap.get(city) ?? 0) + amt);
      const pay = String(row.payment_type || "other");
      payMap.set(pay, (payMap.get(pay) ?? 0) + amt);
      const mo = String(row.month_label || "");
      if (mo) volByMonth.set(mo, (volByMonth.get(mo) ?? 0) + amt);
    }

    const cities = Array.from(cityMap.entries()).map(([name, volume], i) => {
      const xy = CITY_XY[name.toLowerCase()] ?? [0.4 + (i % 3) * 0.15, 0.3 + Math.floor(i / 3) * 0.15];
      return { name, volume: Math.round(volume), x: xy[0], y: xy[1] };
    });

    const payTotal = Array.from(payMap.values()).reduce((a, b) => a + b, 0) || 1;
    const paymentMethods = Array.from(payMap.entries()).map(([name, val]) => ({
      name: name.replace(/_/g, " "),
      value: Math.round((val / payTotal) * 1000) / 10,
    }));

    const riskBands: Record<string, number> = { "Low (<1.5)": 0, "Medium (1.5–2.5)": 0, "High (>2.5)": 0 };
    for (const t of tks) {
      if (!isRec(t)) continue;
      const r = Number(t.risk_score ?? 0);
      if (r >= 2.5) riskBands["High (>2.5)"] += 1;
      else if (r >= 1.5) riskBands["Medium (1.5–2.5)"] += 1;
      else riskBands["Low (<1.5)"] += 1;
    }
    const ticketRisk = Object.entries(riskBands).map(([band, count]) => ({ band, count }));

    const pfSeries = Array.isArray(pf.monthly_series) ? pf.monthly_series : [];
    const monthly = pfSeries.map((m) => ({
      month: str(m, ["month_label", "month"], ""),
      volume: num(m, ["volume_egp", "volume"], volByMonth.get(str(m, ["month_label"], "")) ?? 0),
      profit: num(m, ["profit_egp", "profit"], 0),
      target: num(m, ["target_egp", "target"], 500),
      forecast: Boolean(isRec(m) && m.is_forecast),
    }));

    const rowsIn = Number(prepTx.raw_rows ?? 0) + Number(prepTk.raw_rows ?? 0);
    const rowsOut = Number(prepTx.cleaned_rows ?? 0) + Number(prepTk.cleaned_rows ?? 0);
    const dropped = Number(prepTx.duplicates_removed ?? 0);
    const imputed = Number(prepTx.missing_values_imputed ?? 0) + Number(prepTk.missing_values_imputed ?? 0);
    const outliers = Number(prepTx.outliers_capped ?? 0);

    return {
      kpis,
      cities,
      monthly,
      recommendations: listOf(pf, ["recommendations"]).map((r) => String(r)),
      paymentMethods,
      ticketRisk,
      preprocessing: {
        rowsIn,
        rowsOut,
        dropped,
        notes: [
          `Duplicates removed: ${dropped}`,
          `Missing values imputed: ${imputed}`,
          `IQR outliers capped: ${outliers}`,
        ],
      },
    };
  }

  const prepRaw = pick(source, ["preprocessing", "preprocessing_report", "cleaning"]);
  return {
    kpis: listOf(source, ["kpis", "metrics", "summary"]).map((k) => ({
      label: str(k, ["label", "name", "metric"], ""),
      value: str(k, ["value", "count", "amount"], "–"),
      delta: str(k, ["delta", "change"]) || undefined,
    })),
    cities: listOf(source, ["cities", "city_volume", "geo", "by_city"]).map((c, i) => ({
      name: str(c, ["name", "city"], ""),
      volume: num(c, ["volume", "count", "tickets"]),
      x: num(c, ["x", "lon", "longitude"], 0.2 + (i % 4) * 0.2),
      y: num(c, ["y", "lat", "latitude"], 0.25 + Math.floor(i / 4) * 0.2),
    })),
    monthly: listOf(source, ["monthly", "monthly_volume", "volume_by_month", "series"]).map((m) => ({
      month: str(m, ["month", "label", "period"], ""),
      volume: num(m, ["volume", "tickets", "count"]),
      profit: num(m, ["profit", "profit_egp", "revenue"]),
      target: num(m, ["target", "target_egp", "goal"]),
    })),
    recommendations: listOf(source, ["recommendations", "insights", "actions"]).map((r) =>
      typeof r === "string" ? r : str(r, ["text", "title", "message"], ""),
    ),
    paymentMethods: listOf(source, ["payment_methods", "payments", "payment_split"]).map((p) => ({
      name: str(p, ["name", "method", "label"], ""),
      value: num(p, ["value", "count", "share"]),
    })),
    ticketRisk: listOf(source, ["ticket_risk", "risk_bands", "risk"]).map((t) => ({
      band: str(t, ["band", "name", "risk"], ""),
      count: num(t, ["count", "value", "tickets"]),
    })),
    preprocessing: {
      rowsIn: num(prepRaw, ["rows_in", "input_rows", "raw_rows"]),
      rowsOut: num(prepRaw, ["rows_out", "output_rows", "clean_rows"]),
      dropped: num(prepRaw, ["dropped", "dropped_rows", "removed"]),
      notes: listOf(prepRaw, ["notes", "steps", "log"]).map((n) =>
        typeof n === "string" ? n : str(n, ["text", "note", "step"], ""),
      ),
    },
  };
};

export const normalizeFeedbackAnalytics = (raw: unknown): FeedbackAnalytics => {
  const source = isRec(raw) && isRec(raw.analytics) ? raw.analytics : raw;
  const kpis = isRec(source) && isRec(source.kpis) ? source.kpis : source;

  const distRaw = pick(source, ["rating_distribution", "star_distribution", "stars"]);
  const stars = isRec(distRaw)
    ? [5, 4, 3, 2, 1].map((star) => ({ star, count: Number(distRaw[String(star)] ?? 0) }))
    : listOf(source, ["star_distribution", "stars", "rating_distribution"]).map((s, i) => ({
        star: num(s, ["star", "rating"], 5 - i),
        count: num(s, ["count", "value", "votes"]),
      }));

  return {
    average: num(kpis, ["average_rating", "avg_rating", "average"]),
    positivePct: num(kpis, ["positive_rate_pct", "positive_pct", "positive_percentage", "positive"]),
    nps: num(kpis, ["nps_score", "nps"]),
    stars,
    aspects: listOf(source, ["by_aspect", "aspect_ratings", "aspects"]).map((a) => ({
      name: str(a, ["aspect", "name", "label"], ""),
      score: num(a, ["avg_rating", "score", "rating", "value"]),
    })),
    reviews: listOf(source, ["reviews", "items", "data"]).map((r, i) => ({
      id: str(r, ["id", "review_id"], `rev-${i + 1}`),
      customer: str(r, ["customer_id", "customer", "customer_name", "user"], "Customer"),
      rating: num(r, ["rating", "stars", "score"]),
      aspect: str(r, ["service_aspect", "aspect", "category"], ""),
      comment: str(r, ["comment", "text", "review"], ""),
      at: str(r, ["created_at", "at", "date"], "").slice(0, 10),
    })),
  };
};

export const normalizeMarket = (raw: unknown): MarketData => {
  const source = isRec(raw) && isRec(raw.market) ? raw.market : raw;
  const rows = listOf(source, ["records", "market_data", "rows", "data", "competitors", "results"]).map((r) => ({
    provider: str(r, ["source_name", "provider", "name", "company"], ""),
    product: str(r, ["product", "product_type", "type"], ""),
    rate: num(r, ["rate_percent", "rate", "interest_rate", "annual_rate_percent"]),
    tenor: str(r, ["tenor", "term", "months"], "12 mo"),
    updatedAt: str(r, ["captured_at", "updated_at", "date", "as_of"], ""),
    change: num(r, ["change", "delta"]),
  }));

  const containsDemo = isRec(source) && "contains_demo_data" in source ? Boolean(source.contains_demo_data) : undefined;
  const isLive =
    containsDemo !== undefined
      ? !containsDemo
      : Boolean(pick(source, ["is_live_data", "isLive", "live"]) ?? false);

  return {
    isLive,
    updatedAt: str(source, ["last_captured_at", "updated_at", "updatedAt", "scraped_at", "as_of"], ""),
    rows,
    ours: listOf(source, ["our_rates", "ours", "internal_rates"]).map((r) => ({
      label: str(r, ["label", "product", "name"], ""),
      rate: num(r, ["rate", "value"]),
    })),
  };
};

export const normalizeTransactions = (raw: unknown): Transaction[] =>
  listOf(raw, ["transactions", "items", "data", "results"]).map((t, i) => ({
    id: str(t, ["transaction_id", "id"], `TX-${1000 + i}`),
    customer: str(t, ["customer_id", "customer", "customer_name", "user"], ""),
    amount: num(t, ["amount_egp", "amount", "total_amount"]),
    paid: num(t, ["installment_number", "paid_count", "paid", "installments_paid"]),
    months: num(t, ["total_installments", "months", "tenor"]),
    status: str(t, ["status", "state"], ""),
    method: str(t, ["payment_method", "method"], ""),
    category: str(t, ["category", "product"], ""),
    city: str(t, ["city", "governorate"], ""),
    createdAt: str(t, ["transaction_date", "created_at", "date", "ts"], ""),
    nextDue: str(t, ["next_due", "next_due_date"], ""),
  }));

export const normalizeTransaction = (raw: unknown): Transaction | null => {
  const source = isRec(raw) && isRec(raw.transaction) ? raw.transaction : raw;
  if (!isRec(source)) return null;
  if (source.record_found === false) return null;
  return normalizeTransactions([source])[0] ?? null;
};

export const normalizeMetrics = (raw: unknown) => {
  const source = isRec(raw) && isRec(raw.metrics) ? raw.metrics : raw;
  const pairs = Object.entries(isRec(source) ? source : {}).filter(
    ([, v]) => typeof v === "number" || typeof v === "string",
  );
  return pairs.slice(0, 6).map(([k, v]) => ({ label: k.replace(/_/g, " "), value: String(v) }));
};

/* ------------------------------------------------------------------ */
/* endpoints: aligned with FastAPI src/api/app.py                     */
/* ------------------------------------------------------------------ */

export const api = {
  health: () => request("/health", { anonymous: true, timeoutMs: 4000 }),
  providerStatus: () => request("/api/provider-status", { anonymous: true, timeoutMs: 4000 }),
  login: (payload: { email: string; password: string; role: string }) =>
    request("/api/auth/login", { method: "POST", body: payload, anonymous: true }),
  logout: () => request("/api/auth/logout", { method: "POST", anonymous: true }),

  conversations: () => request("/api/chat/conversations"),
  conversation: (id: string) => request(`/api/chat/conversations/${encodeURIComponent(id)}`),
  sendMessage: (payload: { conversation_id?: string; message: string; transaction_id?: string; product_id?: string }) =>
    request("/api/chat/messages", {
      method: "POST",
      body: {
        conversation_id: payload.conversation_id,
        customer_message: payload.message,
        transaction_id_hint: payload.transaction_id,
        product_id: payload.product_id,
      },
      timeoutMs: 30000,
    }),

  installmentPlans: () => request("/api/installments/plans"),
  simulate: (payload: {
    total_price_egp: number;
    down_payment_egp: number;
    annual_rate_percent: number;
    months: number;
    start_date: string;
  }) => request("/api/installments/simulate", { method: "POST", body: payload }),

  submitFeedback: (payload: { rating: number; aspect: string; comment: string }) =>
    request("/api/feedback", {
      method: "POST",
      body: {
        rating: payload.rating,
        service_aspect: payload.aspect,
        comment: payload.comment,
      },
    }),

  documents: () => request("/api/documents"),
  uploadDocument: (form: FormData) =>
    request("/api/documents", { method: "POST", form, timeoutMs: 20000 }),

  analyzeTicket: (payload: { message: string; transaction_id?: string }) =>
    request("/api/tickets", {
      method: "POST",
      body: {
        customer_message: payload.message,
        transaction_id_hint: payload.transaction_id,
      },
      timeoutMs: 30000,
    }),

  responses: () => request("/api/responses"),
  reviewResponse: (
    id: string,
    payload: { action: "approve" | "edit_and_approve" | "escalate" | "reject"; draft_reply?: string; internal_note?: string },
  ) =>
    request(`/api/responses/${encodeURIComponent(id)}/review`, {
      method: "POST",
      body: {
        action: payload.action,
        edited_reply: payload.draft_reply,
        review_note: payload.internal_note,
      },
    }),

  analytics: (params?: Record<string, string>) => {
    const qs = params
      ? Object.entries(params)
          .filter(([, v]) => v && v !== "all")
          .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`)
          .join("&")
      : "";
    return request(`/api/analytics/intelligence${qs ? `?${qs}` : ""}`);
  },
  feedbackAnalytics: () => request("/api/feedback/analytics"),
  marketData: () => request("/api/market-data"),
  transactions: () => request("/api/transactions"),
  transaction: (id: string) => request(`/api/transactions/${encodeURIComponent(id)}`),
  dashboardMetrics: () => request("/api/dashboard/metrics"),

  // Client Marketplace Feed
  marketplaceFeed: (params?: { q?: string; category?: string; merchant_id?: string; within_limit?: boolean; sort?: string }) => {
    const qs = new URLSearchParams();
    if (params?.q) qs.set("q", params.q);
    if (params?.category && params.category !== "all") qs.set("category", params.category);
    if (params?.merchant_id && params.merchant_id !== "all") qs.set("merchant_id", params.merchant_id);
    if (params?.within_limit !== undefined) qs.set("within_limit", String(params.within_limit));
    if (params?.sort) qs.set("sort", params.sort);
    const s = qs.toString();
    return request(`/api/marketplace/feed${s ? `?${s}` : ""}`);
  },
  checkoutReservation: (token: string) => request(`/api/checkout/${encodeURIComponent(token)}`),

  // Merchant Portal APIs
  merchantProfile: () => request("/api/merchant/profile"),
  merchantProducts: () => request("/api/merchant/products"),
  createMerchantProduct: (payload: Record<string, unknown>) =>
    request("/api/merchant/products", { method: "POST", body: payload }),
  deleteMerchantProduct: (productId: string) =>
    request(`/api/merchant/products/${encodeURIComponent(productId)}`, { method: "DELETE" }),
  bulkUploadProducts: (form: FormData) =>
    request("/api/merchant/products/bulk-upload", { method: "POST", form, timeoutMs: 30000 }),
  merchantOffers: () => request("/api/merchant/offers"),
  createMerchantOffer: (payload: Record<string, unknown>) =>
    request("/api/merchant/offers", { method: "POST", body: payload }),
  deleteMerchantOffer: (offerId: string) =>
    request(`/api/merchant/offers/${encodeURIComponent(offerId)}`, { method: "DELETE" }),
};
