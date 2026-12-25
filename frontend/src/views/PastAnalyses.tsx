import { useEffect, useState } from "react";
import { ChevronRight, Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { getAnalysis, listAnalyses } from "@/lib/api";
import { scoreColorVar } from "@/lib/score";
import {
  MARKET_OPTIONS,
  RISK_OPTIONS,
  STYLE_OPTIONS,
  formatSectors,
  type AnalysisResult,
  type AnalysisSummary,
} from "@/lib/types";

interface Props {
  onOpen: (result: AnalysisResult) => void;
  onNewAnalysis: () => void;
}

export function PastAnalyses({ onOpen, onNewAnalysis }: Props) {
  const [rows, setRows] = useState<AnalysisSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [opening, setOpening] = useState<number | null>(null);

  useEffect(() => {
    listAnalyses().then(setRows, (e: Error) => setError(e.message));
  }, []);

  const open = async (id: number) => {
    setOpening(id);
    setError(null);
    try {
      onOpen(await getAnalysis(id));
    } catch (e) {
      setError((e as Error).message);
      setOpening(null);
    }
  };

  return (
    <div className="mx-auto max-w-4xl px-6 py-10">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold tracking-tight">Past analyses</h1>
        <Button variant="outline" size="sm" onClick={onNewAnalysis}>
          <Plus className="h-4 w-4" /> New Analysis
        </Button>
      </div>

      {error && (
        <p role="alert" className="mb-4 text-sm text-[hsl(var(--danger))]">
          {error}
        </p>
      )}
      {!rows && !error && <p className="text-sm text-muted-foreground">Loading…</p>}
      {rows?.length === 0 && (
        <p className="text-sm text-muted-foreground">
          Nothing saved yet. Each analysis you run will appear here.
        </p>
      )}

      <ul className="grid gap-3">
        {rows?.map((row) => (
          <li key={row.id}>
            <button
              onClick={() => open(row.id)}
              disabled={opening !== null}
              className="flex w-full items-center gap-4 rounded-lg border border-border bg-card p-4 text-left transition-colors hover:border-primary/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-60"
            >
              <div className="min-w-0 flex-1">
                <p className="font-semibold">{row.tickers.join(", ") || "No stocks ranked"}</p>
                <p className="mb-2 text-xs text-muted-foreground">
                  {new Date(row.created_at).toLocaleString(undefined, {
                    dateStyle: "medium",
                    timeStyle: "short",
                  })}
                </p>
                <div className="flex flex-wrap gap-1.5">
                  <Badge variant="secondary">
                    {MARKET_OPTIONS.find((m) => m.value === row.market)?.label ?? row.market}
                  </Badge>
                  <Badge variant="secondary">
                    {RISK_OPTIONS.find((r) => r.value === row.risk_appetite)?.label ?? row.risk_appetite} risk
                  </Badge>
                  <Badge variant="secondary">
                    {STYLE_OPTIONS.find((s) => s.value === row.style)?.label ?? row.style}
                  </Badge>
                  <Badge variant="secondary">{formatSectors(row.sectors)}</Badge>
                </div>
              </div>
              {row.top_score !== null && (
                <div className="text-right">
                  <div className="text-2xl font-bold" style={{ color: scoreColorVar(row.top_score) }}>
                    {row.top_score.toFixed(1)}
                  </div>
                  <p className="text-xs text-muted-foreground">Top score</p>
                </div>
              )}
              <ChevronRight className="h-4 w-4 shrink-0 text-muted-foreground" />
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
