import React, { useEffect, useState } from "react";

const API_BASE = (import.meta as unknown as { env?: { VITE_API_BASE_URL?: string } }).env?.VITE_API_BASE_URL || "http://localhost:8000";

const PAGES = [
  "Executive Dashboard",
  "Banking AI Assistant",
  "Document Intelligence",
  "Fraud Analytics",
  "Agent Workflow Monitor",
  "Human Approval Center",
  "Model Inventory",
  "Model Validation",
  "Vendor Comparison",
  "Responsible AI",
  "Prompt Registry",
  "Audit Explorer",
  "Platform Observability",
  "Administration",
] as const;

type PageName = (typeof PAGES)[number];

interface DashboardData {
  modelsCount: number;
  auditChainValid: boolean;
  auditEventCount: number;
  totalCostUsd: number;
  fraudPrAuc: number;
}

export function App() {
  const [activePage, setActivePage] = useState<PageName>("Executive Dashboard");
  const [token, setToken] = useState<string>("");
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string>("");
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [chatQuery, setChatQuery] = useState<string>("What is required for KYC customer identity verification?");
  const [chatResult, setChatResult] = useState<string>("");

  useEffect(() => {
    async function authenticateAndLoad() {
      setLoading(true);
      setError("");
      try {
        const authRes = await fetch(`${API_BASE}/api/v1/auth/dev-token`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            subject: "portal-officer",
            tenant_id: "tenant-retail-bank",
            roles: ["platform_admin"],
          }),
        });
        if (!authRes.ok) throw new Error("Failed to authenticate with local API");
        const { access_token } = await authRes.json();
        setToken(access_token);

        const headers = { Authorization: `Bearer ${access_token}` };
        const [modelsRes, auditRes] = await Promise.all([
          fetch(`${API_BASE}/api/v1/models`, { headers }),
          fetch(`${API_BASE}/api/v1/audit/events`, { headers }),
        ]);
        if (modelsRes.ok && auditRes.ok) {
          const modelsJson = await modelsRes.json();
          const auditJson = await auditRes.json();
          setDashboard({
            modelsCount: modelsJson.models?.length ?? 0,
            auditChainValid: Boolean(auditJson.chain_valid),
            auditEventCount: auditJson.count ?? 0,
            totalCostUsd: modelsJson.gateway_cost_summary?.total_cost_usd ?? 0,
            fraudPrAuc: modelsJson.fraud_baseline_metrics?.pr_auc ?? 0,
          });
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Backend API unreachable");
      } finally {
        setLoading(false);
      }
    }
    authenticateAndLoad();
  }, []);

  async function runChatQuery() {
    if (!token) return;
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/v1/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ query: chatQuery }),
      });
      const data = await res.json();
      setChatResult(JSON.stringify(data, null, 2));
    } catch (err) {
      setChatResult(err instanceof Error ? err.message : "Query failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ display: "flex", minHeight: "100vh", fontFamily: "system-ui, -apple-system, sans-serif", background: "#f4f6f9", color: "#102a43" }}>
      <aside style={{ width: 260, background: "#0b1f3a", color: "#f0f4f8", padding: "20px 14px" }}>
        <div style={{ fontSize: 15, fontWeight: 700, marginBottom: 4 }}>Banking AI Control Plane</div>
        <div style={{ fontSize: 12, color: "#9fb3c8", marginBottom: 20 }}>Model Risk & Governance Portal</div>
        <nav aria-label="Primary Navigation" style={{ display: "flex", flexDirection: "column", gap: 4 }}>
          {PAGES.map((page) => (
            <button
              key={page}
              onClick={() => setActivePage(page)}
              style={{
                textAlign: "left",
                padding: "9px 12px",
                borderRadius: 6,
                border: "none",
                cursor: "pointer",
                fontSize: 13,
                background: activePage === page ? "#1d4ed8" : "transparent",
                color: activePage === page ? "#ffffff" : "#bcccdc",
              }}
            >
              {page}
            </button>
          ))}
        </nav>
      </aside>
      <main style={{ flex: 1, padding: 28 }}>
        <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
          <h1 style={{ margin: 0, fontSize: 22 }}>{activePage}</h1>
          <span style={{ fontSize: 12, padding: "4px 10px", background: "#d9e2ec", borderRadius: 999 }}>
            Synthetic Data Only · Backend-Driven Metrics
          </span>
        </header>

        {error && (
          <div role="alert" style={{ padding: 12, marginBottom: 16, background: "#fff5f5", border: "1px solid #feb2b2", borderRadius: 6, color: "#9b2c2c" }}>
            {error} — start FastAPI with <code>uvicorn apps.api.main:app --port 8000</code>
          </div>
        )}

        {activePage === "Banking AI Assistant" ? (
          <section style={{ background: "#fff", padding: 20, borderRadius: 8, border: "1px solid #d9e2ec" }}>
            <label htmlFor="chat-input" style={{ display: "block", fontWeight: 600, marginBottom: 8 }}>
              Ask a Governed Banking Policy Question
            </label>
            <div style={{ display: "flex", gap: 8, marginBottom: 16 }}>
              <input
                id="chat-input"
                value={chatQuery}
                onChange={(e) => setChatQuery(e.target.value)}
                style={{ flex: 1, padding: 10, borderRadius: 6, border: "1px solid #bcccdc" }}
              />
              <button
                onClick={runChatQuery}
                disabled={loading || !token}
                style={{ padding: "10px 16px", background: "#1d4ed8", color: "#fff", border: "none", borderRadius: 6, cursor: "pointer" }}
              >
                {loading ? "Running..." : "Query RAG"}
              </button>
            </div>
            {chatResult && (
              <pre style={{ background: "#f0f4f8", padding: 14, borderRadius: 6, overflowX: "auto", fontSize: 12 }}>
                {chatResult}
              </pre>
            )}
          </section>
        ) : (
          <section style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 16 }}>
            <div style={{ background: "#fff", padding: 18, borderRadius: 8, border: "1px solid #d9e2ec" }}>
              <div style={{ fontSize: 12, color: "#627d98" }}>Registered AI Models</div>
              <div style={{ fontSize: 26, fontWeight: 700, marginTop: 6 }}>{dashboard ? dashboard.modelsCount : "—"}</div>
            </div>
            <div style={{ background: "#fff", padding: 18, borderRadius: 8, border: "1px solid #d9e2ec" }}>
              <div style={{ fontSize: 12, color: "#627d98" }}>Fraud Test PR-AUC (Disjoint Split)</div>
              <div style={{ fontSize: 26, fontWeight: 700, marginTop: 6 }}>{dashboard ? dashboard.fraudPrAuc : "—"}</div>
            </div>
            <div style={{ background: "#fff", padding: 18, borderRadius: 8, border: "1px solid #d9e2ec" }}>
              <div style={{ fontSize: 12, color: "#627d98" }}>Audit Events / Chain Status</div>
              <div style={{ fontSize: 26, fontWeight: 700, marginTop: 6 }}>
                {dashboard ? `${dashboard.auditEventCount} (${dashboard.auditChainValid ? "Valid" : "Invalid"})` : "—"}
              </div>
            </div>
            <div style={{ background: "#fff", padding: 18, borderRadius: 8, border: "1px solid #d9e2ec" }}>
              <div style={{ fontSize: 12, color: "#627d98" }}>Gateway Cost (USD)</div>
              <div style={{ fontSize: 26, fontWeight: 700, marginTop: 6 }}>
                {dashboard ? `$${dashboard.totalCostUsd.toFixed(4)}` : "—"}
              </div>
            </div>
          </section>
        )}
      </main>
    </div>
  );
}

export default App;
