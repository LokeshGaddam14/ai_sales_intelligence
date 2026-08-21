import { useState } from "react";
import axios from "axios";
import { Play, Loader2, CheckCircle2, AlertCircle, Sparkles, Terminal } from "lucide-react";

const API = (typeof process !== "undefined" && process.env?.REACT_APP_API_URL) || "http://localhost:8000";

export default function RunPipeline() {
  const [industry, setIndustry] = useState("SaaS");
  const [maxLeads, setMaxLeads] = useState(3);
  const [jobId, setJobId] = useState("");
  const [jobStatus, setJobStatus] = useState<any>(null);
  const [running, setRunning] = useState(false);

  const startPipeline = async () => {
    setRunning(true);
    setJobStatus(null);
    try {
      const res = await axios.post(`${API}/pipeline/run`, {
        industry,
        max_leads: maxLeads,
        keywords: ["sales automation", "CRM", "revenue operations"]
      });
      const id = res.data.job_id;
      setJobId(id);

      const interval = setInterval(async () => {
        const statusRes = await axios.get(`${API}/pipeline/status/${id}`);
        setJobStatus(statusRes.data);
        if (["completed", "failed"].includes(statusRes.data.status)) {
          clearInterval(interval);
          setRunning(false);
        }
      }, 3000);
    } catch (e) {
      setRunning(false);
    }
  };

  return (
    <div style={{ maxWidth: 640, margin: "0 auto" }}>
      <div className="vercel-card" style={{ padding: "32px", marginBottom: 24, backgroundColor: "#ffffff" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
          <div
            style={{
              width: 28,
              height: 28,
              borderRadius: 6,
              backgroundColor: "#000000",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "#ffffff",
            }}
          >
            <Sparkles size={16} />
          </div>
          <h2 style={{ fontSize: 18, fontWeight: 700, color: "#000000", margin: 0 }}>
            Launch AI Sales Intelligence Pipeline
          </h2>
        </div>
        <p style={{ color: "#666666", fontSize: 13, margin: "0 0 24px" }}>
          Executes Apollo scraping, 5-dimension scoring, LangGraph deep research, sequence writing with quality evals, and Instantly + HubSpot enrollment.
        </p>

        {/* Industry Selector */}
        <div style={{ marginBottom: 20 }}>
          <label style={{ display: "block", fontSize: 12, fontWeight: 600, color: "#333333", textTransform: "uppercase", letterSpacing: "0.04em", marginBottom: 8 }}>
            Target Industry & ICP
          </label>
          <select
            value={industry}
            onChange={e => setIndustry(e.target.value)}
            disabled={running}
            className="vercel-input"
            style={{ width: "100%", height: 40, cursor: "pointer" }}
          >
            {["SaaS", "Fintech", "HealthTech", "E-commerce", "DevTools", "AI & Data Infrastructure"].map(opt => (
              <option key={opt} value={opt} style={{ backgroundColor: "#ffffff", color: "#000000" }}>{opt}</option>
            ))}
          </select>
        </div>

        {/* Lead Volume Slider */}
        <div style={{ marginBottom: 28 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <label style={{ fontSize: 12, fontWeight: 600, color: "#333333", textTransform: "uppercase", letterSpacing: "0.04em" }}>
              Batch Prospect Limit
            </label>
            <span style={{ fontSize: 13, fontWeight: 700, color: "#000000", backgroundColor: "#f5f5f5", padding: "2px 8px", borderRadius: 4, border: "1px solid #e5e5e5" }}>
              {maxLeads} {maxLeads === 1 ? "Lead" : "Leads"}
            </span>
          </div>
          <input
            type="range"
            min={1}
            max={10}
            value={maxLeads}
            disabled={running}
            onChange={e => setMaxLeads(Number(e.target.value))}
            style={{ width: "100%", accentColor: "#000000", cursor: running ? "not-allowed" : "pointer" }}
          />
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, color: "#888888", marginTop: 4 }}>
            <span>1 (Fast test)</span>
            <span>5 (Balanced)</span>
            <span>10 (Full Batch)</span>
          </div>
        </div>

        {/* Vercel Primary Button */}
        <button
          onClick={startPipeline}
          disabled={running}
          className="vercel-btn-primary"
          style={{ width: "100%", height: 44, fontSize: 14 }}
        >
          {running ? (
            <>
              <Loader2 size={16} style={{ animation: "spin 1s linear infinite" }} />
              <span>Executing Autonomous Pipeline...</span>
            </>
          ) : (
            <>
              <Play size={15} fill="#ffffff" />
              <span>Start Outbound Run</span>
            </>
          )}
        </button>
      </div>

      {/* Progress & Log Card */}
      {jobStatus && (
        <div className="vercel-card" style={{ padding: "24px", backgroundColor: "#ffffff" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <Terminal size={16} style={{ color: "#0284c7" }} />
              <span style={{ fontSize: 13, fontWeight: 600, color: "#000000" }}>Job ID: {jobId}</span>
            </div>
            <span
              style={{
                fontSize: 11,
                padding: "2px 8px",
                borderRadius: 12,
                backgroundColor: jobStatus.status === "completed" ? "#f0fdf4" : jobStatus.status === "failed" ? "#fef2f2" : "#f0f9ff",
                color: jobStatus.status === "completed" ? "#166534" : jobStatus.status === "failed" ? "#b91c1c" : "#0369a1",
                border: `1px solid ${jobStatus.status === "completed" ? "#bbf7d0" : jobStatus.status === "failed" ? "#fecaca" : "#bae6fd"}`,
                fontWeight: 600,
                textTransform: "uppercase",
              }}
            >
              {jobStatus.status}
            </span>
          </div>

          {jobStatus.status === "completed" ? (
            <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 12, marginTop: 12 }}>
              <div style={{ backgroundColor: "#fafafa", border: "1px solid #eaeaea", padding: 12, borderRadius: 6, textAlign: "center" }}>
                <span style={{ fontSize: 11, color: "#666666", textTransform: "uppercase", fontWeight: 600 }}>Discovered</span>
                <div style={{ fontSize: 20, fontWeight: 700, color: "#000000" }}>{jobStatus.total_discovered}</div>
              </div>
              <div style={{ backgroundColor: "#fafafa", border: "1px solid #eaeaea", padding: 12, borderRadius: 6, textAlign: "center" }}>
                <span style={{ fontSize: 11, color: "#666666", textTransform: "uppercase", fontWeight: 600 }}>Hot / Warm</span>
                <div style={{ fontSize: 20, fontWeight: 700, color: "#d97706" }}>{jobStatus.hot_count + jobStatus.warm_count}</div>
              </div>
              <div style={{ backgroundColor: "#fafafa", border: "1px solid #eaeaea", padding: 12, borderRadius: 6, textAlign: "center" }}>
                <span style={{ fontSize: 11, color: "#666666", textTransform: "uppercase", fontWeight: 600 }}>Sequenced</span>
                <div style={{ fontSize: 20, fontWeight: 700, color: "#166534" }}>{jobStatus.sequenced_count}</div>
              </div>
            </div>
          ) : (
            <div style={{ display: "flex", alignItems: "center", gap: 10, color: "#666666", fontSize: 13 }}>
              <Loader2 size={15} style={{ animation: "spin 1s linear infinite" }} />
              <span>Multi-agent workflow in progress across Apify, Groq, Instantly, and HubSpot...</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
