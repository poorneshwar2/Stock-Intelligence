// Score color-coding shared across results cards and the drill-down modal.
// green for 7+, yellow for 4-6, red below 4.

export type ScoreTone = "success" | "warning" | "danger";

export function scoreTone(score: number): ScoreTone {
  if (score >= 7) return "success";
  if (score >= 4) return "warning";
  return "danger";
}

export function scoreColorVar(score: number): string {
  return `hsl(var(--${scoreTone(score)}))`;
}

// Fragility is inverse to "good": high fragility (easily-broken thesis) = danger.
export function fragilityTone(fragility: number): ScoreTone {
  if (fragility >= 7) return "danger";
  if (fragility >= 4) return "warning";
  return "success";
}

export function formatNum(v: number | null | undefined, digits = 2): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return Number(v).toLocaleString(undefined, { maximumFractionDigits: digits });
}

export function formatPct(v: number | null | undefined): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return `${(v * 100).toFixed(1)}%`;
}
