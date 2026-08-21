import { useEffect, useState } from "react";
import axios from "axios";
import { User, Building, Mail, Sparkles, Check, ChevronRight, X, ExternalLink, Copy } from "lucide-react";

const API = (typeof process !== "undefined" && process.env?.REACT_APP_API_URL) || "http://localhost:8000";

export default function Leads() {
  const [leads, setLeads] = useState<any[]>([]);
  const [selected, setSelected] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null);

  useEffect(() => {
    axios.get(`${API}/leads`)
      .then(r => { setLeads(r.data); setLoading(false); })
      .catch(() => setLoading(false));
  }, []);

  const handleCopyEmail = (body: string, index: number) => {
    navigator.clipboard.writeText(body);
    setCopiedIndex(index);
    setTimeout(() => setCopiedIndex(null), 2000);
  };

  if (loading) {
    return (
      <div style={{ display: "flex", justifyContent: "center", padding: "80px 0", color: "#666666" }}>
        <p style={{ fontSize: 14 }}>Loading leads...</p>
      </div>
    );
  }

  if (!leads.length) {
    return (
      <div style={{ textAlign: "center", padding: "80px 0", color: "#666666" }}>
        <p style={{ fontSize: 15, color: "#000000", fontWeight: 600, marginBottom: 8 }}>No leads discovered yet</p>
        <p style={{ fontSize: 13 }}>Switch to the "Run Pipeline" tab to discover and enrich your first prospects.</p>
      </div>
    );
  }

  const getTierBadge = (tier: string) => {
    if (tier === "Hot") {
      return (
        <span style={{ backgroundColor: "#fef2f2", color: "#b91c1c", border: "1px solid #fecaca", padding: "2px 8px", borderRadius: 12, fontSize: 11, fontWeight: 600 }}>
          Hot
        </span>
      );
    }
    if (tier === "Warm") {
      return (
        <span style={{ backgroundColor: "#fffbeb", color: "#b45309", border: "1px solid #fde68a", padding: "2px 8px", borderRadius: 12, fontSize: 11, fontWeight: 600 }}>
          Warm
        </span>
      );
    }
    return (
      <span style={{ backgroundColor: "#eff6ff", color: "#1d4ed8", border: "1px solid #bfdbfe", padding: "2px 8px", borderRadius: 12, fontSize: 11, fontWeight: 600 }}>
        Cold
      </span>
    );
  };

  return (
    <div style={{ display: "grid", gridTemplateColumns: selected ? "1.2fr 1fr" : "1fr", gap: 24 }}>
      {/* Vercel Table View */}
      <div className="vercel-card" style={{ overflow: "hidden" }}>
        <div style={{ padding: "16px 20px", borderBottom: "1px solid #eaeaea", display: "flex", justifyContent: "space-between", alignItems: "center", backgroundColor: "#ffffff" }}>
          <div>
            <h3 style={{ fontSize: 14, fontWeight: 600, color: "#000000", margin: 0 }}>Discovered Prospects</h3>
            <p style={{ color: "#666666", fontSize: 12, margin: "2px 0 0" }}>{leads.length} qualified records in database</p>
          </div>
        </div>

        <div style={{ overflowX: "auto" }}>
          <table style={{ width: "100%", borderCollapse: "collapse", textAlign: "left" }}>
            <thead>
              <tr style={{ borderBottom: "1px solid #eaeaea", backgroundColor: "#fafafa" }}>
                <th style={{ padding: "12px 16px", fontSize: 11, fontWeight: 600, color: "#666666", textTransform: "uppercase", letterSpacing: "0.05em" }}>Prospect</th>
                <th style={{ padding: "12px 16px", fontSize: 11, fontWeight: 600, color: "#666666", textTransform: "uppercase", letterSpacing: "0.05em" }}>Company</th>
                <th style={{ padding: "12px 16px", fontSize: 11, fontWeight: 600, color: "#666666", textTransform: "uppercase", letterSpacing: "0.05em" }}>Score</th>
                <th style={{ padding: "12px 16px", fontSize: 11, fontWeight: 600, color: "#666666", textTransform: "uppercase", letterSpacing: "0.05em" }}>Tier</th>
                <th style={{ padding: "12px 16px", fontSize: 11, fontWeight: 600, color: "#666666", textTransform: "uppercase", letterSpacing: "0.05em" }}>Status</th>
                <th style={{ padding: "12px 16px", textAlign: "right" }}></th>
              </tr>
            </thead>
            <tbody>
              {leads.map((lead) => {
                const isSelected = selected?.id === lead.id;
                return (
                  <tr
                    key={lead.id || lead.name}
                    style={{
                      borderBottom: "1px solid #f0f0f0",
                      backgroundColor: isSelected ? "#f5f5f5" : "#ffffff",
                      cursor: "pointer",
                      transition: "background-color 0.15s ease",
                    }}
                    onClick={() => setSelected(isSelected ? null : lead)}
                    onMouseEnter={(e) => {
                      if (!isSelected) e.currentTarget.style.backgroundColor = "#fafafa";
                    }}
                    onMouseLeave={(e) => {
                      if (!isSelected) e.currentTarget.style.backgroundColor = "#ffffff";
                    }}
                  >
                    <td style={{ padding: "14px 16px" }}>
                      <div style={{ fontWeight: 600, color: "#000000", fontSize: 13 }}>{lead.name}</div>
                      <div style={{ color: "#666666", fontSize: 11 }}>{lead.title || "Decision Maker"}</div>
                    </td>
                    <td style={{ padding: "14px 16px" }}>
                      <div style={{ color: "#111111", fontSize: 13 }}>{lead.company}</div>
                      <div style={{ color: "#666666", fontSize: 11 }}>{lead.email || "Pending lookup"}</div>
                    </td>
                    <td style={{ padding: "14px 16px" }}>
                      <span style={{ fontSize: 13, fontWeight: 700, color: lead.score >= 70 ? "#dc2626" : lead.score >= 50 ? "#d97706" : "#2563eb" }}>
                        {lead.score}/100
                      </span>
                    </td>
                    <td style={{ padding: "14px 16px" }}>
                      {getTierBadge(lead.score_tier)}
                    </td>
                    <td style={{ padding: "14px 16px" }}>
                      <span
                        style={{
                          fontSize: 11,
                          color: lead.status === "sequenced_active" ? "#166534" : "#666666",
                          fontFamily: "var(--font-mono)",
                          fontWeight: 500,
                        }}
                      >
                        {lead.status}
                      </span>
                    </td>
                    <td style={{ padding: "14px 16px", textAlign: "right" }}>
                      <button
                        className="vercel-btn-secondary"
                        style={{ fontSize: 11, padding: "4px 10px" }}
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelected(isSelected ? null : lead);
                        }}
                      >
                        {isSelected ? "Close" : "Inspect"}
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Vercel Slide-Over Detail Drawer */}
      {selected && (
        <div className="vercel-card" style={{ padding: "24px", maxHeight: "82vh", overflowY: "auto" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 16 }}>
            <div>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <h2 style={{ fontSize: 18, fontWeight: 700, color: "#000000", margin: 0 }}>{selected.name}</h2>
                {getTierBadge(selected.score_tier)}
              </div>
              <p style={{ color: "#666666", fontSize: 13, margin: "4px 0 0" }}>
                {selected.title} @ <strong style={{ color: "#000000" }}>{selected.company}</strong>
              </p>
            </div>
            <button
              onClick={() => setSelected(null)}
              style={{ background: "none", border: "none", color: "#666666", cursor: "pointer", padding: 4 }}
            >
              <X size={18} />
            </button>
          </div>

          {/* Quick Contact Info */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10, padding: 12, backgroundColor: "#fafafa", border: "1px solid #eaeaea", borderRadius: 6, marginBottom: 20 }}>
            <div>
              <span style={{ fontSize: 11, color: "#666666", textTransform: "uppercase", fontWeight: 600 }}>Email</span>
              <div style={{ fontSize: 12, color: "#000000", fontWeight: 500 }}>{selected.email || "Not found"}</div>
            </div>
            <div>
              <span style={{ fontSize: 11, color: "#666666", textTransform: "uppercase", fontWeight: 600 }}>Website</span>
              <div style={{ fontSize: 12, color: "#0070f3", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                {selected.website || "N/A"}
              </div>
            </div>
          </div>

          {/* Personalization Hook */}
          {selected.personalization_hook && (
            <div style={{ marginBottom: 20 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 8, color: "#0070f3", fontSize: 12, fontWeight: 600 }}>
                <Sparkles size={14} />
                <span>AI Personalization Angle</span>
              </div>
              <div style={{ backgroundColor: "#fafafa", border: "1px solid #eaeaea", borderRadius: 6, padding: 12, fontSize: 13, lineHeight: 1.5, color: "#111111" }}>
                {selected.personalization_hook}
              </div>
            </div>
          )}

          {/* 3-Email Cadence Sequence */}
          {selected.email_sequence && (
            <div>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
                <span style={{ fontSize: 12, fontWeight: 600, color: "#666666", textTransform: "uppercase", letterSpacing: "0.05em" }}>
                  Generated 3-Email Cadence
                </span>
                <span style={{ fontSize: 11, color: "#166534", fontWeight: 600 }}>Instantly Automated</span>
              </div>

              {(Array.isArray(selected.email_sequence) ? selected.email_sequence : JSON.parse(selected.email_sequence || "[]")).map((email: any, i: number) => {
                const evalScore = email.eval_score || email.eval?.score || 80;
                return (
                  <div
                    key={i}
                    style={{
                      backgroundColor: "#ffffff",
                      border: "1px solid #eaeaea",
                      borderRadius: 6,
                      padding: 14,
                      marginBottom: 12,
                      boxShadow: "0 1px 2px rgba(0,0,0,0.02)",
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
                      <span style={{ fontSize: 12, fontWeight: 600, color: "#000000" }}>
                        Step {email.step} ({email.type || `Day ${email.day}`})
                      </span>
                      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                        <span
                          style={{
                            fontSize: 11,
                            padding: "2px 6px",
                            borderRadius: 4,
                            backgroundColor: evalScore >= 70 ? "#f0fdf4" : "#fef2f2",
                            color: evalScore >= 70 ? "#166534" : "#b91c1c",
                            border: `1px solid ${evalScore >= 70 ? "#bbf7d0" : "#fecaca"}`,
                            fontWeight: 600,
                          }}
                        >
                          Eval: {evalScore}/100
                        </span>
                        <button
                          onClick={() => handleCopyEmail(email.body, i)}
                          style={{ background: "none", border: "none", cursor: "pointer", color: "#666666", padding: 2 }}
                          title="Copy email body"
                        >
                          {copiedIndex === i ? <Check size={14} style={{ color: "#166534" }} /> : <Copy size={14} />}
                        </button>
                      </div>
                    </div>
                    <div style={{ fontSize: 12, fontWeight: 600, color: "#000000", marginBottom: 6 }}>
                      Subject: <span style={{ fontWeight: 400, color: "#333333" }}>{email.subject}</span>
                    </div>
                    <div style={{ fontSize: 12, color: "#222222", lineHeight: 1.5, whiteSpace: "pre-wrap", backgroundColor: "#fafafa", padding: 10, borderRadius: 4, border: "1px solid #eaeaea" }}>
                      {email.body}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
