# AI Sales Intelligence Agent 🚀
### Autonomous GTM Revenue Pipeline with 5-Dimension Lead Scoring, Multi-Agent LangGraph Research, 3-Step Outbound Sequences, Smartlead Automation & MCP Server

---

## 🌟 Overview

The **AI Sales Intelligence Agent** is an enterprise-grade autonomous revenue engine designed for GTM and AI Engineering workflows. Unlike basic single-prompt chatbots, this system executes an end-to-end sales prospecting lifecycle:

1. **ICP Lead Discovery**: Queries Apollo + Apify for target buyer personas, enriching with technographic and buying intent signals.
2. **5-Dimension Lead Scoring (0-100)**: Evaluates ICP Fit, Company Growth Signals, Tech Stack Match, Buying Intent, and Engagement Potential with structured JSON rationales. Segregates leads into **Hot (75-100)**, **Warm (50-74)**, and **Cold (0-49)** tiers.
3. **Multi-Agent Deep Research (LangGraph)**: Orchestrates 3 specialized agents in sequence:
   - `Company Researcher Agent`: Analyzes website, product portfolio, target customers, and tech stack.
   - `Person Researcher Agent`: Profiles prospect mandate, priorities, role seniority, and psychographics.
   - `Synthesizer Agent`: Assembles a unified sales intelligence dossier, pinpointing the optimal angle and personalized hooks.
4. **3-Email Sequence Writer + Evals & Guardrails**: Drafts high-converting 3-email cadences:
   - **Email 1 (Day 1)**: Pattern interrupt ($<60$ words, specific observation, zero pitch, single question).
   - **Email 2 (Day 3)**: Value proof ($<80$ words, peer outcome / metric, soft CTA).
   - **Email 3 (Day 7)**: Breakup email ($<40$ words, direct, respectful exit).
   - **AI Eval Judge & Auto-Rewrite Guardrails**: Tests length, personalization, and CTA clarity ($0-100$). Auto-triggers up to 2 iterative rewrites if score $<70$.
5. **Smartlead Outbound Integration**: Creates campaigns, attaches 3-email sequences, schedules sends (Day 1, 3, 7), and processes reply webhooks.
6. **HubSpot CRM Sync**: Creates contacts, logs complete sequence notes with intel briefs, and updates statuses (`NEW` $\rightarrow$ `CONNECTED` $\rightarrow$ `REPLIED`).
7. **FastMCP Server**: Exposes 5 MCP tools so Claude Desktop, Cursor, and any MCP-compatible AI agent can trigger or query the pipeline directly.
8. **Modern React / Vite / TypeScript Dashboard**: Real-time analytics, lead scoring distribution, sequence preview drawer, campaign funnel charts, and interactive ICP runner.

---

## 🏗️ Architecture

```mermaid
graph TD
    User([User / MCP Client / Frontend]) -->|Trigger Pipeline / MCP Tool| API[FastAPI / FastMCP Server]
    API --> Pipeline[Pipeline Orchestrator]
    Pipeline --> Discovery[Lead Discovery Agent - Apollo / Apify]
    Discovery --> Scorer[Lead Scoring Agent - 5 Dimensions 0-100]
    Scorer -->|Cold < 50| DBStore[(Database - Cold Stored & Skipped)]
    Scorer -->|Hot >= 75 or Warm >= 50| Research[Deep Research Graph - LangGraph]
    
    subgraph Deep Research Multi-Agent Graph
        Research --> CompRes[Agent 1: Company Researcher]
        CompRes --> PersRes[Agent 2: Person Researcher]
        PersRes --> Synth[Agent 3: Synthesizer]
    end
    
    Synth --> Writer[Sequence Writer Agent - 3-Email Cadence]
    Writer --> Eval[Eval Agent & Quality Judge]
    Eval -->|Score < 70| Rewrite[Auto-Rewrite Guardrail Max 2]
    Rewrite --> Eval
    Eval -->|Score >= 70| Integrations[Outbound & CRM Sync]
    
    subgraph Outbound & CRM Integrations
        Integrations --> Smartlead[Smartlead API - Campaign & Schedule]
        Integrations --> HubSpot[HubSpot CRM - Contacts, Notes & Status]
    end
    
    Integrations --> DB[(PostgreSQL / SQLite Database)]
    Smartlead -->|Reply Webhook| WebhookEndpoint[FastAPI Webhook Handler]
    WebhookEndpoint -->|Status CONNECTED| HubSpot
    WebhookEndpoint -->|Status REPLIED| DB
```

