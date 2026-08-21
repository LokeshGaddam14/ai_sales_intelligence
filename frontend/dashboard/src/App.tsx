import { useState } from "react";
import Analytics from "./components/Analytics";
import Leads from "./components/Leads";
import Campaigns from "./components/Campaigns";
import RunPipeline from "./components/RunPipeline";
import { BarChart3, Users, Mail, Play, Sparkles, CheckCircle2 } from "lucide-react";

type Tab = "analytics" | "leads" | "campaigns" | "run";

export default function App() {
  const [activeTab, setActiveTab] = useState<Tab>("analytics");

  const tabs: { id: Tab; label: string; icon: any }[] = [
    { id: "analytics", label: "Analytics", icon: BarChart3 },
    { id: "leads", label: "Leads", icon: Users },
    { id: "campaigns", label: "Campaigns", icon: Mail },
    { id: "run", label: "Run Pipeline", icon: Play },
  ];

  return (
    <div style={{ minHeight: "100vh", backgroundColor: "#fafafa", color: "#000000" }}>
      {/* Vercel Light Top Navigation Bar */}
      <header
        style={{
          borderBottom: "1px solid #eaeaea",
          backgroundColor: "#ffffff",
          position: "sticky",
          top: 0,
          zIndex: 50,
        }}
      >
        <div
          style={{
            maxWidth: 1240,
            margin: "0 auto",
            padding: "0 24px",
            height: 64,
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          {/* Logo & Title */}
          <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
            <div
              style={{
                width: 32,
                height: 32,
                borderRadius: 8,
                backgroundColor: "#000000",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                color: "#ffffff",
              }}
            >
              <svg width="16" height="16" viewBox="0 0 76 65" fill="#ffffff">
                <path d="M37.5274 0L75.0548 65H0L37.5274 0Z" />
              </svg>
            </div>
            <div>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span style={{ fontSize: 15, fontWeight: 600, letterSpacing: "-0.02em", color: "#000000" }}>
                  SalesIntelligence
                </span>
                <span
                  style={{
                    fontSize: 11,
                    padding: "2px 8px",
                    borderRadius: 12,
                    backgroundColor: "#f0fdf4",
                    color: "#166534",
                    border: "1px solid #bbf7d0",
                    fontWeight: 600,
                  }}
                >
                  v2.0 Active
                </span>
              </div>
              <p style={{ color: "#666666", fontSize: 12, margin: 0 }}>
                AI-Powered GTM Automation & Scoring Engine
              </p>
            </div>
          </div>

          {/* System Status Pill */}
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 8,
              padding: "6px 12px",
              borderRadius: 20,
              backgroundColor: "#ffffff",
              border: "1px solid #eaeaea",
              fontSize: 12,
              color: "#333333",
              fontWeight: 500,
              boxShadow: "0 1px 2px rgba(0,0,0,0.03)",
            }}
          >
            <div
              style={{
                width: 7,
                height: 7,
                borderRadius: "50%",
                backgroundColor: "#10b981",
              }}
            />
            <span>Instantly + HubSpot Connected</span>
          </div>
        </div>

        {/* Tab Sub-Header with Vercel Active Underline */}
        <div style={{ maxWidth: 1240, margin: "0 auto", padding: "0 24px" }}>
          <div style={{ display: "flex", gap: 4 }}>
            {tabs.map((tab) => {
              const Icon = tab.icon;
              const isActive = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 8,
                    padding: "12px 16px",
                    border: "none",
                    background: "none",
                    color: isActive ? "#000000" : "#666666",
                    fontSize: 13,
                    fontWeight: isActive ? 600 : 500,
                    cursor: "pointer",
                    borderBottom: isActive ? "2px solid #000000" : "2px solid transparent",
                    transition: "all 0.15s ease",
                    outline: "none",
                  }}
                  onMouseEnter={(e) => {
                    if (!isActive) e.currentTarget.style.color = "#000000";
                  }}
                  onMouseLeave={(e) => {
                    if (!isActive) e.currentTarget.style.color = "#666666";
                  }}
                >
                  <Icon size={15} style={{ opacity: isActive ? 1 : 0.7 }} />
                  {tab.label}
                </button>
              );
            })}
          </div>
        </div>
      </header>

      {/* Main Content Area */}
      <main style={{ maxWidth: 1240, margin: "0 auto", padding: "32px 24px 64px" }}>
        {activeTab === "analytics" && <Analytics />}
        {activeTab === "leads" && <Leads />}
        {activeTab === "campaigns" && <Campaigns />}
        {activeTab === "run" && <RunPipeline />}
      </main>
    </div>
  );
}
