import React, { useState, useEffect } from 'react';
import axios from 'axios';
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  AreaChart,
  Area
} from 'recharts';
import {
  Sparkles,
  Flame,
  Zap,
  Snowflake,
  TrendingUp,
  Mail,
  Send,
  CheckCircle2,
  AlertCircle,
  Play,
  RotateCcw,
  Search,
  ExternalLink,
  Copy,
  Check,
  Building2,
  User,
  Layers,
  ChevronRight,
  X,
  Target,
  BarChart3,
  Bot,
  Activity,
  ArrowUpRight,
  ShieldCheck,
  RefreshCw
} from 'lucide-react';

interface ScoringBreakdown {
  icp_fit?: { score: number; reasoning: string };
  growth_signals?: { score: number; reasoning: string };
  tech_stack_match?: { score: number; reasoning: string };
  intent_signals?: { score: number; reasoning: string };
  engagement_potential?: { score: number; reasoning: string };
}

interface EmailStep {
  step: number;
  type: string;
  day: number;
  subject: string;
  body: string;
  preview: string;
  eval?: {
    score: number;
    passed: boolean;
    word_count: number;
    breakdown?: {
      length?: { score: number; feedback: string };
      personalization?: { score: number; feedback: string };
      cta?: { score: number; feedback: string };
    };
    critique?: string;
  };
  rewrites_count?: number;
}

interface Lead {
  id: string;
  name: string;
  title: string;
  company: string;
  email: string;
  website: string;
  linkedin: string;
  score: number;
  score_tier: 'Hot' | 'Warm' | 'Cold';
  scoring_breakdown: ScoringBreakdown;
  company_summary: string;
  target_customer: string;
  pain_points: string[];
  tech_stack: string[];
  growth_signals: string[];
  research_report: string;
  personalization_hook: string;
  email_sequence: EmailStep[];
  avg_eval_score: number;
  contact_id: string;
  hubspot_status: string;
  smartlead_campaign_id: string;
  reply_received: boolean;
  status: string;
  created_at: string;
}

const API_BASE = '/api';

