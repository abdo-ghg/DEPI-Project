import type {
  ChatMessage,
  Conversation,
  FeedbackAnalytics,
  FinancialAnalytics,
  InstallmentPlan,
  KbDocument,
  MarketData,
  ReviewItem,
  ScheduleRow,
  SimulationResult,
  TicketAnalysis,
  Transaction,
} from "@/lib/types";

/* Deterministic dates: no locale formatting, so server and client render the same markup. */
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const TODAY = new Date(Date.UTC(2026, 11, 7));

export function fmtDate(iso: string | Date): string {
  const d = typeof iso === "string" ? new Date(iso) : iso;
  if (Number.isNaN(d.getTime())) return typeof iso === "string" ? iso : "";
  return `${String(d.getUTCDate()).padStart(2, "0")} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
}

export function addMonths(base: Date, months: number): Date {
  const d = new Date(base.getTime());
  const day = d.getUTCDate();
  d.setUTCMonth(d.getUTCMonth() + months);
  if (d.getUTCDate() < day) d.setUTCDate(0);
  return d;
}

export function annuity(principal: number, annualRatePercent: number, months: number): number {
  const r = annualRatePercent / 100 / 12;
  if (!Number.isFinite(principal) || months <= 0) return NaN;
  if (r === 0) return principal / months;
  return (principal * r) / (1 - Math.pow(1 + r, -months));
}

export function buildSchedule(
  monthly: number,
  months: number,
  startISO: string,
  paidCount: number,
): ScheduleRow[] {
  const start = new Date(startISO);
  return Array.from({ length: months }, (_, i) => ({
    n: i + 1,
    due: fmtDate(addMonths(start, i + 1)),
    amount: monthly,
    status: i < paidCount ? "paid" : i === paidCount ? "due" : "upcoming",
  }));
}

/* ------------------------------------------------------------------ */
/* chat                                                               */
/* ------------------------------------------------------------------ */

export const quickActions = [
  "دفعت القسط ومسمعش في حسابي، أعمل إيه؟",
  "ما هي طرق الدفع المتاحة ورسومها؟",
  "ما هي مواعيد الأقساط وفترة السماح قبل الغرامة؟",
  "ما هي شروط ورسوم السداد المبكر؟",
  "ما هي خطوات الحل إذا فشلت عملية الدفع وتم خصم المبلغ؟",
  "Can you calculate the total of 6 installments if each installment is 1,250 EGP?",
];

const m = (
  id: string,
  role: ChatMessage["role"],
  text: string,
  at: string,
  extra: Partial<ChatMessage> = {},
): ChatMessage => ({ id, role, text, at, ...extra });

export const demoConversations: Conversation[] = [
  {
    id: "conv-2291",
    title: "Early settlement on plan NF-2291",
    updatedAt: "14:21",
    status: "open",
    messages: [
      m("a1", "user", "I want to close my 12-month plan early. The app says 42,000 EGP outstanding but I have paid 5 instalments.", "14:19", {
        transactionId: "TX-1042",
      }),
      m(
        "a2",
        "assistant",
        "Your outstanding principal after five instalments is 21,437.50 EGP, not 42,000. The app shows the original financed amount. Under §7.3 the settlement fee is the lower of 1.5% of principal or one instalment, so 321.56 EGP. Interest accrues on a daily reducing balance up to the settlement date.",
        "14:21",
        {
          state: "auto",
          citations: [
            {
              document: "Consumer Finance Terms & Conditions",
              docType: "company_policy",
              snippet:
                "The provider may charge an early settlement fee not exceeding 1.5% of the outstanding principal, capped at one monthly instalment.",
              score: 0.86,
            },
            {
              document: "Early Settlement & Refund Policy",
              docType: "company_policy",
              snippet:
                "Accrued interest is calculated on a daily reducing balance from the last instalment date to the settlement date.",
              score: 0.81,
            },
          ],
        },
      ),
      m("a3", "user", "And if I settle on the 20th instead?", "14:26"),
      m(
        "a4",
        "assistant",
        "Settling on 20 December adds 9 more days of accrued interest, about 126.84 EGP, which puts the total at 21,885.90 EGP. The quote is valid for 7 days from the run.",
        "14:27",
        { state: "pending" },
      ),
    ],
  },
  {
    id: "conv-1042",
    title: "Late fee on TX-1042",
    updatedAt: "13:48",
    status: "open",
    messages: [
      m("b1", "user", "My instalment was three days late because the bank transfer took time. Can you remove the 200 EGP fee?", "13:44"),
      m(
        "b2",
        "assistant",
        "A late payment fee of 1.5% per month applies from the day after the due date, and the first occurrence is waived automatically within 48 hours. I have flagged this account for the waiver.",
        "13:48",
        {
          state: "escalated",
          citations: [
            {
              document: "Consumer Finance Terms & Conditions",
              docType: "company_policy",
              snippet: "A late payment fee of 1.5% per month, calculated daily on the overdue instalment, applies from the day after the due date.",
              score: 0.79,
            },
          ],
        },
      ),
    ],
  },
  {
    id: "conv-due",
    title: "Change my due date",
    updatedAt: "12:05",
    status: "escalated",
    messages: [
      m("c1", "user", "Can I move my due date from the 15th to the 25th?", "12:02"),
      m("c2", "assistant", "A due-date change needs a servicing agent. I have passed the thread with your plan details.", "12:05", {
        state: "escalated",
      }),
    ],
  },
];

/* ------------------------------------------------------------------ */
/* instalments                                                        */
/* ------------------------------------------------------------------ */

const plan1Monthly = annuity(36750, 24, 12);
const plan2Monthly = annuity(54000, 22, 18);
const plan3Monthly = annuity(25650, 24, 9);

export const demoPlans: InstallmentPlan[] = [
  {
    id: "NF-2291",
    label: "iPhone 15 Pro",
    merchant: "Raya",
    totalPrice: 42000,
    financed: 36750,
    monthly: plan1Monthly,
    months: 12,
    paid: 5,
    nextDue: "15 Dec 2026",
    status: "active",
    schedule: buildSchedule(plan1Monthly, 12, "2026-06-15", 5),
  },
  {
    id: "NF-3104",
    label: "Living room set",
    merchant: "Ikea Cairo",
    totalPrice: 60000,
    financed: 54000,
    monthly: plan2Monthly,
    months: 18,
    paid: 2,
    nextDue: "03 Jan 2027",
    status: "active",
    schedule: buildSchedule(plan2Monthly, 18, "2026-10-03", 2),
  },
  {
    id: "NF-1180",
    label: "MacBook Air M2",
    merchant: "Switch",
    totalPrice: 28500,
    financed: 25650,
    monthly: plan3Monthly,
    months: 9,
    paid: 9,
    nextDue: "—",
    status: "settled",
    schedule: buildSchedule(plan3Monthly, 9, "2026-02-10", 9),
  },
];

export const demoTotals = {
  activePlans: demoPlans.filter((p) => p.status === "active").length,
  monthlyCommitment: demoPlans.filter((p) => p.status === "active").reduce((s, p) => s + p.monthly, 0),
  financed: demoPlans.reduce((s, p) => s + p.financed, 0),
};

const round2 = (n: number) => Math.round((n + Number.EPSILON) * 100) / 100;

export function simulateLocally(input: {
  total: number;
  down: number;
  rate: number;
  months: number;
  startDate: string;
}): SimulationResult {
  const financed = round2(Math.max(input.total - input.down, 0));
  const months = Math.max(1, Math.round(input.months));
  const totalPayable = round2(financed + financed * (input.rate / 100) * (months / 12));
  const monthly = round2(totalPayable / months);
  const roundingDiff = round2(totalPayable - round2(monthly * months));
  const start = input.startDate || "2026-12-15";
  const base = new Date(start);
  const rows: ScheduleRow[] = Array.from({ length: months }, (_, i) => ({
    n: i + 1,
    due: fmtDate(addMonths(base, i)),
    amount: i === months - 1 ? round2(monthly + roundingDiff) : monthly,
    status: i === 0 ? "due" : "upcoming",
  }));
  return {
    financed,
    monthly,
    totalInterest: round2(totalPayable - financed),
    totalPayable,
    months,
    rate: input.rate,
    startDate: fmtDate(start),
    lastDue: rows.length ? rows[rows.length - 1].due : "",
    rows,
  };
}

/* ------------------------------------------------------------------ */
/* knowledge base                                                     */
/* ------------------------------------------------------------------ */

export const demoDocuments: KbDocument[] = [
  { id: "doc-1", name: "consumer-terms-v4.2.pdf", docType: "company_policy", chunks: 412, indexedAt: "06 Dec 2026", status: "indexed", sizeKb: 1840 },
  { id: "doc-2", name: "early-settlement-v2.1.pdf", docType: "company_policy", chunks: 96, indexedAt: "06 Dec 2026", status: "indexed", sizeKb: 420 },
  { id: "doc-3", name: "fee-schedule-2026.md", docType: "company_policy", chunks: 38, indexedAt: "28 Nov 2026", status: "indexed", sizeKb: 18 },
  { id: "doc-4", name: "bnpl-market-q4.docx", docType: "market_report", chunks: 74, indexedAt: "02 Dec 2026", status: "indexed", sizeKb: 260 },
  { id: "doc-5", name: "merchant-onboarding-faq.md", docType: "faq", chunks: 52, indexedAt: "21 Nov 2026", status: "indexed", sizeKb: 24 },
];

/* ------------------------------------------------------------------ */
/* ticket analyzer                                                    */
/* ------------------------------------------------------------------ */

export const samplePrompts = [
  "I was charged twice for my November instalment on TX-1042 and I want the 200 EGP late fee refunded.",
  "Can I pay off my plan early and how much would that cost me?",
  "My salary arrives on the 28th, can my due date move to the 30th?",
  "I applied for 60,000 EGP over 18 months, what is the monthly payment at 22%?",
];

export const demoTicket: TicketAnalysis = {
  id: "resp-8841",
  message: samplePrompts[0],
  workflowState: "awaiting_human_review",
  category: "billing_dispute",
  sentiment: -0.42,
  priority: "high",
  draft:
    "I can see the duplicate charge on TX-1042. The second debit was released on 05 December and lands back on your card within 3 to 5 working days. The 200 EGP late fee is waived as a first occurrence, so your next instalment stays at its usual amount.",
  calculator: {
    label: "Duplicate charge · TX-1042",
    rows: [
      { k: "Instalment amount", v: "3,475.00" },
      { k: "Charged twice", v: "6,950.00" },
      { k: "Refund due", v: "3,475.00" },
      { k: "Late fee waived", v: "200.00" },
    ],
    total: { k: "Net refund", v: "3,675.00 EGP" },
  },
  facts: [
    "TX-1042 is an active 12-month plan with 5 of 12 instalments paid.",
    "The duplicate debit is present in the settlement file for 05 Dec.",
    "No previous late-fee waiver on this account.",
  ],
  snippets: [
    {
      document: "Consumer Finance Terms & Conditions",
      docType: "company_policy",
      snippet: "Duplicate debits are reversed to the original payment method within five working days of identification.",
      score: 0.88,
    },
    {
      document: "fee-schedule-2026.md",
      docType: "company_policy",
      snippet: "The first late payment on an account is waived automatically when the delay is under 48 hours and no prior waiver exists.",
      score: 0.74,
    },
  ],
  steps: [
    { name: "Router", state: "done", detail: "intent billing_dispute · sentiment −0.42" },
    { name: "RAG", state: "done", detail: "2 passages above threshold" },
    { name: "Calculator", state: "done", detail: "refund and fee run in 84 ms" },
    { name: "Guardrail", state: "done", detail: "no unsupported claim found" },
    { name: "Human review", state: "running", detail: "queued for approval" },
  ],
};

/* ------------------------------------------------------------------ */
/* review queue                                                       */
/* ------------------------------------------------------------------ */

export const demoResponses: ReviewItem[] = [
  {
    id: "resp-8841",
    customer: "Aya Mostafa",
    category: "billing_dispute",
    sentiment: -0.42,
    priority: "high",
    status: "PENDING",
    draft:
      "I can see the duplicate charge on TX-1042. The second debit was released on 05 December and lands back on your card within 3 to 5 working days. The 200 EGP late fee is waived as a first occurrence.",
    note: "Compliance wants the refund wording checked before it goes out.",
    ageMinutes: 12,
    transactionId: "TX-1042",
  },
  {
    id: "resp-8836",
    customer: "Youssef Hassan",
    category: "late_fee",
    sentiment: -0.31,
    priority: "medium",
    status: "ESCALATED_TO_SPECIALIST",
    draft:
      "A late fee of 200 EGP applies because the payment landed after the due date. I can send the exact breakdown.",
    note: "Customer disputes the transfer timing; needs the bank statement.",
    ageMinutes: 34,
    transactionId: "TX-1042",
  },
  {
    id: "resp-8827",
    customer: "Mariam Fouad",
    category: "plan_change",
    sentiment: 0.18,
    priority: "low",
    status: "AUTO_APPROVED",
    draft:
      "Moving from 12 to 18 months on 60,000 EGP brings the instalment to 3,543 EGP. The change takes effect from the next cycle.",
    note: "",
    ageMinutes: 68,
  },
  {
    id: "resp-8819",
    customer: "Salma Nabil",
    category: "late_fee",
    sentiment: 0.02,
    priority: "low",
    status: "APPROVED",
    draft: "The two-day delay carries 1.85 EGP and the first occurrence is waived automatically.",
    note: "Approved with the standard waiver wording.",
    ageMinutes: 95,
  },
  {
    id: "resp-8804",
    customer: "Karim Adel",
    category: "limit_review",
    sentiment: -0.55,
    priority: "high",
    status: "ESCALATED_TO_SPECIALIST",
    draft: "Limit reviews run monthly on the bureau file. Your notice was issued on 02 December.",
    note: "Needs the bureau reason codes, which the corpus cannot supply.",
    ageMinutes: 140,
  },
  {
    id: "resp-8798",
    customer: "Nour Ibrahim",
    category: "early_settlement",
    sentiment: 0.4,
    priority: "low",
    status: "REJECTED",
    draft: "You can settle today for 37,567.05 EGP including the 1.5% fee.",
    note: "Rejected: the quote expired and the amount is out of date.",
    ageMinutes: 210,
  },
];

/* ------------------------------------------------------------------ */
/* analytics                                                          */
/* ------------------------------------------------------------------ */

export const demoFinancial: FinancialAnalytics = {
  kpis: [
    { label: "Tickets this month", value: "1,284", delta: "+4.2%" },
    { label: "Avg resolution", value: "42 s", delta: "−6 s" },
    { label: "Profit this month", value: "EGP 412k", delta: "+7.8%" },
    { label: "Target attainment", value: "96%", delta: "−3 pts" },
  ],
  cities: [
    { name: "Cairo", volume: 412, x: 0.52, y: 0.3 },
    { name: "Giza", volume: 268, x: 0.44, y: 0.34 },
    { name: "Alexandria", volume: 154, x: 0.36, y: 0.16 },
    { name: "Mansoura", volume: 96, x: 0.5, y: 0.19 },
    { name: "Hurghada", volume: 63, x: 0.62, y: 0.5 },
    { name: "Aswan", volume: 41, x: 0.5, y: 0.82 },
  ],
  monthly: [
    { month: "Jan", volume: 720, profit: 268, target: 250 },
    { month: "Feb", volume: 688, profit: 281, target: 262 },
    { month: "Mar", volume: 812, profit: 296, target: 275 },
    { month: "Apr", volume: 764, profit: 312, target: 290 },
    { month: "May", volume: 902, profit: 324, target: 305 },
    { month: "Jun", volume: 861, profit: 338, target: 320 },
    { month: "Jul", volume: 1010, profit: 352, target: 335 },
    { month: "Aug", volume: 968, profit: 366, target: 350 },
    { month: "Sep", volume: 1132, profit: 381, target: 365 },
    { month: "Oct", volume: 1074, profit: 396, target: 380 },
    { month: "Nov", volume: 1232, profit: 398, target: 402 },
    { month: "Dec", volume: 1284, profit: 412, target: 410 },
  ],
  recommendations: [
    "November is the only month under target: 398k booked against 402k, and the late-fee backlog accounts for most of the 4k gap.",
    "Volume is up 78% since January while profit is up 54%, so profit per ticket fell from 372 EGP to 321 EGP.",
    "Late-fee disputes are the largest ticket category in Giza; a clearer due-date reminder would cut them.",
  ],
  paymentMethods: [
    { name: "Card", value: 42 },
    { name: "Wallet", value: 27 },
    { name: "Bank transfer", value: 19 },
    { name: "Cash", value: 12 },
  ],
  ticketRisk: [
    { band: "Low", count: 640 },
    { band: "Medium", count: 210 },
    { band: "High", count: 84 },
    { band: "Critical", count: 22 },
  ],
  preprocessing: {
    rowsIn: 14200,
    rowsOut: 13842,
    dropped: 358,
    notes: [
      "Dropped 214 rows with a missing transaction_id.",
      "Coerced 96 amount strings that carried Arabic-Indic digits.",
      "Removed 48 duplicate rows on (transaction_id, due_date).",
      "Left the 12 rows with a negative amount in place and flagged them.",
    ],
  },
};

export const demoFeedback: FeedbackAnalytics = {
  average: 4.3,
  positivePct: 82,
  nps: 41,
  stars: [
    { star: 5, count: 486 },
    { star: 4, count: 212 },
    { star: 3, count: 74 },
    { star: 2, count: 31 },
    { star: 1, count: 18 },
  ],
  aspects: [
    { name: "Speed", score: 4.4 },
    { name: "Clarity", score: 4.1 },
    { name: "Accuracy", score: 4.6 },
    { name: "Staff", score: 4.2 },
    { name: "App", score: 3.8 },
  ],
  reviews: [
    { id: "r1", customer: "Aya Mostafa", rating: 5, aspect: "Accuracy", comment: "The answer cited the exact clause, so I stopped worrying about the number.", at: "06 Dec 2026" },
    { id: "r2", customer: "Youssef Hassan", rating: 3, aspect: "Speed", comment: "Correct in the end, but it took a day to hear about the waiver.", at: "05 Dec 2026" },
    { id: "r3", customer: "Mariam Fouad", rating: 4, aspect: "Clarity", comment: "The instalment table was clear. The fee line needed reading twice.", at: "04 Dec 2026" },
    { id: "r4", customer: "Karim Adel", rating: 2, aspect: "Staff", comment: "Still waiting for the reason my limit changed.", at: "03 Dec 2026" },
    { id: "r5", customer: "Salma Nabil", rating: 5, aspect: "App", comment: "Arabic reply, no switching to English. Good.", at: "02 Dec 2026" },
    { id: "r6", customer: "Nour Ibrahim", rating: 4, aspect: "Accuracy", comment: "Settlement figure matched the branch to the pound.", at: "01 Dec 2026" },
  ],
};

/* ------------------------------------------------------------------ */
/* market + transactions                                              */
/* ------------------------------------------------------------------ */

export const demoMarket: MarketData = {
  isLive: false,
  updatedAt: "07 Dec 2026, 14:20",
  rows: [
    { provider: "ValU", product: "Checkout BNPL", rate: 21, tenor: "6–36 mo", updatedAt: "07 Dec", change: -0.5 },
    { provider: "Sympl", product: "4 instalments", rate: 0, tenor: "6 wk", updatedAt: "07 Dec", change: 0 },
    { provider: "Contact", product: "Checkout BNPL", rate: 23.5, tenor: "12 mo", updatedAt: "07 Dec", change: 1 },
    { provider: "Shahry", product: "Checkout BNPL", rate: 26, tenor: "12 mo", updatedAt: "06 Dec", change: 0 },
    { provider: "Forsa", product: "Checkout BNPL", rate: 24, tenor: "9 mo", updatedAt: "06 Dec", change: -0.25 },
    { provider: "Bank Misr", product: "Personal loan", rate: 22.5, tenor: "60 mo", updatedAt: "05 Dec", change: 0.25 },
  ],
  ours: [
    { label: "12-month plan", rate: 24 },
    { label: "18-month plan", rate: 22 },
  ],
};

export const demoTransactions: Transaction[] = [
  { id: "TX-1042", customer: "Aya Mostafa", amount: 42000, paid: 5, months: 12, status: "ACTIVE", method: "Card", category: "Electronics", city: "Cairo", createdAt: "12 Jul 2026", nextDue: "15 Dec 2026" },
  { id: "TX-1108", customer: "Mariam Fouad", amount: 60000, paid: 2, months: 18, status: "ACTIVE", method: "Bank transfer", category: "Furniture", city: "Giza", createdAt: "03 Nov 2026", nextDue: "03 Jan 2027" },
  { id: "TX-0987", customer: "Youssef Hassan", amount: 18500, paid: 7, months: 9, status: "LATE", method: "Wallet", category: "Mobile", city: "Alexandria", createdAt: "22 Apr 2026", nextDue: "02 Dec 2026" },
  { id: "TX-1180", customer: "Salma Nabil", amount: 28500, paid: 9, months: 9, status: "SETTLED", method: "Card", category: "Computers", city: "Cairo", createdAt: "10 Feb 2026", nextDue: "—" },
  { id: "TX-1201", customer: "Karim Adel", amount: 45000, paid: 0, months: 12, status: "PENDING", method: "Cash", category: "Travel", city: "Mansoura", createdAt: "05 Dec 2026", nextDue: "—" },
  { id: "TX-1215", customer: "Nour Ibrahim", amount: 32000, paid: 3, months: 12, status: "ACTIVE", method: "Card", category: "Electronics", city: "Hurghada", createdAt: "18 Sep 2026", nextDue: "18 Dec 2026" },
];

export const demoSources = ["cbe.org.eg", "valu.com.eg", "sympl.com", "contact.eg", "shahry.com", "forsa.com"];
