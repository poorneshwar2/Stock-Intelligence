import { useEffect, useRef, useState } from "react";
import { AlertTriangle, Check, Loader2, RotateCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import type { AnalysisResult } from "@/lib/types";

interface Props {
  pending: Promise<AnalysisResult>;
  error: string | null;
  onComplete: (data: AnalysisResult) => void;
  onError: (message: string) => void;
  onRetry: () => void;
  onCancel: () => void;
}

const STAGES = [
  { key: "profiler", label: "Profiler", desc: "Validating your investor profile" },
  { key: "personal", label: "Personal", desc: "Synthesizing investor context" },
  { key: "stock_picker", label: "Stock Picker", desc: "Selecting matching tickers" },
  { key: "quant", label: "Quant Analyst", desc: "Scoring fundamentals (/10)" },
  { key: "qual", label: "Qual Analyst", desc: "Scoring competitive moat (/10)" },
  { key: "presenter", label: "Presenter", desc: "Averaging & ranking results" },
] as const;

const STEP_MS = 800;

type StageStatus = "waiting" | "running" | "done";

export function AnalysisProgress({ pending, error, onComplete, onError, onRetry, onCancel }: Props) {
  // -1 means "not started"; index = current running stage; length = all done.
  const [active, setActive] = useState(0);
  const [elapsed, setElapsed] = useState(0);
  const resolvedRef = useRef<AnalysisResult | null>(null);
  const erroredRef = useRef(false);

  // Elapsed timer
  useEffect(() => {
    const start = Date.now();
    const t = setInterval(() => setElapsed(Math.floor((Date.now() - start) / 100) / 10), 100);
    return () => clearInterval(t);
  }, []);

  // The real backend call
  useEffect(() => {
    let cancelled = false;
    pending
      .then((data) => {
        if (!cancelled) resolvedRef.current = data;
      })
      .catch((e: unknown) => {
        if (!cancelled) {
          erroredRef.current = true;
          onError(e instanceof Error ? e.message : "Analysis failed");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [pending, onError]);

  // Client-side staged animation. Advances every STEP_MS. Once it reaches the
  // last stage, it waits for the real response, then completes (or holds on the
  // last running stage until the fetch resolves if the fetch is slower).
  useEffect(() => {
    if (error) return; // stop animating on error
    const t = setInterval(() => {
      setActive((cur) => {
        if (erroredRef.current) return cur;
        // If we've animated through all but the last stage, only finish when the
        // backend has actually responded.
        if (cur >= STAGES.length - 1) {
          if (resolvedRef.current) {
            clearInterval(t);
            // jump all to done, then transition
            setTimeout(() => onComplete(resolvedRef.current!), 400);
            return STAGES.length;
          }
          return cur; // hold on last stage, spinner keeps running
        }
        return cur + 1;
      });
    }, STEP_MS);
    return () => clearInterval(t);
  }, [error, onComplete]);

  const statusOf = (i: number): StageStatus => {
    if (active > i) return "done";
    if (active === i) return "running";
    return "waiting";
  };

  if (error) {
    return (
      <div className="mx-auto flex min-h-screen max-w-xl flex-col items-center justify-center px-6 text-center">
        <div className="flex h-14 w-14 items-center justify-center rounded-full bg-[hsl(var(--danger)/0.15)]">
          <AlertTriangle className="h-7 w-7 text-[hsl(var(--danger))]" />
        </div>
        <h2 className="mt-5 text-xl font-bold">Analysis failed</h2>
        <p className="mt-2 text-sm text-muted-foreground">{error}</p>
        <div className="mt-6 flex gap-3">
          <Button variant="outline" onClick={onCancel}>
            Start over
          </Button>
          <Button onClick={onRetry}>
            <RotateCw className="h-4 w-4" /> Retry
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto flex min-h-screen max-w-xl flex-col justify-center px-6 py-10">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Running analysis</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Six agents are evaluating your matched stocks.
          </p>
        </div>
        <div className="rounded-md border border-border bg-card px-3 py-1.5 font-mono text-sm tabular-nums">
          {elapsed.toFixed(1)}s
        </div>
      </div>

      <div className="relative">
        {STAGES.map((stage, i) => {
          const status = statusOf(i);
          return (
            <div key={stage.key} className="relative flex gap-4 pb-6 last:pb-0">
              {/* connecting line */}
              {i < STAGES.length - 1 && (
                <div
                  className={cn(
                    "absolute left-[15px] top-8 h-[calc(100%-1rem)] w-px",
                    status === "done" ? "bg-primary" : "bg-border"
                  )}
                />
              )}
              {/* node */}
              <div
                className={cn(
                  "relative z-10 flex h-8 w-8 shrink-0 items-center justify-center rounded-full border-2 transition-colors",
                  status === "done" && "border-primary bg-primary text-primary-foreground",
                  status === "running" && "border-primary bg-card text-primary animate-pulse-ring",
                  status === "waiting" && "border-border bg-card text-muted-foreground"
                )}
              >
                {status === "done" ? (
                  <Check className="h-4 w-4" />
                ) : status === "running" ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <span className="text-xs font-semibold">{i + 1}</span>
                )}
              </div>
              {/* label */}
              <div className="flex flex-1 items-center justify-between pt-0.5">
                <div>
                  <p className={cn("font-medium", status === "waiting" && "text-muted-foreground")}>
                    {stage.label}
                  </p>
                  <p className="text-xs text-muted-foreground">{stage.desc}</p>
                </div>
                <StatusBadge status={status} />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function StatusBadge({ status }: { status: StageStatus }) {
  if (status === "done") return <Badge variant="success">done</Badge>;
  if (status === "running") return <Badge variant="warning">running</Badge>;
  return <Badge variant="secondary">waiting</Badge>;
}