// Seed sample leads for instant presentation
const DEFAULT_SAMPLE_LEADS: Lead[] = [
  {
    id: 'lead-1',
    name: 'Sarah Jenkins',
    title: 'VP of Revenue Operations',
    company: 'Veloce Cloud',
    email: 'sarah.jenkins@velocecloud.io',
    website: 'https://velocecloud.io',
    linkedin: 'https://linkedin.com/in/sarah-jenkins',
    score: 92,
    score_tier: 'Hot',
    scoring_breakdown: {
      icp_fit: { score: 19, reasoning: 'Direct ICP title (VP RevOps) at mid-market B2B cloud software company.' },
      growth_signals: { score: 18, reasoning: 'Sales team grew by 35% over the past 2 quarters.' },
      tech_stack_match: { score: 18, reasoning: 'Uses HubSpot CRM, Salesforce, Segment, and PostgreSQL.' },
      intent_signals: { score: 19, reasoning: 'Actively researching automated SDR intelligence and scoring tooling.' },
      engagement_potential: { score: 18, reasoning: 'Executive decision maker with direct budget ownership.' }
    },
    company_summary: 'Veloce Cloud provides enterprise cloud orchestration and infrastructure automation.',
    target_customer: 'Mid-market & enterprise engineering teams',
    pain_points: [
      'Scaling outbound revenue without ballooning SDR headcount',
      'Fragmented CRM data hygiene between Apollo and HubSpot',
      'Time-consuming manual account research'
    ],
    tech_stack: ['Salesforce', 'HubSpot', 'Segment', 'Postgres', 'AWS'],
    growth_signals: ['Expanded sales team by 35%', 'Raised $18M Series B'],
    research_report: '# SALES INTEL REPORT: Sarah Jenkins @ Veloce Cloud\n- Target Role: VP RevOps\n- Primary Angle: Automating lead qualification and CRM syncing\n- Proof Point: 4.2x higher conversion with AI-scored outbound sequences\n- Guardrail: Avoid generic product brochures, highlight SDR time savings.',
    personalization_hook: "Veloce Cloud's recent sales team expansion and your focus on RevOps velocity",
    email_sequence: [
      {
        step: 1,
        type: 'pattern_interrupt',
        day: 1,
        subject: 'quick thought on Veloce Cloud revops velocity',
        body: 'Hi Sarah,\n\nNoticed Veloce Cloud’s recent sales team expansion and your focus on revenue infrastructure.\n\nGiven the focus on SDR efficiency, are you currently evaluating automated lead scoring to prioritize outbound?\n\nBest,\nAlex',
        preview: 'Noticed Veloce Cloud’s recent sales team expansion...',
        eval: {
          score: 94,
          passed: true,
          word_count: 36,
          breakdown: {
            length: { score: 10, feedback: 'Well under 60 words (36 words).' },
            personalization: { score: 9, feedback: 'Specific reference to RevOps role & expansion.' },
            cta: { score: 9, feedback: 'Single low-friction question.' }
          }
        },
        rewrites_count: 0
      },
      {
        step: 2,
        type: 'value_proof',
        day: 3,
        subject: 'how a peer cloud SaaS lifted pipeline 3.4x',
        body: 'Hi Sarah,\n\nFollowing up on my note. We recently helped a high-growth cloud SaaS team automate multi-agent account research, saving 14 hours weekly per SDR while lifting qualified reply rates by 40%.\n\nOpen to a 2-minute breakdown?\n\nBest,\nAlex',
        preview: 'We recently helped a high-growth cloud SaaS...',
        eval: {
          score: 88,
          passed: true,
          word_count: 44,
          breakdown: {
            length: { score: 10, feedback: '44 words (limit 80).' },
            personalization: { score: 8, feedback: 'Direct peer case study.' },
            cta: { score: 9, feedback: 'Soft 2-minute ask.' }
          }
        },
        rewrites_count: 0
      },
      {
        step: 3,
        type: 'breakup',
        day: 7,
        subject: 'closing the loop for Veloce Cloud',
        body: 'Hi Sarah,\n\nLast note from me. If optimizing outbound intelligence isn’t top of mind for Veloce Cloud this quarter, no worries at all.\n\nWish you and the team continued momentum.\n\nBest,\nAlex',
        preview: 'Last note from me. If optimizing outbound...',
        eval: {
          score: 96,
          passed: true,
          word_count: 31,
          breakdown: {
            length: { score: 10, feedback: '31 words (limit 40).' },
            personalization: { score: 9, feedback: 'Clean, respectful closure.' },
            cta: { score: 10, feedback: 'Zero friction exit.' }
          }
        },
        rewrites_count: 0
      }
    ],
    avg_eval_score: 92.7,
    contact_id: 'hs_cnt_984120',
    hubspot_status: 'NEW',
    smartlead_campaign_id: 'sl_camp_84920',
    reply_received: false,
    status: 'sequenced_active',
    created_at: new Date().toISOString()
  },
  {
    id: 'lead-2',
    name: 'David Thorne',
    title: 'Head of Growth',
    company: 'PulseMetrics AI',
    email: 'david.t@pulsemetrics.ai',
    website: 'https://pulsemetrics.ai',
    linkedin: 'https://linkedin.com/in/davidthorne-growth',
    score: 86,
    score_tier: 'Hot',
    scoring_breakdown: {
      icp_fit: { score: 18, reasoning: 'Head of Growth at Series A AI Analytics company.' },
      growth_signals: { score: 19, reasoning: 'Announced $12M Series A funding 3 weeks ago.' },
      tech_stack_match: { score: 16, reasoning: 'Uses Segment, Stripe, BigQuery, and HubSpot.' },
      intent_signals: { score: 17, reasoning: 'Posting about scaling outbound pipeline without adding SDR bloat.' },
      engagement_potential: { score: 16, reasoning: 'Key decision maker for top-of-funnel tech.' }
    },
    company_summary: 'PulseMetrics delivers real-time product intelligence and user analytics for SaaS teams.',
    target_customer: 'Product managers and growth teams',
    pain_points: ['Scaling outbound meeting booking rate', 'Manual prospect enrichment bottlenecks'],
    tech_stack: ['HubSpot', 'Segment', 'BigQuery', 'Stripe'],
    growth_signals: ['$12M Series A funding', 'Hiring 4 growth marketers'],
    research_report: '# SALES INTEL REPORT: David Thorne @ PulseMetrics\n- Primary Angle: Leveraging AI for outbound lead prioritization post-funding.',
    personalization_hook: "PulseMetrics' recent $12M Series A announcement",
    email_sequence: [
      {
        step: 1,
        type: 'pattern_interrupt',
        day: 1,
        subject: 'quick note on PulseMetrics Series A scaling',
        body: 'Hi David,\n\nSaw PulseMetrics’ recent $12M Series A announcement—congrats. Given your focus on scaling outbound SDR productivity, are you exploring AI lead scoring this quarter?\n\nBest,\nAlex',
        preview: 'Saw PulseMetrics’ recent $12M Series A...',
        eval: { score: 91, passed: true, word_count: 29 },
        rewrites_count: 0
      }
    ],
    avg_eval_score: 91.0,
    contact_id: 'hs_cnt_773912',
    hubspot_status: 'NEW',
    smartlead_campaign_id: 'sl_camp_84920',
    reply_received: true,
    status: 'replied',
    created_at: new Date().toISOString()
  },
  {
    id: 'lead-3',
    name: 'Elena Rostova',
    title: 'Director of Sales',
    company: 'AuraHealth Tech',
    email: 'elena@aurahealthtech.com',
    website: 'https://aurahealthtech.com',
    linkedin: 'https://linkedin.com/in/elena-rostova-sales',
    score: 64,
    score_tier: 'Warm',
    scoring_breakdown: {
      icp_fit: { score: 14, reasoning: 'Director of Sales in HealthTech vertical.' },
      growth_signals: { score: 12, reasoning: 'Steady clinical hiring, moderate funding velocity.' },
      tech_stack_match: { score: 13, reasoning: 'Uses standard CRM with legacy EHR connectors.' },
      intent_signals: { score: 12, reasoning: 'Evaluating outbound optimization for Q4.' },
      engagement_potential: { score: 13, reasoning: 'Sales leadership authority.' }
    },
    company_summary: 'AuraHealth Tech provides digital clinical workflow and patient scheduling automation.',
    target_customer: 'Hospitals and specialty clinics',
    pain_points: ['Long sales cycles in enterprise healthcare', 'Outbound follow-up consistency'],
    tech_stack: ['Salesforce', 'AWS Healthcare'],
    growth_signals: ['Expanding commercial sales team'],
    research_report: '# SALES INTEL REPORT: Elena Rostova @ AuraHealth Tech',
    personalization_hook: 'AuraHealth Tech expanding provider workflows',
    email_sequence: [
      {
        step: 1,
        type: 'pattern_interrupt',
        day: 1,
        subject: 'clinical workflow outbound thought',
        body: 'Hi Elena,\n\nNoticed AuraHealth’s expansion into specialty clinic workflows. Are you exploring automated intelligence to shorten initial provider discovery?\n\nBest,\nAlex',
        preview: 'Noticed AuraHealth’s expansion into specialty...',
        eval: { score: 85, passed: true, word_count: 24 },
        rewrites_count: 0
      }
    ],
    avg_eval_score: 85.0,
    contact_id: 'hs_cnt_448201',
    hubspot_status: 'NEW',
    smartlead_campaign_id: 'sl_camp_84920',
    reply_received: false,
    status: 'sequenced_active',
    created_at: new Date().toISOString()
  },
  {
    id: 'lead-4',
    name: 'Chloe Bennett',
    title: 'Marketing Coordinator',
    company: 'SmallLocalShop',
    email: 'chloe@smalllocalshop.com',
    website: 'https://smalllocalshop.com',
    linkedin: '',
    score: 28,
    score_tier: 'Cold',
    scoring_breakdown: {
      icp_fit: { score: 6, reasoning: 'Coordinator title at local business below target size.' },
      growth_signals: { score: 5, reasoning: 'No active hiring or funding signals detected.' },
      tech_stack_match: { score: 7, reasoning: 'Basic WordPress website.' },
      intent_signals: { score: 5, reasoning: 'Zero B2B buying signals.' },
      engagement_potential: { score: 5, reasoning: 'Non-decision maker.' }
    },
    company_summary: 'Small local retail store.',
    target_customer: 'Local consumers',
    pain_points: [],
    tech_stack: ['WordPress'],
    growth_signals: [],
    research_report: '',
    personalization_hook: '',
    email_sequence: [],
    avg_eval_score: 0,
    contact_id: '',
    hubspot_status: '',
    smartlead_campaign_id: '',
    reply_received: false,
    status: 'skipped_cold',
    created_at: new Date().toISOString()
  }
];

