import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  BarChart, Bar, PieChart, Pie, Cell, Legend,
} from "recharts";
import type { DashboardStats } from "../types";

const COLORS = ["#7c5cfc", "#22c55e", "#f59e0b", "#ef4444", "#3b82f6"];
const SEV_COLORS: Record<string, string> = {
  critical: "#dc2626",
  high: "#f97316",
  medium: "#eab308",
  low: "#22c55e",
};

interface Props {
  stats: DashboardStats;
}

export default function Dashboard({ stats }: Props) {
  const pieData = Object.entries(stats.issues_by_category)
    .filter(([, v]) => v > 0)
    .map(([name, value]) => ({ name, value }));

  const sevPieData = Object.entries(stats.issues_by_severity)
    .filter(([, v]) => v > 0)
    .map(([name, value]) => ({ name, value }));

  return (
    <div className="dashboard">
      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Total PRs Reviewed</div>
          <div className="kpi-value kpi-accent">{stats.total_prs}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Average Risk Score</div>
          <div className="kpi-value" style={{
            color: stats.avg_risk_score > 0.7 ? "var(--danger)" :
                   stats.avg_risk_score > 0.3 ? "var(--warning)" : "var(--success)"
          }}>
            {(stats.avg_risk_score * 100).toFixed(1)}%
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Total Issues Found</div>
          <div className="kpi-value kpi-danger">{stats.total_issues}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Completed / Failed / Pending</div>
          <div className="kpi-value" style={{ fontSize: 22 }}>
            <span style={{ color: "var(--success)" }}>{stats.completed_prs}</span>
            <span style={{ color: "var(--text-secondary)" }}> / </span>
            <span style={{ color: "var(--danger)" }}>{stats.failed_prs}</span>
            <span style={{ color: "var(--text-secondary)" }}> / </span>
            <span style={{ color: "var(--info)" }}>{stats.pending_prs}</span>
          </div>
        </div>
      </div>

      <div className="charts-grid">
        {stats.risk_trend.length > 0 && (
          <div className="chart-card">
            <div className="chart-title">Risk Score Trend</div>
            <ResponsiveContainer width="100%" height={250}>
              <LineChart data={stats.risk_trend}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                <XAxis dataKey="date" tick={{ fill: "var(--text-secondary)", fontSize: 11 }} />
                <YAxis domain={[0, 1]} tick={{ fill: "var(--text-secondary)", fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    background: "var(--surface)",
                    border: "1px solid var(--border)",
                    borderRadius: 8,
                    color: "var(--text)",
                  }}
                />
                <Line type="monotone" dataKey="risk_score" stroke="var(--accent)" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        )}

        {pieData.length > 0 && (
          <div className="chart-card">
            <div className="chart-title">Issues by Category</div>
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie
                  data={pieData}
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={90}
                  paddingAngle={3}
                  dataKey="value"
                >
                  {pieData.map((_, idx) => (
                    <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    background: "var(--surface)",
                    border: "1px solid var(--border)",
                    borderRadius: 8,
                    color: "var(--text)",
                  }}
                />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        )}

        {sevPieData.length > 0 && (
          <div className="chart-card">
            <div className="chart-title">Issues by Severity</div>
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie
                  data={sevPieData}
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={90}
                  paddingAngle={3}
                  dataKey="value"
                >
                  {sevPieData.map((entry) => (
                    <Cell key={entry.name} fill={SEV_COLORS[entry.name] || COLORS[0]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    background: "var(--surface)",
                    border: "1px solid var(--border)",
                    borderRadius: 8,
                    color: "var(--text)",
                  }}
                />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        )}

        {stats.pr_volume.length > 0 && (
          <div className="chart-card">
            <div className="chart-title">PR Review Volume (by Day)</div>
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={stats.pr_volume}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                <XAxis dataKey="date" tick={{ fill: "var(--text-secondary)", fontSize: 11 }} />
                <YAxis tick={{ fill: "var(--text-secondary)", fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    background: "var(--surface)",
                    border: "1px solid var(--border)",
                    borderRadius: 8,
                    color: "var(--text)",
                  }}
                />
                <Bar dataKey="count" fill="var(--accent)" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </div>
  );
}
