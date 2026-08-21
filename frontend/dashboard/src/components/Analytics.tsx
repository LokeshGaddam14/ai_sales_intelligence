import { useEffect, useState } from "react";
import axios from "axios";
import {
  PieChart, Pie, Cell, Tooltip, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis
} from "recharts";
import { Users, CheckCircle2, TrendingUp, Award, ArrowUpRight } from "lucide-react";

const API = (typeof process !== "undefined" && process.env?.REACT_APP_API_URL) || "http://localhost:8000";
const TIER_COLORS = ["#dc2626", "#d97706", "#2563eb"];

export default function Analytics() {
  const [summary, setSummary] = useState<any>(null);
  const [scoring, setScoring] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      axios.get(`${API}/analytics/summary`),
      axios.get(`${API}/analytics/scoring`)
    ]).then(([s, sc]) => {
      setSummary(s.data);
      setScoring(sc.data);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div style={{ display: "flex", justifyContent: "center", padding: "80px 0", color: "#666666" }}>
        <p style={{ fontSize: 14 }}>Loading analytics data...</p>
      </div>
    );
  }

  if (!summary) {
    return (
      <div style={{ textAlign: "center", padding: "80px 0", color: "#666666" }}>
        <p style={{ fontSize: 15, color: "#000000", fontWeight: 600, marginBottom: 8 }}>No telemetry recorded yet</p>
        <p style={{ fontSize: 13 }}>Switch to the "Run Pipeline" tab to discover and score your first lead batch.</p>
      </div>
    );
  }

  const tierData = [
    { name: "Hot", value: summary.hot },
    { name: "Warm", value: summary.warm },
    { name: "Cold", value: summary.cold }
  ].filter(d => d.value > 0);

  const scoreData = scoring ? Object.entries(scoring).map(([range, count]) => ({
    range: `${range} pts`, count
  })) : [];

  const statCards = [
    { label: "Total Discovered", value: summary.total_leads, icon: Users, change: "Apollo Live Scraped" },
    { label: "Sequenced Active", value: summary.sequenced, icon: CheckCircle2, change: "Instantly Pushed" },
    { label: "Pipeline Conversion", value: `${summary.success_rate}%`, icon: TrendingUp, change: "Qualified ICP" },
    { label: "Avg Lead Score", value: `${summary.avg_score}/100`, icon: Award, change: "5D Scoring Model" }
  ];

  return (
    <div>
      {/* Vercel Stat Cards Grid */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: 16, marginBottom: 32 }}>
        {statCards.map((stat, i) => {
          const Icon = stat.icon;
          return (
            <div
              key={i}
              className="vercel-card"
              style={{
                padding: "24px",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
                <span style={{ color: "#666666", fontSize: 12, fontWeight: 600, letterSpacing: "0.04em", textTransform: "uppercase" }}>
                  {stat.label}
                </span>
                <div style={{ color: "#666666" }}>
                  <Icon size={16} />
                </div>
              </div>
              <div style={{ fontSize: 32, fontWeight: 700, color: "#000000", letterSpacing: "-0.03em", marginBottom: 8 }}>
                {stat.value}
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 4, fontSize: 12, color: "#166534", fontWeight: 500 }}>
                <span>{stat.change}</span>
                <ArrowUpRight size={13} />
              </div>
            </div>
          );
        })}
      </div>

      {/* Vercel Charts */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(460px, 1fr))", gap: 24 }}>
        {/* Tier Chart */}
        <div className="vercel-card" style={{ padding: "24px" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
            <div>
              <h3 style={{ fontSize: 15, fontWeight: 600, color: "#000000", margin: 0 }}>
                Lead Qualification Tiers
              </h3>
              <p style={{ color: "#666666", fontSize: 12, margin: "4px 0 0" }}>
                Hot (≥70), Warm (≥50), Cold (&lt;50)
              </p>
            </div>
          </div>

          <div style={{ height: 240 }}>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={tierData.length ? tierData : [{ name: "None", value: 1 }]}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={85}
                  paddingAngle={4}
                  stroke="#ffffff"
                  strokeWidth={3}
                >
                  {tierData.map((_, i) => (
                    <Cell key={i} fill={TIER_COLORS[i % TIER_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#ffffff",
                    border: "1px solid #eaeaea",
                    borderRadius: 6,
                    color: "#000000",
                    fontSize: 12,
                    boxShadow: "0 4px 12px rgba(0,0,0,0.08)",
                  }}
                  itemStyle={{ color: "#000000" }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>

          {/* Legend */}
          <div style={{ display: "flex", justifyContent: "center", gap: 24, marginTop: 12 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12 }}>
              <span style={{ width: 8, height: 8, borderRadius: "50%", backgroundColor: "#dc2626" }} />
              <span style={{ color: "#666666" }}>Hot:</span>
              <strong style={{ color: "#000000" }}>{summary.hot}</strong>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12 }}>
              <span style={{ width: 8, height: 8, borderRadius: "50%", backgroundColor: "#d97706" }} />
              <span style={{ color: "#666666" }}>Warm:</span>
              <strong style={{ color: "#000000" }}>{summary.warm}</strong>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12 }}>
              <span style={{ width: 8, height: 8, borderRadius: "50%", backgroundColor: "#2563eb" }} />
              <span style={{ color: "#666666" }}>Cold:</span>
              <strong style={{ color: "#000000" }}>{summary.cold}</strong>
            </div>
          </div>
        </div>

        {/* Score Distribution Bar Chart */}
        <div className="vercel-card" style={{ padding: "24px" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
            <div>
              <h3 style={{ fontSize: 15, fontWeight: 600, color: "#000000", margin: 0 }}>
                5-Dimension Score Distribution
              </h3>
              <p style={{ color: "#666666", fontSize: 12, margin: "4px 0 0" }}>
                Lead distribution across 0-100 rating spectrum
              </p>
            </div>
          </div>

          <div style={{ height: 240 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={scoreData}>
                <XAxis
                  dataKey="range"
                  stroke="#888888"
                  fontSize={12}
                  tickLine={false}
                  axisLine={{ stroke: "#eaeaea" }}
                />
                <YAxis
                  stroke="#888888"
                  fontSize={12}
                  tickLine={false}
                  axisLine={{ stroke: "#eaeaea" }}
                  allowDecimals={false}
                />
                <Tooltip
                  cursor={{ fill: "rgba(0, 0, 0, 0.04)" }}
                  contentStyle={{
                    backgroundColor: "#ffffff",
                    border: "1px solid #eaeaea",
                    borderRadius: 6,
                    color: "#000000",
                    fontSize: 12,
                    boxShadow: "0 4px 12px rgba(0,0,0,0.08)",
                  }}
                  itemStyle={{ color: "#000000" }}
                />
                <Bar dataKey="count" fill="#000000" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div style={{ textAlign: "center", marginTop: 12, fontSize: 12, color: "#666666" }}>
            Scored with Groq <strong style={{ color: "#000000" }}>Llama-3.3-70B / GPT-OSS-120B</strong>
          </div>
        </div>
      </div>
    </div>
  );
}