---

## 🛠️ Tech Stack

- **Backend**: Python 3.11+, FastAPI, LangGraph, LangChain, SQLAlchemy, Pydantic, httpx, BeautifulSoup4
- **LLM Engine**: Groq (`llama-3.3-70b-versatile` & `llama-3.1-8b-instant`)
- **Protocol**: FastMCP (Model Context Protocol server)
- **CRM & Outbound**: HubSpot API, Smartlead.ai API, Hunter.io API
- **Data Scraping**: Apify Client (Apollo Scraper), Requests/HTTPX
- **Database**: PostgreSQL / SQLite
- **Frontend**: React 18, TypeScript, Vite, Recharts, Lucide Icons, Tailwind CSS
- **Testing**: Pytest (Unit & Integration tests)
- **Containerization**: Docker, Docker Compose

---

## 📁 Repository Structure

```
salesintelligence/
├── backend/
│   ├── agents/
│   │   ├── discovery_agent.py      # Lead discovery with Apollo & technographics
│   │   ├── scoring_agent.py        # 5-dimension lead scoring (0-100, Hot/Warm/Cold)
│   │   ├── research_agent.py       # 3-agent LangGraph deep research workflow
│   │   ├── sequence_writer.py      # 3-email sequence generator
│   │   └── eval_agent.py           # Evaluation judge & auto-rewrite guardrails
│   ├── api/
│   │   └── routes.py               # REST API & Smartlead webhook endpoints
│   ├── core/
│   │   ├── config.py               # Settings & API keys
│   │   ├── database.py             # SQLAlchemy models (Lead, Campaign, JobRun)
│   │   ├── pipeline.py             # Full pipeline orchestrator
│   │   └── scraper.py              # Clean web scraping utilities
│   ├── integrations/
│   │   ├── hubspot.py              # HubSpot CRM contact & note sync
│   │   ├── smartlead.py            # Smartlead campaign & sequence automation
│   │   └── hunter.py               # Hunter.io email lookup fallback
│   ├── mcp/
│   │   └── server.py               # FastMCP Server with 5 tools
│   ├── main.py                     # FastAPI application entrypoint
│   └── requirements.txt
├── frontend/
│   └── dashboard/                  # React + TypeScript + Vite + Recharts UI
├── tests/
│   └── test_agents.py              # Comprehensive Pytest test suite
├── Dockerfile
├── docker-compose.yml
├── .env
├── .gitignore
└── README.md
```

---

## ⚡ Quickstart Guide

### 1. Prerequisites & Environment Setup
Create a `.env` file in the project root:
```env
GROQ_API_KEY=gsk_your_groq_api_key
APIFY_API_KEY=apify_api_your_key
HUBSPOT_API_KEY=pat-na2-your_hubspot_token
HUNTER_API_KEY=your_hunter_key
SMARTLEAD_API_KEY=your_smartlead_api_key
DATABASE_URL=sqlite:///./salesintelligence.db
PORT=8000
```

### 2. Install Dependencies
```bash
# Python backend
pip install -r backend/requirements.txt

# React frontend
cd frontend/dashboard
npm install
```

### 3. Run Backend API Server
```bash
python backend/main.py
```
*API available at `http://localhost:8000` | Interactive Swagger Docs at `http://localhost:8000/docs`*

