import { useMemo, useState } from "react";
import { ArrowLeft, ArrowRight, Check, History, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Slider } from "@/components/ui/slider";
import { cn } from "@/lib/utils";
import {
  BUDGET_STOPS,
  MARKET_OPTIONS,
  RISK_OPTIONS,
  SECTOR_OPTIONS,
  STYLE_OPTIONS,
  type InvestorProfile,
  type InvestorStyle,
  type Market,
  type RiskAppetite,
  type Sector,
} from "@/lib/types";

interface Props {
  onSubmit: (profile: InvestorProfile) => void;
  initial: InvestorProfile | null;
  onShowHistory: () => void;
}

const STEPS = ["Market", "Risk", "Budget", "Style", "Sectors"] as const;

export function ProfilingWizard({ onSubmit, initial, onShowHistory }: Props) {
  const [step, setStep] = useState(0);
  const [market, setMarket] = useState<Market | null>(initial?.market ?? null);
  const [risk, setRisk] = useState<RiskAppetite | null>(initial?.risk_appetite ?? null);
  const [budget, setBudget] = useState<number>(initial?.budget ?? 10000);
  const [style, setStyle] = useState<InvestorStyle | null>(initial?.style ?? null);
  const [sectors, setSectors] = useState<Sector[]>(
    initial && !initial.sectors.includes("any") ? initial.sectors : []
  );
  const [anySector, setAnySector] = useState<boolean>(initial?.sectors.includes("any") ?? false);

  const next = () => setStep((s) => Math.min(STEPS.length, s + 1));
  const back = () => setStep((s) => Math.max(0, s - 1));

  const toggleSector = (s: Sector) => {
    setAnySector(false);
    setSectors((prev) => (prev.includes(s) ? prev.filter((x) => x !== s) : [...prev, s]));
  };

  const toggleAny = () => {
    setAnySector((prev) => {
      const nextVal = !prev;
      if (nextVal) setSectors([]);
      return nextVal;
    });
  };

  const selectedSectors: Sector[] = anySector ? ["any"] : sectors;
  const sectorCount = anySector ? SECTOR_OPTIONS.length : sectors.length;

  const canSubmit = market && risk && style && budget > 0 && sectorCount > 0;

  const profile: InvestorProfile | null = useMemo(
    () =>
      market && risk && style
        ? { market, risk_appetite: risk, budget, style, sectors: selectedSectors }
        : null,
    [market, risk, style, budget, selectedSectors]
  );

  return (
    <div className="mx-auto flex min-h-screen max-w-4xl flex-col px-6 py-10">
      {/* Header */}
      <div className="mb-8 flex items-center gap-3">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary">
          <Sparkles className="h-5 w-5 text-primary-foreground" />
        </div>
        <div>
          <h1 className="text-lg font-bold tracking-tight">Stock Intelligence</h1>
          <p className="text-xs text-muted-foreground">Let's build your investor profile</p>
        </div>
        <Button variant="ghost" size="sm" className="ml-auto" onClick={onShowHistory}>
          <History className="h-4 w-4" /> Past analyses
        </Button>
      </div>

      {/* Stepper */}
      <div className="mb-10 flex items-center gap-2">
        {STEPS.map((label, i) => (
          <div key={label} className="flex flex-1 items-center gap-2">
            <div
              className={cn(
                "flex h-7 w-7 shrink-0 items-center justify-center rounded-full border text-xs font-semibold transition-colors",
                i < step && "border-primary bg-primary text-primary-foreground",
                i === step && "border-primary text-primary",
                i > step && "border-border text-muted-foreground"
              )}
            >
              {i < step ? <Check className="h-3.5 w-3.5" /> : i + 1}
            </div>
            <span
              className={cn(
                "hidden text-xs font-medium sm:inline",
                i === step ? "text-foreground" : "text-muted-foreground"
              )}
            >
              {label}
            </span>
            {i < STEPS.length - 1 && (
              <div className={cn("h-px flex-1", i < step ? "bg-primary" : "bg-border")} />
            )}
          </div>
        ))}
      </div>

      {/* Step body */}
      <div key={step} className="flex-1 animate-fade-in">
        {step === 0 && (
          <StepShell title="Which market are you investing in?" subtitle="This sets the exchanges and data sources.">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              {MARKET_OPTIONS.map((opt) => (
                <SelectableCard
                  key={opt.value}
                  selected={market === opt.value}
                  onClick={() => {
                    setMarket(opt.value);
                    next();
                  }}
                  className="h-40 flex-col justify-center text-center"
                >
                  <span className="text-5xl">{opt.emoji}</span>
                  <span className="mt-3 text-lg font-semibold">{opt.label}</span>
                  <span className="text-sm text-muted-foreground">{opt.sub}</span>
                </SelectableCard>
              ))}
            </div>
          </StepShell>
        )}

        {step === 1 && (
          <StepShell title="What's your risk appetite?" subtitle="Filters the universe by volatility and market cap.">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              {RISK_OPTIONS.map((opt) => (
                <SelectableCard
                  key={opt.value}
                  selected={risk === opt.value}
                  onClick={() => {
                    setRisk(opt.value);
                    next();
                  }}
                  className="h-44 flex-col"
                >
                  <span
                    className="mb-3 h-2.5 w-2.5 rounded-full"
                    style={{ backgroundColor: `hsl(var(--${opt.accent}))` }}
                  />
                  <span className="text-lg font-semibold">{opt.label}</span>
                  <span className="mt-1 text-sm text-muted-foreground">{opt.desc}</span>
                </SelectableCard>
              ))}
            </div>
          </StepShell>
        )}

        {step === 2 && (
          <StepShell title="How much are you investing?" subtitle="Used for position-sizing context only — not for trading.">
            <div className="rounded-lg border border-border bg-card p-8">
              <div className="mb-8 text-center">
                <div className="text-5xl font-bold tracking-tight">
                  ${budget.toLocaleString()}
                </div>
                <p className="mt-1 text-sm text-muted-foreground">Selected budget</p>
              </div>
              <Slider
                value={[Math.min(budget, 100000)]}
                min={1000}
                max={100000}
                step={1000}
                onValueChange={(v) => setBudget(v[0])}
                className="mb-6"
              />
              <div className="mb-6 flex flex-wrap gap-2">
                {BUDGET_STOPS.map((stop) => (
                  <button
                    key={stop}
                    onClick={() => setBudget(stop)}
                    className={cn(
                      "rounded-full border px-3 py-1 text-sm transition-colors",
                      budget === stop
                        ? "border-primary bg-primary/15 text-primary"
                        : "border-border text-muted-foreground hover:border-primary/50"
                    )}
                  >
                    ${stop.toLocaleString()}
                  </button>
                ))}
              </div>
              <label className="block text-sm">
                <span className="mb-1.5 block text-muted-foreground">Or enter a custom amount</span>
                <input
                  type="number"
                  min={1}
                  value={budget}
                  onChange={(e) => setBudget(Math.max(1, Number(e.target.value) || 0))}
                  className="h-10 w-full rounded-md border border-border bg-secondary px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                />
              </label>
            </div>
          </StepShell>
        )}

        {step === 3 && (
          <StepShell title="What's your investing style?" subtitle="Shapes which metrics the quant agent emphasizes.">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              {STYLE_OPTIONS.map((opt) => (
                <SelectableCard
                  key={opt.value}
                  selected={style === opt.value}
                  onClick={() => {
                    setStyle(opt.value);
                    next();
                  }}
                  className="flex-col py-5"
                >
                  <span className="text-base font-semibold">{opt.label}</span>
                  <span className="mt-1 text-sm text-muted-foreground">{opt.desc}</span>
                </SelectableCard>
              ))}
            </div>
          </StepShell>
        )}

        {step === 4 && (
          <StepShell
            title="Which sectors interest you?"
            subtitle={`Select one or more. ${sectorCount} selected.`}
          >
            <div className="flex flex-wrap gap-3">
              <Chip selected={anySector} onClick={toggleAny}>
                Any Sector
              </Chip>
              {SECTOR_OPTIONS.map((opt) => (
                <Chip key={opt.value} selected={!anySector && sectors.includes(opt.value)} onClick={() => toggleSector(opt.value)}>
                  {opt.label}
                </Chip>
              ))}
            </div>
          </StepShell>
        )}

        {/* Summary on the final step */}
        {step === 4 && profile && (
          <Card className="mt-6 p-5">
            <p className="mb-3 text-xs font-medium uppercase tracking-wide text-muted-foreground">
              Review your profile
            </p>
            <div className="flex flex-wrap gap-2">
              <Badge variant="secondary">{MARKET_OPTIONS.find((m) => m.value === market)?.label}</Badge>
              <Badge variant="secondary">{RISK_OPTIONS.find((r) => r.value === risk)?.label} risk</Badge>
              <Badge variant="secondary">${budget.toLocaleString()}</Badge>
              <Badge variant="secondary">{STYLE_OPTIONS.find((s) => s.value === style)?.label}</Badge>
              <Badge variant="secondary">
                {anySector
                  ? "All sectors"
                  : sectors.map((s) => SECTOR_OPTIONS.find((o) => o.value === s)?.label).join(", ")}
              </Badge>
            </div>
          </Card>
        )}
      </div>

      {/* Footer nav */}
      <div className="mt-10 flex items-center justify-between">
        <Button variant="ghost" onClick={back} disabled={step === 0} className={cn(step === 0 && "invisible")}>
          <ArrowLeft className="h-4 w-4" /> Back
        </Button>

        {step < STEPS.length - 1 ? (
          <Button onClick={next} disabled={!stepValid(step, { market, risk, budget, style })}>
            Next <ArrowRight className="h-4 w-4" />
          </Button>
        ) : (
          <Button size="lg" disabled={!canSubmit} onClick={() => profile && onSubmit(profile)}>
            <Sparkles className="h-4 w-4" /> Run Analysis
          </Button>
        )}
      </div>
    </div>
  );
}

