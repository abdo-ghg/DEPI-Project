export type Role = "client" | "staff";

export type SessionUser = { name: string; email: string; role: Role };

export type Session = {
  token?: string;
  user: SessionUser;
  demo: boolean;
  provider?: string;
};

export type HealthStatus = { ok: boolean; label: string; detail: string };

export type ProviderStatus = { mode: string; model: string; live: boolean };

export type Citation = {
  document: string;
  docType?: string;
  snippet: string;
  score?: number;
};

export type ChatMessage = {
  id: string;
  role: "user" | "assistant" | "system";
  text: string;
  at: string;
  state?: "auto" | "pending" | "escalated";
  citations?: Citation[];
  transactionId?: string;
};

export type Conversation = {
  id: string;
  title: string;
  updatedAt: string;
  status: string;
  messages: ChatMessage[];
};

export type ScheduleRow = {
  n: number;
  due: string;
  amount: number;
  status: "paid" | "due" | "upcoming";
};

export type InstallmentPlan = {
  id: string;
  label: string;
  merchant: string;
  totalPrice: number;
  financed: number;
  monthly: number;
  months: number;
  paid: number;
  nextDue: string;
  status: string;
  schedule: ScheduleRow[];
};

export type SimulationResult = {
  financed: number;
  monthly: number;
  totalInterest: number;
  totalPayable: number;
  months: number;
  rate: number;
  startDate: string;
  lastDue: string;
  rows: ScheduleRow[];
};

export type DocType = "company_policy" | "market_report" | "faq";

export type KbDocument = {
  id: string;
  name: string;
  docType: DocType;
  chunks: number;
  indexedAt: string;
  status: string;
  sizeKb?: number;
};

export type WorkflowStep = {
  name: string;
  state: "done" | "running" | "waiting";
  detail: string;
};

export type TicketAnalysis = {
  id: string;
  message: string;
  workflowState: string;
  category: string;
  sentiment: number;
  priority: string;
  draft: string;
  calculator?: {
    label: string;
    rows: { k: string; v: string }[];
    total?: { k: string; v: string };
  };
  facts: string[];
  snippets: Citation[];
  steps: WorkflowStep[];
};

export type ReviewStatus =
  | "PENDING"
  | "APPROVED"
  | "AUTO_APPROVED"
  | "ESCALATED_TO_SPECIALIST"
  | "REJECTED";

export type ReviewItem = {
  id: string;
  customer: string;
  category: string;
  sentiment: number;
  priority: string;
  status: ReviewStatus;
  draft: string;
  note: string;
  ageMinutes: number;
  transactionId?: string;
};

export type CityDatum = { name: string; volume: number; x: number; y: number };

export type MonthlyDatum = {
  month: string;
  volume: number;
  profit: number;
  target: number;
  forecast?: boolean;
};

export type FinancialAnalytics = {
  kpis: { label: string; value: string; delta?: string }[];
  cities: CityDatum[];
  monthly: MonthlyDatum[];
  recommendations: string[];
  paymentMethods: { name: string; value: number }[];
  ticketRisk: { band: string; count: number }[];
  preprocessing: { rowsIn: number; rowsOut: number; dropped: number; notes: string[] };
};

export type FeedbackAnalytics = {
  average: number;
  positivePct: number;
  nps: number;
  stars: { star: number; count: number }[];
  aspects: { name: string; score: number }[];
  reviews: {
    id: string;
    customer: string;
    rating: number;
    aspect: string;
    comment: string;
    at: string;
  }[];
};

export type MarketRow = {
  provider: string;
  product: string;
  rate: number;
  tenor: string;
  updatedAt: string;
  change?: number;
};

export type MarketData = {
  isLive: boolean;
  updatedAt: string;
  rows: MarketRow[];
  ours: { label: string; rate: number }[];
};

export type Transaction = {
  id: string;
  customer: string;
  amount: number;
  paid: number;
  months: number;
  status: string;
  method: string;
  category: string;
  city: string;
  createdAt: string;
  nextDue: string;
};