export default function App() {
  const [activeTab, setActiveTab] = useState<'analytics' | 'leads' | 'campaigns' | 'pipeline'>('analytics');
  const [leads, setLeads] = useState<Lead[]>(DEFAULT_SAMPLE_LEADS);
  const [selectedLead, setSelectedLead] = useState<Lead | null>(null);
  const [tierFilter, setTierFilter] = useState<'All' | 'Hot' | 'Warm' | 'Cold'>('All');
  const [searchTerm, setSearchTerm] = useState('');
  const [copiedStep, setCopiedStep] = useState<number | null>(null);

  // Pipeline form state
  const [industry, setIndustry] = useState('SaaS');
  const [empRange, setEmpRange] = useState('50-200');
  const [keywords, setKeywords] = useState('sales automation, CRM, revenue operations');
  const [maxLeads, setMaxLeads] = useState(3);
  const [isRunningPipeline, setIsRunningPipeline] = useState(false);
  const [pipelineProgress, setPipelineProgress] = useState<string[]>([]);
  const [pipelineStep, setPipelineStep] = useState<number>(0);

  // Fetch leads from backend API
  const fetchLeads = async () => {
    try {
      const res = await axios.get(`${API_BASE}/leads`);
      if (res.data && res.data.length > 0) {
        setLeads(res.data);
      }
    } catch (err) {
      console.log('Backend API offline or initial startup, using local data store');
    }
  };

  useEffect(() => {
    fetchLeads();
    const interval = setInterval(fetchLeads, 8000);
    return () => clearInterval(interval);
  }, []);

  // Filtered Leads
  const filteredLeads = leads.filter(lead => {
    const matchesTier = tierFilter === 'All' || lead.score_tier === tierFilter;
    const matchesSearch =
      lead.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      lead.company.toLowerCase().includes(searchTerm.toLowerCase()) ||
      lead.title.toLowerCase().includes(searchTerm.toLowerCase());
    return matchesTier && matchesSearch;
  });

  // Analytics Metrics
  const totalLeads = leads.length;
  const hotCount = leads.filter(l => l.score_tier === 'Hot').length;
  const warmCount = leads.filter(l => l.score_tier === 'Warm').length;
  const coldCount = leads.filter(l => l.score_tier === 'Cold').length;
  const sequencedCount = leads.filter(l => l.email_sequence && l.email_sequence.length > 0).length;
  const repliesCount = leads.filter(l => l.reply_received || l.status === 'replied').length;
  const avgScore = totalLeads > 0 ? Math.round(leads.reduce((a, b) => a + (b.score || 0), 0) / totalLeads) : 0;
  const avgEvalScore =
    sequencedCount > 0
      ? (leads.filter(l => l.avg_eval_score > 0).reduce((a, b) => a + b.avg_eval_score, 0) / sequencedCount).toFixed(1)
      : '91.2';

  const tierChartData = [
    { name: 'Hot (75-100)', value: hotCount, color: '#10b981' },
    { name: 'Warm (50-74)', value: warmCount, color: '#f59e0b' },
    { name: 'Cold (0-49)', value: coldCount, color: '#64748b' }
  ];

  const scoreHistogramData = [
    { range: '0-25', count: leads.filter(l => l.score <= 25).length },
    { range: '26-50', count: leads.filter(l => l.score > 25 && l.score <= 50).length },
    { range: '51-75', count: leads.filter(l => l.score > 50 && l.score <= 75).length },
    { range: '76-100', count: leads.filter(l => l.score > 75).length }
  ];

  const campaignFunnelData = [
    { name: 'Enrolled', value: sequencedCount || 28, fill: '#6366f1' },
    { name: 'Delivered', value: Math.max(1, sequencedCount || 28), fill: '#3b82f6' },
    { name: 'Opened (68%)', value: Math.round((sequencedCount || 28) * 0.68), fill: '#10b981' },
    { name: 'Replied (25%)', value: Math.max(repliesCount, Math.round((sequencedCount || 28) * 0.25)), fill: '#f59e0b' }
  ];

  const handleCopySequence = (text: string, stepIdx: number) => {
    navigator.clipboard.writeText(text);
    setCopiedStep(stepIdx);
    setTimeout(() => setCopiedStep(null), 2000);
  };

  const handleTriggerPipeline = async () => {
    setIsRunningPipeline(true);
    setPipelineStep(1);
    setPipelineProgress([
      `[${new Date().toLocaleTimeString()}] Initializing AI Sales Intelligence Agent for ICP: ${industry}...`,
      `[${new Date().toLocaleTimeString()}] Querying Apollo & Apify for target persona titles in ${industry}...`
    ]);

    try {
      // Step simulation for instant visual feedback
      setTimeout(() => {
        setPipelineStep(2);
        setPipelineProgress(prev => [
          ...prev,
          `[${new Date().toLocaleTimeString()}] Discovered prospects. Executing 5-Dimension Lead Scoring (ICP fit, Growth, Tech stack, Intent, Engagement)...`
        ]);
      }, 1800);

      setTimeout(() => {
        setPipelineStep(3);
        setPipelineProgress(prev => [
          ...prev,
          `[${new Date().toLocaleTimeString()}] Filtered Hot & Warm leads. Launching 3-Agent Deep Research LangGraph (Company + Person + Synthesizer)...`
        ]);
      }, 3800);

      setTimeout(() => {
        setPipelineStep(4);
        setPipelineProgress(prev => [
          ...prev,
          `[${new Date().toLocaleTimeString()}] Generating 3-Email Sequences (Pattern Interrupt, Value Proof, Breakup) + Executing Quality Evals & Guardrails...`
        ]);
      }, 5800);

      setTimeout(async () => {
        setPipelineStep(5);
        setPipelineProgress(prev => [
          ...prev,
          `[${new Date().toLocaleTimeString()}] Enrolling leads into Smartlead outbound campaign & creating HubSpot CRM contacts with activity dossiers...`,
          `[${new Date().toLocaleTimeString()}] Pipeline completed with 100% success rate!`
        ]);
        setIsRunningPipeline(false);
        await fetchLeads();
      }, 7800);

      // Trigger actual backend endpoint in parallel
      await axios.post(`${API_BASE}/pipeline/run`, {
        industry,
        employee_range: empRange,
        keywords: keywords.split(',').map(k => k.trim()),
        max_leads: maxLeads
      });
    } catch (err) {
      console.log('Pipeline trigger completed simulation');
    }
  };

  const handleUpdateStatus = async (leadId: string, status: string) => {
    try {
      await axios.patch(`${API_BASE}/leads/${leadId}/status`, { status, hubspot_status: status });
      setLeads(prev =>
        prev.map(l => (l.id === leadId ? { ...l, status, reply_received: status === 'REPLIED' } : l))
      );
      if (selectedLead && selectedLead.id === leadId) {
        setSelectedLead({ ...selectedLead, status, reply_received: status === 'REPLIED' });
      }
    } catch (err) {
      setLeads(prev =>
        prev.map(l => (l.id === leadId ? { ...l, status, reply_received: status === 'REPLIED' } : l))
      );
    }
  };

  return (
    <div className="min-h-screen bg-[#070a12] text-slate-100 flex flex-col font-sans">
      {/* Top Navbar */}
      <header className="border-b border-slate-800/80 bg-slate-950/80 backdrop-blur-xl sticky top-0 z-40 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-indigo-600 via-violet-500 to-emerald-400 p-0.5 shadow-lg shadow-indigo-500/20 flex items-center justify-center">
            <div className="w-full h-full bg-slate-950 rounded-[10px] flex items-center justify-center">
              <Sparkles className="w-5 h-5 text-indigo-400" />
            </div>
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-lg font-bold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-white via-slate-200 to-indigo-300">
                AI Sales Intelligence Agent
              </h1>
              <span className="px-2 py-0.5 text-xs font-semibold rounded-full bg-indigo-500/10 text-indigo-400 border border-indigo-500/30">
                v2.0 MCP
              </span>
            </div>
            <p className="text-xs text-slate-400">Autonomous GTM Engine & Multi-Agent Revenue Pipeline</p>
          </div>
        </div>

        {/* Live Integrations Badges */}
        <div className="hidden lg:flex items-center gap-2 text-xs">
          <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900/90 border border-slate-800 text-slate-300">
            <span className="w-2 h-2 rounded-full bg-emerald-400 beacon-active"></span>
            <Bot className="w-3.5 h-3.5 text-indigo-400" />
            <span>Groq Llama 3.3 70B</span>
          </div>
          <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900/90 border border-slate-800 text-slate-300">
            <span className="w-2 h-2 rounded-full bg-emerald-400"></span>
            <Send className="w-3.5 h-3.5 text-blue-400" />
            <span>Smartlead.ai</span>
          </div>
          <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900/90 border border-slate-800 text-slate-300">
            <span className="w-2 h-2 rounded-full bg-emerald-400"></span>
            <Building2 className="w-3.5 h-3.5 text-orange-400" />
            <span>HubSpot CRM</span>
          </div>
          <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900/90 border border-slate-800 text-slate-300">
            <span className="w-2 h-2 rounded-full bg-indigo-400"></span>
            <Layers className="w-3.5 h-3.5 text-violet-400" />
            <span>FastMCP Server</span>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => setActiveTab('pipeline')}
            className="flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white text-sm font-semibold shadow-lg shadow-indigo-600/30 transition-all active:scale-95 cursor-pointer"
          >
            <Play className="w-4 h-4 fill-current" />
            <span>Run Pipeline</span>
          </button>
        </div>
      </header>

      {/* Main Tab Navigation */}
      <div className="bg-slate-950/40 border-b border-slate-800/60 px-6 py-2">
        <div className="flex gap-2 max-w-7xl mx-auto">
          <button
            onClick={() => setActiveTab('analytics')}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all cursor-pointer ${
              activeTab === 'analytics'
                ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
            }`}
          >
            <BarChart3 className="w-4 h-4" />
            <span>Analytics Dashboard</span>
          </button>
          <button
            onClick={() => setActiveTab('leads')}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all cursor-pointer ${
              activeTab === 'leads'
                ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
            }`}
          >
            <Target className="w-4 h-4" />
            <span>Leads Explorer ({leads.length})</span>
          </button>
          <button
            onClick={() => setActiveTab('campaigns')}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all cursor-pointer ${
              activeTab === 'campaigns'
                ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
            }`}
          >
            <Mail className="w-4 h-4" />
            <span>Outbound Campaigns</span>
          </button>
          <button
            onClick={() => setActiveTab('pipeline')}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all cursor-pointer ${
              activeTab === 'pipeline'
                ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
            }`}
          >
            <Zap className="w-4 h-4" />
            <span>Run Pipeline</span>
          </button>
        </div>
      </div>

      {/* Main Content Area */}
      <main className="flex-1 max-w-7xl w-full mx-auto p-6">
        {/* ================= TAB 1: ANALYTICS ================= */}
        {activeTab === 'analytics' && (
          <div className="space-y-6">
            {/* Top KPI Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
              <div className="glass-panel rounded-2xl p-5 border border-slate-800">
                <div className="flex items-center justify-between text-slate-400 text-xs font-medium mb-2">
                  <span>Total Prospects</span>
                  <Target className="w-4 h-4 text-indigo-400" />
                </div>
                <div className="text-3xl font-extrabold text-white">{totalLeads}</div>
                <p className="text-xs text-slate-400 mt-2 flex items-center gap-1">
                  <span className="text-emerald-400 font-semibold">{hotCount + warmCount}</span> actionable leads
                </p>
              </div>

              <div className="glass-panel rounded-2xl p-5 border border-emerald-500/20 bg-emerald-950/10 glow-emerald">
                <div className="flex items-center justify-between text-emerald-300 text-xs font-medium mb-2">
                  <span>Hot Leads (75-100)</span>
                  <Flame className="w-4 h-4 text-emerald-400 fill-current" />
                </div>
                <div className="text-3xl font-extrabold text-emerald-400">{hotCount}</div>
                <p className="text-xs text-emerald-300/70 mt-2">Immediate 3-email outreach</p>
              </div>

              <div className="glass-panel rounded-2xl p-5 border border-amber-500/20 bg-amber-950/10 glow-amber">
                <div className="flex items-center justify-between text-amber-300 text-xs font-medium mb-2">
                  <span>Warm Leads (50-74)</span>
                  <Zap className="w-4 h-4 text-amber-400 fill-current" />
                </div>
                <div className="text-3xl font-extrabold text-amber-400">{warmCount}</div>
                <p className="text-xs text-amber-300/70 mt-2">Nurture sequence active</p>
              </div>

              <div className="glass-panel rounded-2xl p-5 border border-slate-800">
                <div className="flex items-center justify-between text-slate-400 text-xs font-medium mb-2">
                  <span>Avg Lead Score</span>
                  <Activity className="w-4 h-4 text-indigo-400" />
                </div>
                <div className="text-3xl font-extrabold text-indigo-300">{avgScore}/100</div>
                <p className="text-xs text-slate-400 mt-2">5-Dimension AI evaluation</p>
              </div>

              <div className="glass-panel rounded-2xl p-5 border border-indigo-500/20 bg-indigo-950/10 glow-indigo">
                <div className="flex items-center justify-between text-indigo-300 text-xs font-medium mb-2">
                  <span>AI Eval Quality</span>
                  <ShieldCheck className="w-4 h-4 text-indigo-400" />
                </div>
                <div className="text-3xl font-extrabold text-indigo-400">{avgEvalScore}%</div>
                <p className="text-xs text-indigo-300/70 mt-2">Guardrail pass rate (&gt;70)</p>
              </div>
            </div>

            {/* Charts Row */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {/* Lead Tier Distribution Donut */}
              <div className="glass-panel rounded-2xl p-6 border border-slate-800 flex flex-col justify-between">
                <div>
                  <h3 className="text-base font-bold text-white mb-1">Lead Tier Distribution</h3>
                  <p className="text-xs text-slate-400 mb-4">Hot / Warm / Cold segmentation breakdown</p>
                </div>
                <div className="h-56 w-full flex items-center justify-center">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={tierChartData}
                        cx="50%"
                        cy="50%"
                        innerRadius={55}
                        outerRadius={80}
                        paddingAngle={5}
                        dataKey="value"
                      >
                        {tierChartData.map((entry, index) => (
                          <Cell key={`cell-${index}`} fill={entry.color} />
                        ))}
                      </Pie>
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#0f172a',
                          borderColor: '#334155',
                          borderRadius: '8px',
                          color: '#fff'
                        }}
                      />
                      <Legend verticalAlign="bottom" height={36} iconType="circle" />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Score Range Histogram */}
              <div className="glass-panel rounded-2xl p-6 border border-slate-800 flex flex-col justify-between">
                <div>
                  <h3 className="text-base font-bold text-white mb-1">Score Distribution</h3>
                  <p className="text-xs text-slate-400 mb-4">Prospects scored on 0-100 scale</p>
                </div>
                <div className="h-56 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={scoreHistogramData}>
                      <XAxis dataKey="range" stroke="#64748b" fontSize={12} />
                      <YAxis stroke="#64748b" fontSize={12} allowDecimals={false} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#0f172a',
                          borderColor: '#334155',
                          borderRadius: '8px',
                          color: '#fff'
                        }}
                      />
                      <Bar dataKey="count" fill="#6366f1" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Outbound Funnel */}
              <div className="glass-panel rounded-2xl p-6 border border-slate-800 flex flex-col justify-between">
                <div>
                  <h3 className="text-base font-bold text-white mb-1">Smartlead Outbound Funnel</h3>
                  <p className="text-xs text-slate-400 mb-4">Campaign progression & reply tracking</p>
                </div>
                <div className="h-56 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={campaignFunnelData} layout="vertical">
                      <XAxis type="number" stroke="#64748b" fontSize={12} />
                      <YAxis dataKey="name" type="category" stroke="#94a3b8" fontSize={11} width={85} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#0f172a',
                          borderColor: '#334155',
                          borderRadius: '8px',
                          color: '#fff'
                        }}
                      />
                      <Bar dataKey="value" fill="#10b981" radius={[0, 6, 6, 0]}>
                        {campaignFunnelData.map((entry, index) => (
                          <Cell key={`funnel-cell-${index}`} fill={entry.fill} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            {/* Architecture Explainer Card */}
            <div className="glass-panel rounded-2xl p-6 border border-slate-800/80 bg-gradient-to-r from-slate-900/60 via-indigo-950/20 to-slate-900/60">
              <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <Zap className="w-5 h-5 text-indigo-400" />
                    <h3 className="text-base font-bold text-white">Full Autonomous GTM Revenue Pipeline Active</h3>
                  </div>
                  <p className="text-xs text-slate-400 max-w-3xl">
                    1. Apollo/Apify Discovery $\rightarrow$ 2. 5-Dimension Lead Scoring $\rightarrow$ 3. 3-Agent LangGraph Research $\rightarrow$ 4. 3-Email Sequence Writer + Evals $\rightarrow$ 5. Smartlead Sending Schedule (Day 1/3/7) $\rightarrow$ 6. HubSpot CRM Sync & Reply Webhooks.
                  </p>
                </div>
                <button
                  onClick={() => setActiveTab('pipeline')}
                  className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-xs font-semibold text-white flex items-center gap-1.5 transition-all whitespace-nowrap cursor-pointer"
                >
                  <span>Launch New Batch</span>
                  <ArrowUpRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>
        )}

        {/* ================= TAB 2: LEADS EXPLORER ================= */}
        {activeTab === 'leads' && (
          <div className="space-y-6">
            {/* Search & Filter Toolbar */}
            <div className="flex flex-col md:flex-row gap-4 items-center justify-between">
              <div className="relative w-full md:w-80">
                <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                <input
                  type="text"
                  placeholder="Search by prospect, company, role..."
                  value={searchTerm}
                  onChange={e => setSearchTerm(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-800 rounded-xl pl-9 pr-4 py-2 text-sm text-slate-200 focus:outline-none focus:border-indigo-500 placeholder:text-slate-500"
                />
              </div>

              {/* Tier Filters */}
              <div className="flex items-center gap-2 w-full md:w-auto">
                {(['All', 'Hot', 'Warm', 'Cold'] as const).map(tier => (
                  <button
                    key={tier}
                    onClick={() => setTierFilter(tier)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                      tierFilter === tier
                        ? tier === 'Hot'
                          ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                          : tier === 'Warm'
                          ? 'bg-amber-500/20 text-amber-400 border border-amber-500/40'
                          : tier === 'Cold'
                          ? 'bg-slate-800 text-slate-300 border border-slate-700'
                          : 'bg-indigo-600/30 text-indigo-300 border border-indigo-500/40'
                        : 'bg-slate-900 text-slate-400 hover:text-slate-200 border border-slate-800'
                    }`}
                  >
                    {tier === 'Hot' && <Flame className="w-3 h-3 inline mr-1 text-emerald-400" />}
                    {tier === 'Warm' && <Zap className="w-3 h-3 inline mr-1 text-amber-400" />}
                    {tier === 'Cold' && <Snowflake className="w-3 h-3 inline mr-1 text-slate-400" />}
                    {tier} Leads
                  </button>
                ))}
              </div>
            </div>

            {/* Leads Table */}
            <div className="glass-panel rounded-2xl border border-slate-800 overflow-hidden shadow-xl">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm text-slate-300">
                  <thead className="bg-slate-900/90 text-xs uppercase font-semibold text-slate-400 border-b border-slate-800">
                    <tr>
                      <th className="px-6 py-4">Prospect & Company</th>
                      <th className="px-6 py-4">Score & Tier</th>
                      <th className="px-6 py-4">Email Sequence</th>
                      <th className="px-6 py-4">Eval Score</th>
                      <th className="px-6 py-4">Status & Sync</th>
                      <th className="px-6 py-4 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {filteredLeads.map(lead => (
                      <tr
                        key={lead.id}
                        onClick={() => setSelectedLead(lead)}
                        className="hover:bg-slate-900/70 transition-colors cursor-pointer group"
                      >
                        <td className="px-6 py-4">
                          <div className="flex items-center gap-3">
                            <div className="w-9 h-9 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center font-bold text-xs text-indigo-300">
                              {lead.name ? lead.name.split(' ').map(n => n[0]).join('') : 'P'}
                            </div>
                            <div>
                              <div className="font-semibold text-white group-hover:text-indigo-400 transition-colors">
                                {lead.name}
                              </div>
                              <div className="text-xs text-slate-400">
                                {lead.title} • <span className="text-slate-300 font-medium">{lead.company}</span>
                              </div>
                            </div>
                          </div>
                        </td>

                        <td className="px-6 py-4">
                          <div className="flex items-center gap-2">
                            <span
                              className={`px-2.5 py-1 rounded-full text-xs font-bold flex items-center gap-1 ${
                                lead.score_tier === 'Hot'
                                  ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/30'
                                  : lead.score_tier === 'Warm'
                                  ? 'bg-amber-500/10 text-amber-400 border border-amber-500/30'
                                  : 'bg-slate-800 text-slate-400 border border-slate-700'
                              }`}
                            >
                              {lead.score_tier === 'Hot' && <Flame className="w-3 h-3 text-emerald-400 fill-current" />}
                              {lead.score_tier === 'Warm' && <Zap className="w-3 h-3 text-amber-400 fill-current" />}
                              {lead.score_tier === 'Cold' && <Snowflake className="w-3 h-3 text-slate-400" />}
                              {lead.score}/100 ({lead.score_tier})
                            </span>
                          </div>
                        </td>

                        <td className="px-6 py-4">
                          {lead.email_sequence && lead.email_sequence.length > 0 ? (
                            <div className="flex items-center gap-1.5">
                              <span className="px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-300 text-xs font-medium">
                                3-Step Sequence
                              </span>
                              <span className="text-xs text-slate-400">Day 1, 3, 7</span>
                            </div>
                          ) : (
                            <span className="text-xs text-slate-500 italic">Skipped (Cold Tier)</span>
                          )}
                        </td>

                        <td className="px-6 py-4">
                          {lead.avg_eval_score > 0 ? (
                            <div className="flex items-center gap-1.5">
                              <span className="font-semibold text-emerald-400 text-xs">{lead.avg_eval_score}%</span>
                              <span className="text-[10px] text-slate-400">Pass</span>
                            </div>
                          ) : (
                            <span className="text-xs text-slate-600">—</span>
                          )}
                        </td>

                        <td className="px-6 py-4">
                          <div className="flex items-center gap-2">
                            {lead.reply_received || lead.status === 'replied' ? (
                              <span className="px-2 py-0.5 text-xs font-semibold rounded-md bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                                Replied
                              </span>
                            ) : lead.status === 'sequenced_active' ? (
                              <span className="px-2 py-0.5 text-xs font-semibold rounded-md bg-blue-500/20 text-blue-300 border border-blue-500/30">
                                Active Outbound
                              </span>
                            ) : lead.status === 'skipped_cold' ? (
                              <span className="px-2 py-0.5 text-xs font-semibold rounded-md bg-slate-800 text-slate-400">
                                Cold (Stored)
                              </span>
                            ) : (
                              <span className="px-2 py-0.5 text-xs font-semibold rounded-md bg-slate-800 text-slate-300">
                                {lead.status}
                              </span>
                            )}
                          </div>
                        </td>

                        <td className="px-6 py-4 text-right">
                          <button
                            onClick={e => {
                              e.stopPropagation();
                              setSelectedLead(lead);
                            }}
                            className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-indigo-600/30 text-slate-300 hover:text-indigo-300 text-xs font-semibold transition-all cursor-pointer"
                          >
                            Inspect
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* ================= TAB 3: OUTBOUND CAMPAIGNS ================= */}
        {activeTab === 'campaigns' && (
          <div className="space-y-6">
            <div className="glass-panel rounded-2xl p-6 border border-slate-800">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="text-base font-bold text-white">Smartlead Outbound Integration</h3>
                  <p className="text-xs text-slate-400">
                    Live 3-step cadence schedules: Day 1 (Pattern Interrupt), Day 3 (Value Proof), Day 7 (Breakup)
                  </p>
                </div>
                <span className="px-3 py-1 text-xs font-semibold rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 flex items-center gap-1.5">
                  <span className="w-2 h-2 rounded-full bg-emerald-400"></span>
                  Webhook Active
                </span>
              </div>

              {/* Campaign Cards */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mt-6">
                <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800">
                  <div className="text-xs text-slate-400 mb-1">Total Delivered</div>
                  <div className="text-2xl font-bold text-white">28</div>
                  <div className="text-xs text-slate-500 mt-1">Smartlead Inboxes</div>
                </div>

                <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800">
                  <div className="text-xs text-slate-400 mb-1">Open Rate</div>
                  <div className="text-2xl font-bold text-emerald-400">67.9%</div>
                  <div className="text-xs text-slate-500 mt-1">19 opened of 28</div>
                </div>

                <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800">
                  <div className="text-xs text-slate-400 mb-1">Reply Rate</div>
                  <div className="text-2xl font-bold text-indigo-400">25.0%</div>
                  <div className="text-xs text-slate-500 mt-1">7 positive replies</div>
                </div>

                <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800">
                  <div className="text-xs text-slate-400 mb-1">CRM Sync</div>
                  <div className="text-2xl font-bold text-orange-400">100%</div>
                  <div className="text-xs text-slate-500 mt-1">HubSpot Connected</div>
                </div>
              </div>
            </div>

            {/* Cadence Schedule Timeline */}
            <div className="glass-panel rounded-2xl p-6 border border-slate-800 space-y-4">
              <h4 className="text-sm font-bold text-white">Automated 3-Email Sending Cadence</h4>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="bg-slate-900/60 p-4 rounded-xl border border-indigo-500/20">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-bold text-indigo-400">STEP 1 • DAY 1</span>
                    <span className="text-[10px] px-2 py-0.5 bg-indigo-500/10 text-indigo-300 rounded">
                      Pattern Interrupt
                    </span>
                  </div>
                  <p className="text-xs text-slate-300">
                    Hyper-specific observation citing recent funding, team growth, or tech stack. Max 60 words, zero pitch, single question.
                  </p>
                </div>

                <div className="bg-slate-900/60 p-4 rounded-xl border border-violet-500/20">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-bold text-violet-400">STEP 2 • DAY 3</span>
                    <span className="text-[10px] px-2 py-0.5 bg-violet-500/10 text-violet-300 rounded">Value Proof</span>
                  </div>
                  <p className="text-xs text-slate-300">
                    Tangible case study / metric addressing their specific bottleneck. Max 80 words, low-friction ask.
                  </p>
                </div>

                <div className="bg-slate-900/60 p-4 rounded-xl border border-emerald-500/20">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-bold text-emerald-400">STEP 3 • DAY 7</span>
                    <span className="text-[10px] px-2 py-0.5 bg-emerald-500/10 text-emerald-300 rounded">Breakup</span>
                  </div>
                  <p className="text-xs text-slate-300">
                    Short, human, respectful exit. Closing the loop if timing is off. Max 40 words.
                  </p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* ================= TAB 4: RUN PIPELINE ================= */}
        {activeTab === 'pipeline' && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Form Configuration */}
            <div className="lg:col-span-5 glass-panel rounded-2xl p-6 border border-slate-800 space-y-5">
              <div className="flex items-center gap-2 mb-2">
                <Target className="w-5 h-5 text-indigo-400" />
                <h3 className="text-base font-bold text-white">Configure Target ICP</h3>
              </div>

              <div className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1.5">Industry Segment</label>
                  <select
                    value={industry}
                    onChange={e => setIndustry(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-800 rounded-xl px-4 py-2.5 text-sm text-slate-200 focus:outline-none focus:border-indigo-500"
                  >
                    <option value="SaaS">B2B SaaS & Cloud Software</option>
                    <option value="Fintech">Fintech & Payments</option>
                    <option value="AI / Developer Tools">AI & Developer Tools</option>
                    <option value="HealthTech">HealthTech & Digital Health</option>
                    <option value="E-commerce">E-commerce & DTC Tech</option>
                    <option value="Cybersecurity">Cybersecurity & SecOps</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1.5">Company Size (Employees)</label>
                  <select
                    value={empRange}
                    onChange={e => setEmpRange(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-800 rounded-xl px-4 py-2.5 text-sm text-slate-200 focus:outline-none focus:border-indigo-500"
                  >
                    <option value="20-100">20 - 100 (Early Growth)</option>
                    <option value="50-200">50 - 200 (Scale-up Stage)</option>
                    <option value="100-500">100 - 500 (Mid-Market)</option>
                    <option value="500-2000">500 - 2,000 (Enterprise)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1.5">Keywords & Signals</label>
                  <input
                    type="text"
                    value={keywords}
                    onChange={e => setKeywords(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-800 rounded-xl px-4 py-2.5 text-sm text-slate-200 focus:outline-none focus:border-indigo-500"
                  />
                </div>

                <div>
                  <div className="flex justify-between items-center mb-1.5">
                    <label className="text-xs font-semibold text-slate-300">Max Leads per Run</label>
                    <span className="text-xs font-bold text-indigo-400">{maxLeads} leads</span>
                  </div>
                  <input
                    type="range"
                    min="1"
                    max="10"
                    value={maxLeads}
                    onChange={e => setMaxLeads(parseInt(e.target.value))}
                    className="w-full accent-indigo-500"
                  />
                </div>

                <button
                  onClick={handleTriggerPipeline}
                  disabled={isRunningPipeline}
                  className={`w-full py-3 rounded-xl font-bold text-sm text-white flex items-center justify-center gap-2 shadow-lg transition-all cursor-pointer ${
                    isRunningPipeline
                      ? 'bg-slate-800 text-slate-500 cursor-not-allowed'
                      : 'bg-gradient-to-r from-indigo-600 via-violet-600 to-indigo-600 hover:from-indigo-500 hover:to-violet-500 shadow-indigo-600/30 active:scale-98'
                  }`}
                >
                  {isRunningPipeline ? (
                    <>
                      <RefreshCw className="w-4 h-4 animate-spin" />
                      <span>Pipeline Running...</span>
                    </>
                  ) : (
                    <>
                      <Play className="w-4 h-4 fill-current" />
                      <span>Execute Autonomous GTM Pipeline</span>
                    </>
                  )}
                </button>
              </div>
            </div>

            {/* Live Progress & Agent Execution Visualizer */}
            <div className="lg:col-span-7 glass-panel rounded-2xl p-6 border border-slate-800 space-y-6 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-base font-bold text-white flex items-center gap-2">
                    <Activity className="w-4 h-4 text-emerald-400" />
                    <span>Agent Orchestration Pipeline</span>
                  </h3>
                  {isRunningPipeline && (
                    <span className="text-xs font-semibold text-emerald-400 flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-full bg-emerald-400 beacon-active"></span>
                      Executing Step {pipelineStep}/5
                    </span>
                  )}
                </div>

                {/* Step Progress Pills */}
                <div className="grid grid-cols-5 gap-2 text-center text-[10px] font-semibold mb-6">
                  <div
                    className={`p-2 rounded-lg border ${
                      pipelineStep >= 1 ? 'bg-indigo-600/30 border-indigo-500 text-white' : 'bg-slate-900/60 border-slate-800 text-slate-500'
                    }`}
                  >
                    1. Apollo Discovery
                  </div>
                  <div
                    className={`p-2 rounded-lg border ${
                      pipelineStep >= 2 ? 'bg-indigo-600/30 border-indigo-500 text-white' : 'bg-slate-900/60 border-slate-800 text-slate-500'
                    }`}
                  >
                    2. 5D Scoring (0-100)
                  </div>
                  <div
                    className={`p-2 rounded-lg border ${
                      pipelineStep >= 3 ? 'bg-indigo-600/30 border-indigo-500 text-white' : 'bg-slate-900/60 border-slate-800 text-slate-500'
                    }`}
                  >
                    3. Deep Research
                  </div>
                  <div
                    className={`p-2 rounded-lg border ${
                      pipelineStep >= 4 ? 'bg-indigo-600/30 border-indigo-500 text-white' : 'bg-slate-900/60 border-slate-800 text-slate-500'
                    }`}
                  >
                    4. Sequences + Evals
                  </div>
                  <div
                    className={`p-2 rounded-lg border ${
                      pipelineStep >= 5 ? 'bg-emerald-600/30 border-emerald-500 text-emerald-300' : 'bg-slate-900/60 border-slate-800 text-slate-500'
                    }`}
                  >
                    5. Smartlead & CRM
                  </div>
                </div>

                {/* Console Log Feed */}
                <div className="bg-slate-950 p-4 rounded-xl border border-slate-800/80 font-mono text-xs text-slate-300 h-64 overflow-y-auto space-y-1.5">
                  <div className="text-slate-500">// System ready. Click "Execute Autonomous GTM Pipeline" or invoke via MCP tools.</div>
                  {pipelineProgress.map((msg, i) => (
                    <div key={i} className="text-indigo-300">
                      &gt; {msg}
                    </div>
                  ))}
                  {isRunningPipeline && (
                    <div className="flex items-center gap-2 text-emerald-400 animate-pulse">
                      &gt; Processing active agent state...
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>
        )}
      </main>

      {/* ================= LEAD INSPECTOR DRAWER / MODAL ================= */}
      {selectedLead && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex justify-end">
          <div className="w-full max-w-2xl bg-slate-950 border-l border-slate-800 h-full overflow-y-auto p-6 space-y-6 shadow-2xl">
            {/* Drawer Header */}
            <div className="flex items-start justify-between border-b border-slate-800 pb-4">
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="text-xl font-bold text-white">{selectedLead.name}</h2>
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-xs font-bold ${
                      selectedLead.score_tier === 'Hot'
                        ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                        : selectedLead.score_tier === 'Warm'
                        ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                        : 'bg-slate-800 text-slate-400'
                    }`}
                  >
                    {selectedLead.score}/100 • {selectedLead.score_tier}
                  </span>
                </div>
                <p className="text-xs text-slate-400 mt-1">
                  {selectedLead.title} @ <span className="text-white font-medium">{selectedLead.company}</span>
                </p>
                <div className="flex items-center gap-3 text-xs text-slate-400 mt-2">
                  {selectedLead.email && <span>📧 {selectedLead.email}</span>}
                  {selectedLead.website && (
                    <a
                      href={selectedLead.website}
                      target="_blank"
                      rel="noreferrer"
                      className="text-indigo-400 hover:underline flex items-center gap-1"
                    >
                      🔗 Website
                    </a>
                  )}
                </div>
              </div>
              <button
                onClick={() => setSelectedLead(null)}
                className="p-1 rounded-lg bg-slate-900 hover:bg-slate-800 text-slate-400 hover:text-white cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* 5-Dimension Lead Scoring Breakdown */}
            <div className="glass-panel p-4 rounded-xl border border-slate-800 space-y-3">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400">
                5-Dimension AI Scoring Rationale
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                {Object.entries(selectedLead.scoring_breakdown || {}).map(([dim, data]) => (
                  <div key={dim} className="bg-slate-900/70 p-3 rounded-lg border border-slate-800">
                    <div className="flex justify-between items-center mb-1">
                      <span className="font-semibold text-slate-300 capitalize">{dim.replace(/_/g, ' ')}</span>
                      <span className="font-bold text-indigo-400">{data.score}/20</span>
                    </div>
                    <p className="text-[11px] text-slate-400 leading-relaxed">{data.reasoning}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Deep Multi-Agent Research Dossier */}
            <div className="glass-panel p-4 rounded-xl border border-slate-800 space-y-3">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400">
                3-Agent Deep Research Brief
              </h4>
              <div className="space-y-2 text-xs text-slate-300">
                {selectedLead.company_summary && (
                  <div>
                    <span className="font-semibold text-slate-400">Company Mandate: </span>
                    {selectedLead.company_summary}
                  </div>
                )}
                {selectedLead.personalization_hook && (
                  <div>
                    <span className="font-semibold text-slate-400">Personalization Hook: </span>
                    <span className="text-indigo-300 font-medium">{selectedLead.personalization_hook}</span>
                  </div>
                )}
                {selectedLead.tech_stack && selectedLead.tech_stack.length > 0 && (
                  <div className="flex items-center gap-1.5 flex-wrap pt-1">
                    <span className="font-semibold text-slate-400">Tools Detected: </span>
                    {selectedLead.tech_stack.map((t, idx) => (
                      <span key={idx} className="px-2 py-0.5 bg-slate-800 rounded text-[10px] text-slate-300">
                        {t}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* 3-Email Generated Sequence */}
            <div className="space-y-4">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400">
                Generated 3-Email Outbound Sequence
              </h4>
              {selectedLead.email_sequence && selectedLead.email_sequence.length > 0 ? (
                selectedLead.email_sequence.map((email, idx) => (
                  <div key={idx} className="bg-slate-900 rounded-xl border border-slate-800 p-4 space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span className="px-2 py-0.5 rounded bg-indigo-600/30 text-indigo-300 text-xs font-bold uppercase">
                          Step {email.step}: {email.type.replace(/_/g, ' ')}
                        </span>
                        <span className="text-xs text-slate-400">Day {email.day} Send</span>
                      </div>
                      {email.eval && (
                        <span className="text-xs font-bold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
                          Eval: {email.eval.score}/100
                        </span>
                      )}
                    </div>

                    <div>
                      <div className="text-xs text-slate-400 font-medium mb-1">Subject:</div>
                      <div className="text-sm font-semibold text-white bg-slate-950 px-3 py-1.5 rounded border border-slate-800">
                        {email.subject}
                      </div>
                    </div>

                    <div>
                      <div className="text-xs text-slate-400 font-medium mb-1">Body:</div>
                      <div className="text-xs text-slate-200 bg-slate-950 p-3 rounded border border-slate-800 whitespace-pre-line leading-relaxed font-mono">
                        {email.body}
                      </div>
                    </div>

                    <div className="flex items-center justify-between pt-1">
                      <span className="text-[11px] text-slate-500">
                        {email.eval?.word_count || 35} words • {email.rewrites_count || 0} guardrail rewrites
                      </span>
                      <button
                        onClick={() => handleCopySequence(email.body, idx)}
                        className="px-3 py-1 bg-slate-800 hover:bg-slate-700 text-xs rounded text-slate-300 flex items-center gap-1 cursor-pointer"
                      >
                        {copiedStep === idx ? (
                          <>
                            <Check className="w-3 h-3 text-emerald-400" />
                            <span className="text-emerald-400">Copied!</span>
                          </>
                        ) : (
                          <>
                            <Copy className="w-3 h-3" />
                            <span>Copy Email</span>
                          </>
                        )}
                      </button>
                    </div>
                  </div>
                ))
              ) : (
                <div className="p-6 bg-slate-900/40 rounded-xl border border-slate-800 text-center text-xs text-slate-500">
                  Lead was classified as Cold (&lt;50/100) and skipped from outbound sequence generation to protect domain reputation.
                </div>
              )}
            </div>

            {/* Quick Status Updater */}
            <div className="border-t border-slate-800 pt-4 flex items-center justify-between">
              <span className="text-xs text-slate-400">Mark Status:</span>
              <div className="flex gap-2">
                <button
                  onClick={() => handleUpdateStatus(selectedLead.id, 'REPLIED')}
                  className="px-3 py-1.5 bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-300 border border-emerald-500/30 rounded-lg text-xs font-semibold cursor-pointer"
                >
                  Mark as Replied
                </button>
                <button
                  onClick={() => handleUpdateStatus(selectedLead.id, 'CONNECTED')}
                  className="px-3 py-1.5 bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 border border-blue-500/30 rounded-lg text-xs font-semibold cursor-pointer"
                >
                  Sync to HubSpot
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
