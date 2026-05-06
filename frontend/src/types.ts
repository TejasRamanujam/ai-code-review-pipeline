export interface Repository {
  id: number;
  owner: string;
  name: string;
  webhook_secret?: string;
  created_at: string;
}

export interface PullRequest {
  id: number;
  repo_id: number;
  pr_number: number;
  title: string;
  status: string;
  risk_score: number;
  author: string;
  created_at: string;
  updated_at: string;
  diff_text?: string;
}

export interface Issue {
  severity: "critical" | "high" | "medium" | "low";
  file: string;
  line: number;
  message: string;
  category: "security" | "style" | "performance";
  code_snippet?: string;
}

export interface ReviewResult {
  id: number;
  pr_id: number;
  issues: Issue[];
  created_at: string;
}

export interface PRDetail {
  pr: PullRequest;
  results: ReviewResult[];
}

export interface DashboardStats {
  total_prs: number;
  completed_prs: number;
  failed_prs: number;
  pending_prs: number;
  avg_risk_score: number;
  total_issues: number;
  risk_trend: { date: string; risk_score: number; pr_id: number }[];
  issues_by_category: Record<string, number>;
  issues_by_severity: Record<string, number>;
  pr_volume: { date: string; count: number }[];
}

export interface AnalyzerConfig {
  security: boolean;
  style: boolean;
  performance: boolean;
  severity_thresholds: {
    critical: boolean;
    high: boolean;
    medium: boolean;
    low: boolean;
  };
}
