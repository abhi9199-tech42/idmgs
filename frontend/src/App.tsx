import { useState } from "react";

type Tab = "apps" | "health" | "approve" | "ask";

interface RegisteredApp {
  app_id: string;
  name: string;
  engine: string;
  api_key: string;
  status: string;
}

const QUALITY_DIMENSIONS = [
  { name: "Completeness", score: "97.2%", detail: "28 missing emails", status: "ok" },
  { name: "Uniqueness", score: "60.9%", detail: "261 duplicate groups", status: "warn" },
  { name: "Consistency", score: "97.9%", detail: "21 orphaned FKs", status: "ok" },
  { name: "Freshness", score: "99.1%", detail: "Updated 2m ago", status: "ok" },
];

export default function App() {
  const [tab, setTab] = useState<Tab>("apps");
  const [appName, setAppName] = useState("my_company_db");
  const [dbUri, setDbUri] = useState("postgresql://user:pass@localhost:5432/company");
  const [apps, setApps] = useState<RegisteredApp[]>([]);
  const [approvalStatus, setApprovalStatus] = useState<"pending" | "approved" | "rejected">("pending");
  const [nlQuery, setNlQuery] = useState("Find duplicate customer emails");
  const [agentReply, setAgentReply] = useState("Ready — ask a question about your database.");

  async function handleAddApp() {
    try {
      const res = await fetch("/api/apps", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: appName, engine: "postgresql", connection_uri: dbUri }),
      });
      if (res.ok) {
        const data = await res.json();
        setApps((prev) => [data, ...prev]);
        return;
      }
    } catch {
      // Offline fallback
    }
    setApps((prev) => [
      {
        app_id: `APP-00${prev.length + 1}`,
        name: appName,
        engine: "postgresql",
        api_key: `idmgs_local_${Math.random().toString(36).slice(2, 12)}`,
        status: "active",
      },
      ...prev,
    ]);
  }

  async function handleApproval(approved: boolean) {
    try {
      const res = await fetch("/api/executions/DEC-5001/approve", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Actor-Id": "admin_01", "X-Actor-Role": "admin" },
        body: JSON.stringify({ approved }),
      });
      if (res.ok) {
        const data = await res.json();
        setApprovalStatus(data.approval_status);
        return;
      }
    } catch {
      // Offline fallback
    }
    setApprovalStatus(approved ? "approved" : "rejected");
  }

  async function handleAsk() {
    try {
      const res = await fetch("/api/agent/query", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Actor-Id": "user_1", "X-Actor-Role": "viewer" },
        body: JSON.stringify({
          user_request: nlQuery,
          generated_sql: "SELECT email, COUNT(*) FROM customers GROUP BY email HAVING COUNT(*) > 1",
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setAgentReply(data.explanation);
        return;
      }
    } catch {
      // Offline fallback
    }
    setAgentReply("Read-only SELECT on customers is safe to execute.");
  }

  return (
    <div className="layout">
      <header className="header">
        <div>
          <h1 style={{ margin: 0, fontSize: 24 }}>IDMGS</h1>
          <p style={{ margin: "4px 0 0", color: "var(--muted)", fontSize: 14 }}>
            Connect your database, monitor health, and fix issues safely
          </p>
        </div>
        <span className="badge ok">Local Mode</span>
      </header>

      <nav className="tabs">
        <button className={`tab ${tab === "apps" ? "active" : ""}`} onClick={() => setTab("apps")}>
          1. Connect Database
        </button>
        <button className={`tab ${tab === "health" ? "active" : ""}`} onClick={() => setTab("health")}>
          2. Data Health
        </button>
        <button className={`tab ${tab === "approve" ? "active" : ""}`} onClick={() => setTab("approve")}>
          3. Fix &amp; Approve
        </button>
        <button className={`tab ${tab === "ask" ? "active" : ""}`} onClick={() => setTab("ask")}>
          4. Ask AI
        </button>
      </nav>

      {tab === "apps" && (
        <section className="card">
          <h3 style={{ marginTop: 0 }}>Add a Database</h3>
          <div style={{ display: "grid", gap: 10, maxWidth: 520 }}>
            <input
              className="nl-input"
              value={appName}
              onChange={(e) => setAppName(e.target.value)}
              placeholder="App / Database Name"
            />
            <input
              className="nl-input"
              value={dbUri}
              onChange={(e) => setDbUri(e.target.value)}
              placeholder="postgresql://user:pass@localhost:5432/db"
            />
            <div>
              <button className="btn approve" onClick={handleAddApp}>
                Connect &amp; Generate API Key
              </button>
            </div>
          </div>

          {apps.length > 0 && (
            <div style={{ marginTop: 18, display: "grid", gap: 8 }}>
              {apps.map((a) => (
                <div key={a.app_id} className="code">
                  <strong>{a.name}</strong> ({a.app_id}) &mdash; API Key: <code>{a.api_key}</code>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {tab === "health" && (
        <section className="grid">
          {QUALITY_DIMENSIONS.map((d) => (
            <div key={d.name} className="card">
              <div style={{ color: "var(--muted)", fontSize: 13 }}>{d.name}</div>
              <div className="metric">{d.score}</div>
              <div style={{ color: "var(--muted)", fontSize: 12, margin: "4px 0 8px" }}>{d.detail}</div>
              <span className={`badge ${d.status}`}>{d.status === "ok" ? "Healthy" : "Needs Fix"}</span>
            </div>
          ))}
        </section>
      )}

      {tab === "approve" && (
        <section className="card">
          <h3 style={{ marginTop: 0 }}>Pending Fix: Remove 21 Orphaned Orders</h3>
          <pre className="code">DELETE FROM orders WHERE customer_id NOT IN (SELECT id FROM customers);</pre>
          <div style={{ marginTop: 12 }}>
            Status:{" "}
            <span className={`badge ${approvalStatus === "approved" ? "ok" : approvalStatus === "rejected" ? "danger" : "warn"}`}>
              {approvalStatus.toUpperCase()}
            </span>
          </div>
          {approvalStatus === "pending" && (
            <div style={{ marginTop: 14 }}>
              <button className="btn approve" onClick={() => handleApproval(true)}>
                Approve &amp; Fix
              </button>
              <button className="btn reject" onClick={() => handleApproval(false)}>
                Reject
              </button>
            </div>
          )}
        </section>
      )}

      {tab === "ask" && (
        <section className="card">
          <h3 style={{ marginTop: 0 }}>Ask Your Database</h3>
          <div style={{ display: "flex", gap: 8 }}>
            <input
              className="nl-input"
              value={nlQuery}
              onChange={(e) => setNlQuery(e.target.value)}
              placeholder="Ask anything about your data..."
            />
            <button className="btn approve" onClick={handleAsk}>
              Ask
            </button>
          </div>
          <p style={{ marginTop: 12, color: "var(--muted)" }}>{agentReply}</p>
        </section>
      )}
    </div>
  );
}
