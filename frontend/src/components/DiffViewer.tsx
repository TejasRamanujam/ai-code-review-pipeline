import { useState } from "react";
import type { Issue } from "../types";

interface Props {
  diffText: string;
  issues: Issue[];
}

export default function DiffViewer({ diffText, issues }: Props) {
  const [expandedIssue, setExpandedIssue] = useState<number | null>(null);

  const lines = diffText.split("\n");

  const issuesByLine = new Map<number, Issue[]>();
  for (const issue of issues) {
    const existing = issuesByLine.get(issue.line) || [];
    existing.push(issue);
    issuesByLine.set(issue.line, existing);
  }

  return (
    <div className="diff-viewer">
      {lines.map((line, idx) => {
        const lineNum = idx + 1;
        const lineIssues = issuesByLine.get(lineNum) || [];
        let className = "diff-line";
        if (line.startsWith("@@")) className += " diff-line-hunk";
        else if (line.startsWith("+")) className += " diff-line-add";
        else if (line.startsWith("-")) className += " diff-line-remove";

        return (
          <div key={idx} className={className}>
            {lineIssues.length > 0 && (
              <span
                className={`issue-marker issue-marker-sev-${lineIssues[0].severity}`}
                onClick={() =>
                  setExpandedIssue(expandedIssue === lineNum ? null : lineNum)
                }
                title={`${lineIssues.length} issue(s)`}
              >
                !
              </span>
            )}
            {lineIssues.length === 0 && (
              <span style={{ width: 26, display: "inline-block", flexShrink: 0 }} />
            )}
            <span className="diff-line-content">{line}</span>

            {expandedIssue === lineNum &&
              lineIssues.map((issue, i) => (
                <div key={i} className="issue-detail-popup">
                  <span className={`issue-detail-severity`} style={{
                    background: `var(--${issue.severity})`,
                    color: issue.severity === "medium" ? "#000" : "#fff",
                  }}>
                    {issue.severity}
                  </span>
                  <span className="issue-detail-file">{issue.file}</span>
                  <div style={{ marginTop: 6, fontWeight: 500 }}>{issue.message}</div>
                  <div style={{ marginTop: 2, fontSize: 11, color: "var(--text-secondary)" }}>
                    Category: {issue.category}
                  </div>
                </div>
              ))}
          </div>
        );
      })}
    </div>
  );
}
