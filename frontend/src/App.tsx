import { useState, useEffect, useCallback } from "react";
import { getRepos, createRepo, getPRs, getDashboard } from "./api";
import type { Repository, PullRequest } from "./types";
import Dashboard from "./components/Dashboard";
import PRTable from "./components/PRTable";
import RuleEditor from "./components/RuleEditor";
import "./App.css";

type Tab = "dashboard" | "repos" | "settings";

function App() {
  const [activeTab, setActiveTab] = useState<Tab>("dashboard");
  const [repos, setRepos] = useState<Repository[]>([]);
  const [selectedRepo, setSelectedRepo] = useState<Repository | null>(null);
  const [prs, setPRs] = useState<PullRequest[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [showAddRepo, setShowAddRepo] = useState(false);
  const [repoOwner, setRepoOwner] = useState("");
  const [repoName, setRepoName] = useState("");
  const [repoSecret, setRepoSecret] = useState("");

  const loadRepos = useCallback(async () => {
    try {
      const data = await getRepos();
      setRepos(data);
    } catch (e) {
      console.error(e);
    }
  }, []);

  const loadPRs = useCallback(async (repo: Repository) => {
    try {
      setLoading(true);
      const data = await getPRs(repo.id);
      setPRs(data);
    } catch (e) {
      setError("Failed to load pull requests");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadRepos();
  }, [loadRepos]);

  const handleRepoClick = (repo: Repository) => {
    setSelectedRepo(repo);
    loadPRs(repo);
    setActiveTab("repos");
  };

  const handleAddRepo = async () => {
    if (!repoOwner || !repoName || !repoSecret) return;
    try {
      await createRepo({
        owner: repoOwner,
        name: repoName,
        webhook_secret: repoSecret,
      });
      setShowAddRepo(false);
      setRepoOwner("");
      setRepoName("");
      setRepoSecret("");
      loadRepos();
    } catch (e) {
      setError("Failed to create repository");
    }
  };

  const handleBackToRepos = () => {
    setSelectedRepo(null);
    setPRs([]);
  };

  return (
    <div className="app">
      <nav className="nav">
        <span className="nav-logo">AI Code Review</span>
        <div className="nav-tabs">
          {(["dashboard", "repos", "settings"] as Tab[]).map((tab) => (
            <button
              key={tab}
              className={`nav-tab ${activeTab === tab ? "active" : ""}`}
              onClick={() => setActiveTab(tab)}
            >
              {tab.charAt(0).toUpperCase() + tab.slice(1)}
            </button>
          ))}
        </div>
      </nav>

      <main className="main-content">
        {error && (
          <div className="error-message" onClick={() => setError(null)}>
            {error}
          </div>
        )}

        {activeTab === "dashboard" && <DashboardView />}

        {activeTab === "repos" && !selectedRepo && (
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
              <h2 style={{ fontSize: 18, fontWeight: 600 }}>Repositories</h2>
              <button
                className="save-btn"
                style={{ width: "auto", marginTop: 0, padding: "8px 16px" }}
                onClick={() => setShowAddRepo(!showAddRepo)}
              >
                {showAddRepo ? "Cancel" : "Add Repository"}
              </button>
            </div>

            {showAddRepo && (
              <div className="repo-form">
                <div className="form-group">
                  <label>Owner</label>
                  <input
                    value={repoOwner}
                    onChange={(e) => setRepoOwner(e.target.value)}
                    placeholder="e.g. facebook"
                  />
                </div>
                <div className="form-group">
                  <label>Name</label>
                  <input
                    value={repoName}
                    onChange={(e) => setRepoName(e.target.value)}
                    placeholder="e.g. react"
                  />
                </div>
                <div className="form-group">
                  <label>Webhook Secret</label>
                  <input
                    value={repoSecret}
                    onChange={(e) => setRepoSecret(e.target.value)}
                    placeholder="your-webhook-secret"
                  />
                </div>
                <button className="save-btn" onClick={handleAddRepo}>
                  Save Repository
                </button>
              </div>
            )}

            <div className="repo-list">
              {repos.map((repo) => (
                <div key={repo.id} className="repo-item" onClick={() => handleRepoClick(repo)}>
                  <div>
                    <div className="repo-item-name">
                      {repo.owner}/{repo.name}
                    </div>
                  </div>
                  <div className="repo-item-meta">
                    ID: {repo.id}
                  </div>
                </div>
              ))}
              {repos.length === 0 && !showAddRepo && (
                <div className="empty-state">
                  <div className="empty-state-icon">&#128194;</div>
                  <div className="empty-state-text">No repositories yet</div>
                  <div style={{ fontSize: 13 }}>Add a repository to get started</div>
                </div>
              )}
            </div>
          </div>
        )}

        {activeTab === "repos" && selectedRepo && (
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
              <button className="pr-detail-back" onClick={handleBackToRepos}>
                &larr; Back to Repositories
              </button>
              <h2 style={{ fontSize: 18, fontWeight: 600 }}>
                {selectedRepo.owner}/{selectedRepo.name} — Pull Requests
              </h2>
            </div>
            {loading ? (
              <div className="loading">Loading PRs...</div>
            ) : (
              <PRTable prs={prs} onRefresh={() => loadPRs(selectedRepo)} />
            )}
          </div>
        )}

        {activeTab === "settings" && <RuleEditor />}
      </main>
    </div>
  );
}

function DashboardView() {
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getDashboard().then((d) => {
      setStats(d);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  if (loading) return <div className="loading">Loading dashboard...</div>;
  if (!stats) return <div className="empty-state"><div className="empty-state-text">No data available</div></div>;

  return <Dashboard stats={stats} />;
}

export default App;
