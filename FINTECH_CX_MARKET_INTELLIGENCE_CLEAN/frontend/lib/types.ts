export type Role = "client" | "staff" | "merchant";

export type SessionUser = { name: string; email: string; role: Role; merchantId?: string };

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

export type ProductCard = {
  product_id: string;
  title: string;
  merchant_name?: string;
  category?: string;
  image: string;
  total_price: string;
  original_price?: string;
  monthly_installment: string;
  plan_id: string;
  plan_label: string;
  months?: number;
  is_zero_interest?: boolean;
  offer_badge?: string | null;
  offer_title?: string | null;
  offer_ends_at?: string | null;
  affordable: boolean;
  checkout_url: string;
  key_selling_points?: string;
};

export type ChatMessage = {
  id: string;
  role: "user" | "assistant" | "system";
  text: string;
  at: string;
  state?: "auto" | "pending" | "escalated";
  citations?: Citation[];
  transactionId?: string;
  activeAgent?: string;
  productCards?: ProductCard[];
};

export type MerchantOffer = {
  offer_id: string;
  tenant_id: string;
  merchant_id: string;
  product_id: string | null;
  title: string;
  offer_type: "percentage_discount" | "fixed_discount" | "zero_interest_bnpl" | "promo_code";
  discount_value: string;
  bnpl_months: number | null;
  promo_code: string | null;
  starts_at: string;
  ends_at: string;
  status: "SCHEDULED" | "ACTIVE" | "EXPIRED";
};

export type MerchantProduct = {
  product_id: string;
  tenant_id: string;
  merchant_id: string;
  merchant_name?: string;
  sku: string;
  title: string;
  description: string;
  category: string;
  price_egp: string;
  stock_qty: number;
  status: string;
  image_url: string;
  key_selling_points: string;
  target_audience: string;
};

export type MarketplaceProduct = MerchantProduct & {
  effective_price_egp: string;
  discount_egp: string;
  affordable: boolean;
  active_offer: MerchantOffer | null;
  lowest_monthly_egp: string;
  lead_monthly_egp: string;
  lead_plan_label: string;
  lead_plan_label_ar: string;
  is_zero_interest: boolean;
};

export type HotDeal = {
  offer_id: string;
  offer_title: string;
  offer_type: string;
  ends_at: string;
  product_id: string;
  product_title: string;
  merchant_name: string;
  image_url: string;
  effective_price_egp: string;
  monthly_installment_egp: string;
  plan_label: string;
  plan_label_ar: string;
  affordable: boolean;
};

export type MarketplaceFeed = {
  tenant_id: string;
  customer_id: string;
  credit_limit_egp: string;
  available_credit_limit_egp: string;
  within_limit_only: boolean;
  hot_deals: HotDeal[];
  categories: string[];
  merchants: { merchant_id: string; name: string }[];
  products: MarketplaceProduct[];
};

export type MerchantProfile = {
  tenant_id: string;
  merchant_id: string;
  name: string;
  webhook_url: string;
  webhook_secret: string;
  signature_header: string;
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
