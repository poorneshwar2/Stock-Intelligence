// TypeScript mirrors of the backend Pydantic schemas (backend/data/schemas.py).

export type Market = "us" | "india";
export type RiskAppetite = "conservative" | "moderate" | "aggressive";
export type InvestorStyle =
  | "growth"
  | "value"
  | "dividend"
  | "index_passive"
  | "contrarian";
export type Sector =
  | "technology"
  | "healthcare"
  | "finance"
  | "energy"
  | "consumer"
  | "industrial"
  | "any";

export interface InvestorProfile {
  market: Market;
  risk_appetite: RiskAppetite;
  budget: number;
  style: InvestorStyle;
  sectors: Sector[];
}

export interface InvestorContext {
  summary: string;
  emphasis_metrics: string[];
  profile: InvestorProfile;
}

export interface QuantBreakdown {
  pe_ratio: number | null;
  pb_ratio: number | null;
  ev_ebitda: number | null;
  revenue_growth: number | null;
  eps_growth: number | null;
  debt_to_equity: number | null;
  interest_coverage: number | null;
  roe: number | null;
  roic: number | null;
  income_statement_health: string | null;
  balance_sheet_strength: string | null;
  cash_flow_quality: string | null;
  score: number;
  reasoning: string;
}

export interface QualBreakdown {
  moat_type: string | null;
  pricing_power: string | null;
  network_effects: string | null;
  switching_costs: string | null;
  cost_advantages: string | null;
  score: number;
  reasoning: string;
}

export interface RedTeamReport {
  ticker: string;
  bear_case: string;
  key_risks: string[];
  what_would_break_it: string[];
  thesis_fragility: number;
  reasoning: string;
}

export type DivergenceType =
  | "aligned"
  | "strong_fundamentals_weak_moat"
  | "strong_moat_weak_fundamentals";

export interface StockScore {
  ticker: string;
  company_name: string;
  quant: QuantBreakdown;
  qual: QualBreakdown;
  final_score: number;
  // Phase 5
  divergence: number;
  divergence_flag: boolean;
  divergence_type: DivergenceType;
  red_team: RedTeamReport | null;
}

export const DIVERGENCE_LABEL: Record<DivergenceType, string> = {
  aligned: "Analysts aligned",
  strong_fundamentals_weak_moat: "Strong financials, weak moat",
  strong_moat_weak_fundamentals: "Strong moat, weak financials",
};

export interface AnalysisResult {
  profile: InvestorProfile;
  investor_context: InvestorContext | null;
  tickers: string[];
  rankings: StockScore[];
  analysis_id: number | null; // null when the run could not be saved
}

/** One line in the past-analyses list. */
export interface AnalysisSummary {
  id: number;
  created_at: string;
  market: Market;
  risk_appetite: RiskAppetite;
  style: InvestorStyle;
  sectors: Sector[];
  tickers: string[];
  top_score: number | null;
}

// --- UI option metadata (labels/descriptions used by the wizard) ---

export const MARKET_OPTIONS: {
  value: Market;
  label: string;
  sub: string;
  emoji: string;
}[] = [
  { value: "us", label: "US Stocks", sub: "NYSE / NASDAQ", emoji: "🇺🇸" },
  { value: "india", label: "Indian Stocks", sub: "BSE / NSE", emoji: "🇮🇳" },
];

export const RISK_OPTIONS: {
  value: RiskAppetite;
  label: string;
  desc: string;
  accent: string;
}[] = [
  { value: "conservative", label: "Conservative", desc: "Lower volatility, capital preservation", accent: "success" },
  { value: "moderate", label: "Moderate", desc: "Balanced risk and return", accent: "warning" },
  { value: "aggressive", label: "Aggressive", desc: "Higher volatility, growth-seeking", accent: "danger" },
];

export const BUDGET_STOPS = [1000, 5000, 10000, 25000, 50000, 100000];

export const STYLE_OPTIONS: {
  value: InvestorStyle;
  label: string;
  desc: string;
}[] = [
  { value: "growth", label: "Growth", desc: "Companies expanding revenue and earnings fast" },
  { value: "value", label: "Value", desc: "Undervalued names trading below intrinsic worth" },
  { value: "dividend", label: "Dividend", desc: "Steady income from consistent payouts" },
  { value: "index_passive", label: "Index / Passive", desc: "Broad, low-churn, market-tracking exposure" },
  { value: "contrarian", label: "Contrarian", desc: "Out-of-favour names with turnaround potential" },
];

export const SECTOR_OPTIONS: { value: Exclude<Sector, "any">; label: string }[] = [
  { value: "technology", label: "Technology" },
  { value: "healthcare", label: "Healthcare" },
  { value: "finance", label: "Finance" },
  { value: "energy", label: "Energy" },
  { value: "consumer", label: "Consumer" },
  { value: "industrial", label: "Industrial" },
];

export const formatSectors = (sectors: Sector[]): string =>
  sectors.includes("any")
    ? "All sectors"
    : sectors.map((s) => SECTOR_OPTIONS.find((o) => o.value === s)?.label ?? s).join(" + ");
