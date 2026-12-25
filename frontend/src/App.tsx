import { useCallback, useState } from "react";
import { ProfilingWizard } from "@/views/ProfilingWizard";
import { AnalysisProgress } from "@/views/AnalysisProgress";
import { ResultsDashboard } from "@/views/ResultsDashboard";
import { PastAnalyses } from "@/views/PastAnalyses";
import { runAnalysis } from "@/lib/api";
import type { AnalysisResult, InvestorProfile } from "@/lib/types";

type View = "profiling" | "progress" | "results" | "history";

export default function App() {
  const [view, setView] = useState<View>("profiling");
  const [profile, setProfile] = useState<InvestorProfile | null>(null);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Kicks off the backend call. The progress view animates client-side and
  // calls onComplete once both the timed stages AND the fetch have finished.
  const [pending, setPending] = useState<Promise<AnalysisResult> | null>(null);

  const start = useCallback((p: InvestorProfile) => {
    setProfile(p);
    setError(null);
    setResult(null);
    setPending(runAnalysis(p));
    setView("progress");
  }, []);

  const handleComplete = useCallback((data: AnalysisResult) => {
    setResult(data);
    setView("results");
  }, []);

  const handleError = useCallback((message: string) => {
    setError(message);
  }, []);

  const reset = useCallback(() => {
    setView("profiling");
    setResult(null);
    setError(null);
    setPending(null);
  }, []);

  const showHistory = useCallback(() => setView("history"), []);

  const retry = useCallback(() => {
    if (profile) start(profile);
  }, [profile, start]);

  return (
    <div className="min-h-screen bg-background text-foreground">
      {view === "profiling" && (
        <ProfilingWizard onSubmit={start} initial={profile} onShowHistory={showHistory} />
      )}
      {view === "progress" && pending && (
        <AnalysisProgress
          pending={pending}
          error={error}
          onComplete={handleComplete}
          onError={handleError}
          onRetry={retry}
          onCancel={reset}
        />
      )}
      {view === "results" && result && (
        <ResultsDashboard result={result} onNewAnalysis={reset} onShowHistory={showHistory} />
      )}
      {view === "history" && <PastAnalyses onOpen={handleComplete} onNewAnalysis={reset} />}
    </div>
  );
}
