import { useState, useEffect } from "react";
import { getConfig, updateConfig } from "../api";
import type { AnalyzerConfig } from "../types";

export default function RuleEditor() {
  const [config, setConfig] = useState<AnalyzerConfig>({
    security: true,
    style: true,
    performance: true,
    severity_thresholds: {
      critical: true,
      high: true,
      medium: true,
      low: true,
    },
  });
  const [saved, setSaved] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getConfig()
      .then((c) => setConfig(c))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const handleToggle = (key: keyof AnalyzerConfig) => {
    if (key === "severity_thresholds") return;
    setConfig((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const handleSevToggle = (sev: string) => {
    setConfig((prev) => ({
      ...prev,
      severity_thresholds: {
        ...prev.severity_thresholds,
        [sev]: !prev.severity_thresholds[sev as keyof typeof prev.severity_thresholds],
      },
    }));
  };

  const handleSave = async () => {
    try {
      await updateConfig(config);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch (e) {
      console.error(e);
    }
  };

  if (loading) {
    return <div className="loading">Loading configuration...</div>;
  }

  return (
    <div className="rule-editor">
      <h2>Analyzer Configuration</h2>

      <div className="rule-group">
        <div className="rule-group-title">Enabled Analyzers</div>

        <div className="rule-row">
          <div>
            <div className="rule-label">Security Scanner</div>
            <div className="rule-description">SQL injection, XSS, credential leaks, command injection</div>
          </div>
          <button
            className={`toggle-switch ${config.security ? "active" : ""}`}
            onClick={() => handleToggle("security")}
          />
        </div>

        <div className="rule-row">
          <div>
            <div className="rule-label">Style Checker</div>
            <div className="rule-description">Line length, indentation, TODOs, missing type hints</div>
          </div>
          <button
            className={`toggle-switch ${config.style ? "active" : ""}`}
            onClick={() => handleToggle("style")}
          />
        </div>

        <div className="rule-row">
          <div>
            <div className="rule-label">Performance Analyzer</div>
            <div className="rule-description">Nested loops, N+1 queries, memory issues</div>
          </div>
          <button
            className={`toggle-switch ${config.performance ? "active" : ""}`}
            onClick={() => handleToggle("performance")}
          />
        </div>
      </div>

      <div className="rule-group">
        <div className="rule-group-title">Severity Thresholds</div>

        {(["critical", "high", "medium", "low"] as const).map((sev) => (
          <div className="rule-row" key={sev}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <div
                style={{
                  width: 12,
                  height: 12,
                  borderRadius: "50%",
                  background: `var(--${sev})`,
                }}
              />
              <div className="rule-label" style={{ textTransform: "capitalize" }}>{sev}</div>
            </div>
            <button
              className={`toggle-switch ${config.severity_thresholds[sev] ? "active" : ""}`}
              onClick={() => handleSevToggle(sev)}
            />
          </div>
        ))}
      </div>

      <button className="save-btn" onClick={handleSave}>
        {saved ? "Saved!" : "Save Configuration"}
      </button>
    </div>
  );
}
