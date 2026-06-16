import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";
import { formatNum, formatPct, scoreTone } from "@/lib/score";
import type { StockScore } from "@/lib/types";

interface Props {
  stock: StockScore | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function StockDrilldown({ stock, open, onOpenChange }: Props) {
  if (!stock) return null;
  const { quant, qual } = stock;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <div className="flex items-center gap-3">
            <DialogTitle className="text-2xl">{stock.ticker}</DialogTitle>
            <Badge variant={scoreTone(stock.final_score)}>
              Final {stock.final_score.toFixed(1)}/10
            </Badge>
          </div>
          <DialogDescription>{stock.company_name}</DialogDescription>
        </DialogHeader>

        <Tabs defaultValue="quant" className="w-full">
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="quant">Quantitative</TabsTrigger>
            <TabsTrigger value="qual">Qualitative</TabsTrigger>
          </TabsList>

          {/* Quant tab */}
          <TabsContent value="quant">
            <SubScore label="Quantitative score" score={quant.score} />
            <div className="mt-4 divide-y divide-border rounded-lg border border-border">
              <MetricRow label="P/E ratio" value={formatNum(quant.pe_ratio)} />
              <MetricRow label="P/B ratio" value={formatNum(quant.pb_ratio)} />
              <MetricRow label="EV / EBITDA" value={formatNum(quant.ev_ebitda)} />
              <MetricRow label="Revenue growth" value={formatPct(quant.revenue_growth)} />
              <MetricRow label="EPS growth" value={formatPct(quant.eps_growth)} />
              <MetricRow label="Debt / equity" value={formatNum(quant.debt_to_equity)} />
              <MetricRow label="Interest coverage" value={formatNum(quant.interest_coverage)} />
              <MetricRow label="ROE" value={formatPct(quant.roe)} />
              <MetricRow label="ROIC" value={formatPct(quant.roic)} />
            </div>
            {quant.reasoning && (
              <Reasoning title="How this score was derived" text={quant.reasoning} />
            )}
          </TabsContent>

          {/* Qual tab */}
          <TabsContent value="qual">
            <SubScore label="Qualitative score" score={qual.score} />
            <div className="mt-4 divide-y divide-border rounded-lg border border-border">
              <MetricRow label="Moat type" value={qual.moat_type ?? "—"} />
              <MetricRow label="Pricing power" value={qual.pricing_power ?? "—"} />
              <MetricRow label="Network effects" value={qual.network_effects ?? "—"} />
              <MetricRow label="Switching costs" value={qual.switching_costs ?? "—"} />
              <MetricRow label="Cost advantages" value={qual.cost_advantages ?? "—"} />
            </div>
            {qual.reasoning && <Reasoning title="Moat analysis" text={qual.reasoning} />}
          </TabsContent>
        </Tabs>
      </DialogContent>
    </Dialog>
  );
}

function SubScore({ label, score }: { label: string; score: number }) {
  const tone = scoreTone(score);
  return (
    <div className="flex items-center justify-between rounded-lg border border-border bg-secondary/50 px-4 py-3">
      <span className="text-sm text-muted-foreground">{label}</span>
      <span className="text-2xl font-bold" style={{ color: `hsl(var(--${tone}))` }}>
        {score.toFixed(1)}
        <span className="text-sm font-normal text-muted-foreground">/10</span>
      </span>
    </div>
  );
}

function MetricRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between px-4 py-2.5 text-sm">
      <span className="text-muted-foreground">{label}</span>
      <span className="font-medium capitalize tabular-nums">{value}</span>
    </div>
  );
}

function Reasoning({ title, text }: { title: string; text: string }) {
  return (
    <div className="mt-4">
      <p className="mb-1.5 text-xs font-medium uppercase tracking-wide text-muted-foreground">
        {title}
      </p>
      <p className="rounded-lg border border-border bg-secondary/40 p-3 text-sm leading-relaxed text-foreground/90">
        {text}
      </p>
    </div>
  );
}