function stepValid(
  step: number,
  s: { market: Market | null; risk: RiskAppetite | null; budget: number; style: InvestorStyle | null }
) {
  if (step === 0) return !!s.market;
  if (step === 1) return !!s.risk;
  if (step === 2) return s.budget > 0;
  if (step === 3) return !!s.style;
  return true;
}

function StepShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children: React.ReactNode;
}) {
  return (
    <div>
      <h2 className="text-2xl font-bold tracking-tight">{title}</h2>
      <p className="mb-6 mt-1 text-sm text-muted-foreground">{subtitle}</p>
      {children}
    </div>
  );
}

function SelectableCard({
  selected,
  onClick,
  className,
  children,
}: {
  selected: boolean;
  onClick: () => void;
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "flex items-start rounded-lg border bg-card p-5 text-left transition-all hover:border-primary/60",
        selected ? "border-primary ring-1 ring-primary" : "border-border",
        className
      )}
    >
      {children}
    </button>
  );
}

function Chip({
  selected,
  onClick,
  children,
}: {
  selected: boolean;
  onClick: () => void;
  children: React.ReactNode;
}) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "rounded-full border px-4 py-2 text-sm font-medium transition-colors",
        selected
          ? "border-primary bg-primary/15 text-primary"
          : "border-border text-muted-foreground hover:border-primary/50"
      )}
    >
      {children}
    </button>
  );
}
