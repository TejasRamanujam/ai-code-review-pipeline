import { useState } from "react";
import type { PullRequest, Issue } from "../types";
import { getPRResults } from "../api";
import DiffViewer from "./DiffViewer";

interface Props {
  prs: PullRequest[];
  onRefresh: () => void;
}

export default function PRTable({ prs, onRefresh }: Props) {
  const [selectedPR, setSelectedPR] = useState<PullRequest | null>(null);
  const [issues, setIssues] = useState<Issue[]>([]);
  const [diffText, setDiffText] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [filter, setFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [sortKey, setSortKey] = useState<string>("created_at");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("desc");

  const handleSort = (key: string) => {
    if (sortKey === key) {
      setSortDir(sortDir === "asc" ? "desc" : "asc");
    } else {
      setSortKey(key);
      setSortDir("desc");
    }
  };

  const filteredPRs = prs
    .filter((p) => {
      if (filter && !p.title.toLowerCase().includes(filter.toLowerCase()) &&
          !String(p.pr_number).includes(filter)) return false;
      if (statusFilter && p.status !== statusFilter) return false;
      return true;
    })
    .sort((a, b) => {
      const aVal = (a as any)[sortKey] ?? "";
      const bVal = (b as any)[sortKey] ?? "";
      if (aVal < bVal) return sortDir === "asc" ? -1 : 1;
      if (aVal > bVal) return sortDir === "asc" ? 1 : -1;
      return 0;
    });

  const handlePRClick = async (pr: PullRequest) => {
    setSelectedPR(pr);
    setLoading(true);
    try {
      const res = await getPRResults(pr.id);
      const allIssues = res.results.flatMap((r: any) => r.issues || []);
      setIssues(allIssues);
      setDiffText((res.pr as any)?.diff_text || "");
    } catch (e) {
      console.error(e);
    }
    setLoading(false);
  };

  const handleBack = () => {
    setSelectedPR(null);
    setIssues([]);
    setDiffText("");
  };

  if (selectedPR) {
    return (
      <div className="pr-detail">
        <div className="pr-detail-header">
          <div className="pr-detail-meta">
            <button className="pr-detail-back" onClick={handleBack}>
              &larr; Back
            </button>
            <div>
              <div className="pr-detail-title">
                #{selectedPR.pr_number} — {selectedPR.title}
              </div>
              <div style={{ fontSize: 12, color: "var(--text-secondary)", marginTop: 4 }}>
                Author: {selectedPR.author} &middot; Status: {selectedPR.status}
              </div>
            </div>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <span className={`status-badge status-${selectedPR.status}`}>{selectedPR.status}</span>
            <RiskBadge score={selectedPR.risk_score} />
          </div>
        </div>

        {loading ? (
          <div className="loading">Loading details...</div>
        ) : (
          <div className="issues-panel">
            <div className="issues-list">
              <div className="issues-list-title">
                Issues Found ({issues.length})
              </div>
              {issues.length === 0 && (
                <div style={{ color: "var(--text-secondary)", fontSize: 13, padding: 16 }}>
                  No issues detected
                </div>
              )}
              {issues.map((issue, idx) => (
                <div key={idx} className="issue-item">
                  <div
                    className="issue-sev-dot"
                    style={{ background: `var(--${issue.severity})` }}
                  />
                  <div className="issue-body">
                    <div className="issue-body-message">{issue.message}</div>
                    <div className="issue-body-meta">
                      {issue.file}:{issue.line} &middot; {issue.severity} &middot; {issue.category}
                    </div>
                    {issue.code_snippet && (
                      <div style={{
                        background: "var(--bg)",
                        padding: "4px 8px",
                        borderRadius: 4,
                        fontSize: 11,
                        fontFamily: "monospace",
                        marginTop: 4,
                        wordBreak: "break-all",
                        color: "var(--text-secondary)",
                      }}>
                        {issue.code_snippet}
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>

            <div className="issues-list">
              <div className="issues-list-title">Diff View</div>
              {diffText ? (
                <DiffViewer diffText={diffText} issues={issues} />
              ) : (
                <div style={{ color: "var(--text-secondary)", fontSize: 13, padding: 16 }}>
                  No diff data available
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="pr-table-container">
      <div className="pr-table-header">
        <span className="pr-table-title">Pull Requests ({filteredPRs.length})</span>
        <div className="pr-table-filters">
          <input
            placeholder="Filter..."
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          />
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All Status</option>
            <option value="pending">Pending</option>
            <option value="analyzing">Analyzing</option>
            <option value="completed">Completed</option>
            <option value="failed">Failed</option>
          </select>
          <button className="pr-detail-back" onClick={onRefresh}>
            Refresh
          </button>
        </div>
      </div>

      {filteredPRs.length === 0 ? (
        <div className="empty-state">
          <div className="empty-state-text">No pull requests found</div>
        </div>
      ) : (
        <table className="pr-table">
          <thead>
            <tr>
              <th onClick={() => handleSort("pr_number")}>PR # {sortKey === "pr_number" ? (sortDir === "asc" ? "▲" : "▼") : ""}</th>
              <th>Title</th>
              <th>Author</th>
              <th onClick={() => handleSort("risk_score")}>Risk {sortKey === "risk_score" ? (sortDir === "asc" ? "▲" : "▼") : ""}</th>
              <th>Status</th>
              <th onClick={() => handleSort("created_at")}>Date {sortKey === "created_at" ? (sortDir === "asc" ? "▲" : "▼") : ""}</th>
            </tr>
          </thead>
          <tbody>
            {filteredPRs.map((pr) => (
              <tr key={pr.id} onClick={() => handlePRClick(pr)}>
                <td style={{ fontWeight: 600 }}>#{pr.pr_number}</td>
                <td style={{ maxWidth: 300, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                  {pr.title}
                </td>
                <td style={{ color: "var(--text-secondary)" }}>{pr.author}</td>
                <td><RiskBadge score={pr.risk_score} /></td>
                <td>
                  <span className={`status-badge status-${pr.status}`}>{pr.status}</span>
                </td>
                <td style={{ color: "var(--text-secondary)", fontSize: 12 }}>
                  {pr.created_at ? new Date(pr.created_at).toLocaleDateString() : "-"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

function RiskBadge({ score }: { score: number }) {
  const level = score > 0.7 ? "high" : score > 0.3 ? "medium" : "low";
  return (
    <span className={`risk-badge risk-${level}`}>
      {(score * 100).toFixed(0)}%
    </span>
  );
}
