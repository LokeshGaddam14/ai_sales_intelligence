# AI Sales Intelligence Agent

A multi-agent pipeline that finds B2B leads, scores them, researches each company from its own website, and drafts a 3-email outreach sequence. It stops for human review before anything is sent.

It also exposes the pipeline as an MCP server, so Claude Desktop or Cursor can run it as tools.

> Status: a working prototype I built to learn agent orchestration, not a production system. No customers use it. The "Known gaps" section lists what is missing.

## What it does

```
discover leads (Apollo via Apify)
   -> find email (Hunter.io, if missing)
   -> score lead (Hot / Warm / Cold)               Cold leads are stored and skipped
   -> research (LangGraph, 3 agents)               stops early if the website cannot be read
   -> write 3-email sequence + rule-based checks   one rewrite pass, then flagged for review
   -> HUMAN REVIEW  (default)                      nothing is pushed to a campaign
   -> optional push to Instantly + HubSpot sync    only with AUTO_PUSH_TO_CAMPAIGN=true
```

Lead statuses you will see: `ready_for_review`, `needs_review` (an email failed its checks), `research_failed`, `skipped_cold`, `sequenced_active` (pushed), `error`.

## Design decisions

- **No invented data.** Apollo's people search returns name, title, company and website. It does not return tech stack or buying intent, so those fields stay empty instead of being guessed, and the scorer treats empty as "no data".
- **Scoring is honest about missing inputs.** Five dimensions, 0-20 each. A dimension is only scored if there is real input for it. With plain Apollo data, two are scorable (ICP fit, seniority); the other three are marked unavailable and left out of the total. The total is computed in code from the dimension scores, never taken from the model's own arithmetic. If the model fails or returns bad output, a deterministic title-based heuristic scores the lead and the breakdown says `scored_by: heuristic`.
- **The research graph can stop.** It is a real conditional graph, not a straight chain: if the website cannot be scraped or the model's output is unusable, it ends with `research_ok=False` and the lead is marked `research_failed`. There is no fallback text, so emails are never written from made-up context.
- **No model-invented proof points.** Email 2 may cite one result, and only the one you set in `SENDER_PROOF_POINT`. If it is empty, the writer is told to make no result claim and to describe what it would build instead.
- **Rule-based email checks.** `eval_agent.py` scores length, absence of generic phrases, and a single clear call to action. These are string rules, not an LLM judge. They catch bloated generic emails; they do not verify factual accuracy.
- **Review gate by default.** `AUTO_PUSH_TO_CAMPAIGN` is off. A placeholder campaign id from a failed Instantly call is never reported as a successful push.

## Stack

Python, FastAPI, LangGraph, LangChain (Groq), SQLAlchemy (SQLite or Postgres), FastMCP, React + TypeScript + Vite dashboard, Docker. Model is set by `GROQ_MODEL` (default `openai/gpt-oss-120b`).

## MCP tools

`run_pipeline`, `score_lead`, `get_hot_leads_tool`, `get_campaign_stats_tool`, `update_lead_status_tool` (see `backend/mcp/server.py`).

## Run it

```bash
cp .env.example .env          # add GROQ_API_KEY at minimum
pip install -r backend/requirements.txt
python backend/main.py        # API on :8000, docs at /docs
python backend/mcp/server.py  # MCP server
cd frontend/dashboard && npm install && npm run dev
```

Without `APIFY_API_KEY` there is no lead source. Set `DEMO_MODE=true` to run on clearly flagged fictional leads.

## Tests

```bash
pip install pytest
pytest -q
```

Current result: `32 passed, 1 skipped`. The tests run offline with a fake chat model. They cover the scoring rules, the research graph's early stop, the no-invented-data guarantees, the sequence checks, and the review gate. One live test against the real Groq API is skipped unless you run `RUN_LIVE_TESTS=1 pytest tests/test_live_smoke.py`.

## Known gaps

- **The API has no authentication and CORS is open.** Do not expose a deployed instance to the internet as-is.
- **No measured accuracy.** I have not checked scores or research quality against labeled data, so Hot/Warm/Cold is a ranking aid, not a validated prediction.
- **Lead sources are thin.** Apollo (through a third-party Apify actor that can change or break) is the only one. Tech stack and intent signals would need a real source such as BuiltWith or a funding feed.
- **Sending is not tested end to end.** The pipeline's calls to Instantly and HubSpot are tested against fakes; the integration modules themselves have no tests and have not been run against live accounts. A Smartlead client exists in `integrations/smartlead.py` but the pipeline does not use it.
- **The email checks are rules, not judgment**, as described above.
- Logging is inconsistent: the scoring and research agents use the `logging` module, the rest still use `print`.
- Scraping Apollo through a third party may breach Apollo's terms. Check them before real use.
