import type { AnalysisResult, InvestorProfile } from "./types";

const API_BASE = "http://localhost:8000";

/** POST the profile to the FastAPI backend and return the ranked analysis. */
export async function runAnalysis(profile: InvestorProfile): Promise<AnalysisResult> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(profile),
    });
  } catch (e) {
    throw new Error(
      "Could not reach the backend at " +
        API_BASE +
        ". Is the FastAPI server running on port 8000?"
    );
  }

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* ignore parse error */
    }
    throw new Error(detail);
  }

  return (await res.json()) as AnalysisResult;
}
