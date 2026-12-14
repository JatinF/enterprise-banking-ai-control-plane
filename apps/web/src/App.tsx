import React, { useState } from "react";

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

export function App() {
  const [activePage, setActivePage] = useState<PageName>("Executive Dashboard");

  return (
    <div style={{ display: "flex", minHeight: "100vh", fontFamily: "system-ui, -apple-system, sans-serif", background: "#f4f6f9", color: "#102a43" }}>
      <aside style={{ width: 260, background: "#0b1f3a", color: "#f0f4f8", padding: "20px 14px" }}>
        <div style={{ fontSize: 15, fontWeight: 700, marginBottom: 4 }}>Azure Banking AI</div>
        <div style={{ fontSize: 12, color: "#9fb3c8", marginBottom: 20 }}>Model Risk & Governance Portal</div>
        <nav style={{ display: "flex", flexDirection: "column", gap: 4 }}>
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
            Synthetic Data Only · Governed Local/Azure Profile
          </span>
        </header>
        <section style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 16 }}>
          <div style={{ background: "#fff", padding: 18, borderRadius: 8, border: "1px solid #d9e2ec" }}>
            <div style={{ fontSize: 12, color: "#627d98" }}>Registered AI Models</div>
            <div style={{ fontSize: 26, fontWeight: 700, marginTop: 6 }}>2</div>
            <div style={{ fontSize: 12, color: "#2f855a", marginTop: 4 }}>100% Risk-Classified</div>
          </div>
          <div style={{ background: "#fff", padding: 18, borderRadius: 8, border: "1px solid #d9e2ec" }}>
            <div style={{ fontSize: 12, color: "#627d98" }}>Policy RAG Groundedness</div>
            <div style={{ fontSize: 26, fontWeight: 700, marginTop: 6 }}>94.0%</div>
            <div style={{ fontSize: 12, color: "#2f855a", marginTop: 4 }}>Abstention Gate Active</div>
          </div>
          <div style={{ background: "#fff", padding: 18, borderRadius: 8, border: "1px solid #d9e2ec" }}>
            <div style={{ fontSize: 12, color: "#627d98" }}>Unauthorized MCP Executions</div>
            <div style={{ fontSize: 26, fontWeight: 700, marginTop: 6 }}>0</div>
            <div style={{ fontSize: 12, color: "#2f855a", marginTop: 4 }}>RBAC + HITL Enforced</div>
          </div>
          <div style={{ background: "#fff", padding: 18, borderRadius: 8, border: "1px solid #d9e2ec" }}>
            <div style={{ fontSize: 12, color: "#627d98" }}>Audit Log Integrity</div>
            <div style={{ fontSize: 26, fontWeight: 700, marginTop: 6 }}>Verified</div>
            <div style={{ fontSize: 12, color: "#486581", marginTop: 4 }}>SHA-256 Hash Chain</div>
          </div>
        </section>
      </main>
    </div>
  );
}

export default App;