### 4. Run React Dashboard
```bash
cd frontend/dashboard
npm run dev
```
*Dashboard opens at `http://localhost:3000`*

### 5. Run FastMCP Server (for Claude Desktop / Cursor)
```bash
python backend/mcp/server.py
```

### 6. Run Test Suite
```bash
pytest tests/ -v
```

---

## 🤖 MCP Server Tools

The platform provides 5 MCP tools ready for Claude Desktop / Cursor:

| Tool | Parameters | Description |
|---|---|---|
| `run_pipeline` | `industry`, `employee_range`, `max_leads` | Executes the entire pipeline and returns structured execution summary |
| `score_lead` | `name`, `title`, `company`, `website`, `technographics`, `intent_signals` | Evaluates a single lead across 5 dimensions with score ($0-100$) and reasoning |
| `get_hot_leads` | `limit` | Returns highest-priority Hot leads with full 3-email sequences |
| `get_campaign_stats` | `campaign_id` | Fetches open rate, reply rate, and delivery statistics from Smartlead |
| `update_lead_status` | `lead_id`, `status` | Updates lead lifecycle status simultaneously in DB and HubSpot CRM |

---

## 📊 5-Dimension Lead Scoring Model

| Dimension | Points | Evaluation Focus |
|---|---|---|
| **ICP Fit** | 0 - 20 | Persona match (VP Sales, Head of RevOps, CRO) & company size |
| **Growth Signals** | 0 - 20 | Hiring velocity, recent funding rounds, team expansion |
| **Tech Stack Match** | 0 - 20 | Complementary tools (Salesforce, HubSpot, Segment, AWS) |
| **Intent Signals** | 0 - 20 | Active outbound scaling, LinkedIn discussions, pain indicators |
| **Engagement Potential** | 0 - 20 | Decision-maker authority, budget ownership |

**Tier Thresholds:**
- 🔥 **Hot Lead (75 - 100)**: Immediate deep research + 3-email sequence generated + Smartlead enrollment.
- ⚡ **Warm Lead (50 - 74)**: Nurture research + sequenced + enrolled.
- ❄️ **Cold Lead (0 - 49)**: Stored in database with audit justification; skipped from outreach to protect domain reputation.

---

## 🧪 Verification & Testing Results

```bash
tests/test_agents.py::test_scoring_returns_valid_tier PASSED             [ 20%]
tests/test_agents.py::test_eval_catches_bad_email PASSED                 [ 40%]
tests/test_agents.py::test_guardrail_triggers_valid_sequence PASSED      [ 60%]
tests/test_agents.py::test_deep_research_graph_state PASSED              [ 80%]
tests/test_agents.py::test_database_persistence PASSED                   [100%]

======================== 5 passed in 30.80s ========================
```

---

## 💼 Resume Bullets

```
AI Sales Intelligence Agent | Python, LangGraph, FastAPI, Groq, FastMCP, Smartlead, HubSpot, PostgreSQL, React
• Built an autonomous multi-agent sales intelligence platform: ICP discovery via Apollo/Apify -> 5-dimension AI lead scoring (0-100, Hot/Warm/Cold tiering) -> 3-agent LangGraph deep research graph -> 3-step personalized cold email sequence generation -> Smartlead campaign automation and HubSpot CRM synchronization.
• Engineered Model Context Protocol (MCP) server exposing 5 tools (run_pipeline, score_lead, get_hot_leads, get_campaign_stats, update_lead_status), enabling Claude Desktop and Cursor to invoke live GTM workflows directly.
• Implemented output quality evaluation suite & self-healing guardrail loop on all generated emails; auto-triggers rewrites for sub-70 quality scores, optimizing personalization depth, CTA clarity, and word count constraints.
• Developed full FastAPI REST backend (10 endpoints) with Smartlead reply webhooks alongside a dark-themed React/TypeScript dashboard featuring Recharts analytics, lead scoring radar breakdown, and sequence preview drawer.
```
