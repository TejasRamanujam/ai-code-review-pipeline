import type {
  Repository,
  PullRequest,
  PRDetail,
  DashboardStats,
  AnalyzerConfig,
} from "./types";

const BASE = "http://localhost:8000/api";

async function fetchJSON<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    throw new Error(`API Error: ${res.status} ${res.statusText}`);
  }
  return res.json();
}

export async function getRepos(): Promise<Repository[]> {
  return fetchJSON<Repository[]>(`${BASE}/repos`);
}

export async function createRepo(data: {
  owner: string;
  name: string;
  webhook_secret: string;
}): Promise<Repository> {
  return fetchJSON<Repository>(`${BASE}/repos`, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function getPRs(repoId: number): Promise<PullRequest[]> {
  return fetchJSON<PullRequest[]>(`${BASE}/repos/${repoId}/prs`);
}

export async function getPR(prId: number): Promise<PullRequest> {
  return fetchJSON<PullRequest>(`${BASE}/prs/${prId}`);
}

export async function getPRStatus(prId: number): Promise<{ status: string; risk_score: number }> {
  return fetchJSON(`${BASE}/prs/${prId}/status`);
}

export async function getPRResults(prId: number): Promise<PRDetail> {
  return fetchJSON<PRDetail>(`${BASE}/prs/${prId}/results`);
}

export async function triggerAnalysis(prId: number): Promise<{ status: string }> {
  return fetchJSON(`${BASE}/analyze?pr_id=${prId}`, { method: "POST" });
}

export async function getDashboard(): Promise<DashboardStats> {
  return fetchJSON<DashboardStats>(`${BASE}/dashboard`);
}

export async function getConfig(): Promise<AnalyzerConfig> {
  return fetchJSON<AnalyzerConfig>(`${BASE}/config`);
}

export async function updateConfig(config: Partial<AnalyzerConfig>): Promise<AnalyzerConfig> {
  return fetchJSON<AnalyzerConfig>(`${BASE}/config`, {
    method: "PUT",
    body: JSON.stringify({
      analyzers: {
        security: config.security,
        style: config.style,
        performance: config.performance,
      },
      severity_thresholds: config.severity_thresholds,
    }),
  });
}
