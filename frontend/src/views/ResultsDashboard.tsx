import { useState } from "react";
import { Crown, History, Plus, ShieldAlert, Zap } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { StockDrilldown } from "./StockDrilldown";
import { cn } from "@/lib/utils";
import { fragilityTone, scoreTone } from "@/lib/score";
import {
  DIVERGENCE_LABEL,
  MARKET_OPTIONS,
  RISK_OPTIONS,
  STYLE_OPTIONS,
  formatSectors,
  type AnalysisResult,
  type StockScore,
} from "@/lib/types";

interface Props {
  result: AnalysisResult;
  onNewAnalysis: () => void;
  onShowHistory: () => void;
}

export function ResultsDashboard({ result, onNewAnalysis, onShowHistory }: Props) {
  const [selected, setSelected] = useState<StockScore | null>(null);
  const [open, setOpen] = useState(false);

  const { profile, rankings } = result;
  const sorted = [...rankings].sort((a, b) => b.final_score - a.final_score);

  const openStock = (s: StockScore) => {
    setSelected(s);
    setOpen(true);
  };

  const pills = [
    MARKET_OPTIONS.find((m) => m.value === profile.market)?.label ?? profile.market,
    `${RISK_OPTIONS.find((r) => r.value === profile.risk_appetite)?.label ?? profile.risk_appetite} risk`,
    STYLE_OPTIONS.find((s) => s.value === profile.style)?.label ?? profile.style,
    formatSectors(profile.sectors),
    `$${profile.budget.toLocaleString()}`,
  ];

  return (
    <div className="min-h-screen">
      {/* Top bar */}
      <div className="sticky top-0 z-20 border-b border-border bg-background/80 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-6 py-4">
          <div className="flex flex-wrap items-center gap-2">
            <span className="mr-1 text-sm font-semibold">Your matches</span>
            {pills.map((p) => (
              <Badge key={p} variant="secondary">
                {p}
              </Badge>
            ))}
            {result.analysis_id === null && <Badge variant="warning">Not saved</Badge>}
          </div>
          <div className="flex gap-2">
            <Button variant="ghost" size="sm" onClick={onShowHistory}>
              <History className="h-4 w-4" /> Past analyses
            </Button>
            <Button variant="outline" size="sm" onClick={onNewAnalysis}>
              <Plus className="h-4 w-4" /> New Analysis
            </Button>
          </div>
        </div>
      </div>

      {/* Main */}
      <div className="mx-auto max-w-6xl px-6 py-8">
        <h1 className="text-2xl font-bold tracking-tight">Ranked results</h1>
        <p className="mb-6 mt-1 text-sm text-muted-foreground">
          {sorted.length} stocks scored on fundamentals and competitive moat. Click any card for the
          full breakdown.
        </p>

        <div className="grid grid-cols-1 gap-4">
          {sorted.map((stock, i) => (
            <StockCard key={stock.ticker} stock={stock} rank={i + 1} onClick={() => openStock(stock)} />
          ))}
        </div>
      </div>

      <StockDrilldown stock={selected} open={open} onOpenChange={setOpen} />
    </div>
  );
}

function StockCard({
  stock,
  rank,
  onClick,
}: {
  stock: StockScore;
  rank: number;
  onClick: () => void;
}) {
  const top = rank === 1;
  const tone = scoreTone(stock.final_score);

  return (
    <button
      onClick={onClick}
      className={cn(
        "group grid grid-cols-1 items-center gap-5 rounded-lg border bg-card p-5 text-left transition-all hover:border-primary/60 md:grid-cols-[auto_1fr_auto]",
        top ? "border-primary ring-1 ring-primary" : "border-border"
      )}
    >
      {/* Rank + identity */}
      <div className="flex items-center gap-4">
        <div
          className={cn(
            "flex h-12 w-12 shrink-0 items-center justify-center rounded-lg text-lg font-bold",
            top ? "bg-primary text-primary-foreground" : "bg-secondary text-muted-foreground"
          )}
        >
          {top ? <Crown className="h-5 w-5" /> : `#${rank}`}
        </div>
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xl font-bold tracking-tight">{stock.ticker}</span>
            {top && <Badge variant="default">Top Pick</Badge>}
            {stock.divergence_flag && (
              <Badge variant="warning" title={DIVERGENCE_LABEL[stock.divergence_type]}>
                <Zap className="mr-1 h-3 w-3" /> Split {stock.divergence.toFixed(1)}
              </Badge>
            )}
            {stock.red_team && (
              <Badge
                variant={fragilityTone(stock.red_team.thesis_fragility)}
                title="Red-team thesis fragility (higher = more fragile)"
              >
                <ShieldAlert className="mr-1 h-3 w-3" />
                Fragility {stock.red_team.thesis_fragility.toFixed(1)}
              </Badge>
            )}
          </div>
          <p className="text-sm text-muted-foreground">{stock.company_name}</p>
        </div>
      </div>

      {/* Sub-scores */}
      <div className="grid grid-cols-2 gap-4 md:max-w-sm">
        <SubBar label="Quant" score={stock.quant.score} />
        <SubBar label="Qual" score={stock.qual.score} />
      </div>

      {/* Hero final score */}
      <div className="text-right">
        <div
          className="text-4xl font-bold leading-none tracking-tight"
          style={{ color: `hsl(var(--${tone}))` }}
        >
          {stock.final_score.toFixed(1)}
        </div>
        <p className="mt-1 text-xs uppercase tracking-wide text-muted-foreground">Final / 10</p>
      </div>
    </button>
  );
}

function SubBar({ label, score }: { label: string; score: number }) {
  const tone = scoreTone(score);
  return (
    <div>
      <div className="mb-1 flex items-center justify-between text-xs">
        <span className="text-muted-foreground">{label}</span>
        <span className="font-semibold tabular-nums">{score.toFixed(1)}</span>
      </div>
      <Progress value={score * 10} indicatorStyle={{ backgroundColor: `hsl(var(--${tone}))` }} />
    </div>
  );
}
