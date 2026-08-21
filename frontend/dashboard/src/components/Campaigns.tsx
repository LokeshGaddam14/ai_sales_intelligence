import { useEffect, useState } from "react";
import axios from "axios";
import { Send, Eye, MessageSquare, AlertOctagon, Activity, ArrowUpRight } from "lucide-react";

const API = (typeof process !== "undefined" && process.env?.REACT_APP_API_URL) || "http://localhost:8000";

export default function Campaigns() {
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    axios.get(`${API}/campaigns/stats`)
      .then(r => { setStats(r.data); setLoading(false); })
      .catch(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div style={{ display: "flex", justifyContent: "center", padding: "80px 0", color: "#666666" }}>
        <p style={{ fontSize: 14 }}>Loading campaign performance metrics...</p>
      </div>
    );
  }

  if (!stats) {
    return (
      <div style={{ textAlign: "center", padding: "80px 0", color: "#666666" }}>
        <p style={{ fontSize: 15, color: "#000000", fontWeight: 600, marginBottom: 8 }}>No campaign telemetry recorded</p>
        <p style={{ fontSize: 13 }}>Run the pipeline to launch outbound campaigns on Instantly.</p>
      </div>
    );
  }

  const primaryCards = [
    { label: "Emails Sent", value: stats.sent_count ?? stats.sent ?? 0, icon: Send, color: "#000000" },
    { label: "Unique Opens", value: stats.open_count ?? stats.opened ?? 0, icon: Eye, color: "#0284c7" },
    { label: "Replies Received", value: stats.reply_count ?? stats.replied ?? 0, icon: MessageSquare, color: "#16a34a" },
    { label: "Bounces", value: stats.bounce_count ?? stats.bounced ?? 0, icon: AlertOctagon, color: "#dc2626" },
  ];

  const rateCards = [
    { label: "Open Rate", value: `${stats.open_rate_pct ?? stats.open_rate ?? 0}%`, sub: "Industry benchmark: ~45%" },
    { label: "Reply Rate", value: `${stats.reply_rate_pct ?? stats.reply_rate ?? 0}%`, sub: "Industry benchmark: ~8%" },
    { label: "Bounce Rate", value: `${stats.bounce_rate_pct ?? stats.bounce_rate ?? 0}%`, sub: "Safety threshold: <5%" },
  ];

  return (
    <div>
      {/* Header Banner */}
      <div
        className="vercel-card"
        style={{
          padding: "20px 24px",
          marginBottom: 24,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <h2 style={{ fontSize: 16, fontWeight: 700, color: "#000000", margin: 0 }}>
              {stats.campaign_name || "Instantly Automated Cadence"}
            </h2>
            <span
              style={{
                fontSize: 11,
                padding: "2px 8px",
                borderRadius: 12,
                backgroundColor: "#f0fdf4",
                color: "#166534",
                fontWeight: 600,
                border: "1px solid #bbf7d0",
              }}
            >
              {stats.status || "ACTIVE"}
            </span>
          </div>
          <p style={{ color: "#666666", fontSize: 12, margin: "4px 0 0" }}>
            Campaign ID: <code style={{ fontFamily: "var(--font-mono)", color: "#000000" }}>{stats.campaign_id}</code>
          </p>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 6, color: "#166534", fontSize: 12, fontWeight: 500 }}>
          <Activity size={14} />
          <span>Webhook Active</span>
        </div>
      </div>

      {/* Volume Stats */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 16, marginBottom: 24 }}>
        {primaryCards.map((card, i) => {
          const Icon = card.icon;
          return (
            <div key={i} className="vercel-card" style={{ padding: "20px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
                <span style={{ fontSize: 12, color: "#666666", fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.04em" }}>
                  {card.label}
                </span>
                <Icon size={16} style={{ color: card.color }} />
              </div>
              <div style={{ fontSize: 30, fontWeight: 700, color: "#000000", letterSpacing: "-0.02em" }}>
                {card.value}
              </div>
            </div>
          );
        })}
      </div>

      {/* Performance Rates */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 16 }}>
        {rateCards.map((rate, i) => (
          <div key={i} className="vercel-card" style={{ padding: "20px" }}>
            <div style={{ fontSize: 12, color: "#666666", textTransform: "uppercase", letterSpacing: "0.04em", fontWeight: 600, marginBottom: 6 }}>
              {rate.label}
            </div>
            <div style={{ fontSize: 32, fontWeight: 700, color: "#000000", letterSpacing: "-0.02em", marginBottom: 6 }}>
              {rate.value}
            </div>
            <div style={{ fontSize: 11, color: "#888888" }}>
              {rate.sub}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
