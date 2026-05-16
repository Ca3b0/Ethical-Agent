# EthosAgent — Project Structure

```
ethical-agent/
├── backend/
│   ├── main.py                  # FastAPI app entry point
│   ├── config.py                # Env vars, API keys, model settings
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── orchestrator.py      # Runs full pipeline, coordinates agents
│   │   ├── trend_agent.py       # Fetches & ranks live content
│   │   ├── ethics_agent.py      # Bias/ragebait/risk scoring via Nemotron
│   │   ├── content_agent.py     # Rewrites content, generates captions
│   │   ├── memory_agent.py      # Reads/writes persistent memory (SQLite)
│   │   └── report_agent.py      # Builds dashboard summaries & reports
│   ├── tools/
│   │   ├── reddit_tool.py       # Reddit RSS scraper
│   │   ├── news_tool.py         # News RSS scraper
│   │   └── jobs_tool.py         # Public job posting scraper
│   ├── models/
│   │   └── schemas.py           # Pydantic models for API I/O
│   ├── db/
│   │   └── memory.db            # SQLite database (auto-created)
│   └── requirements.txt
│
├── frontend/
│   ├── package.json
│   ├── src/
│   │   ├── main.jsx
│   │   ├── App.jsx
│   │   ├── api/
│   │   │   └── client.js        # Axios API client
│   │   ├── components/
│   │   │   ├── TrendFeed.jsx    # Live trending content cards
│   │   │   ├── EthicsScore.jsx  # Bias/risk score display
│   │   │   ├── ContentPanel.jsx # Rewritten content + captions
│   │   │   ├── MemoryLog.jsx    # Historical analyses
│   │   │   └── ReportView.jsx   # Full report view
│   │   └── pages/
│   │       └── Dashboard.jsx    # Main dashboard layout
│   └── index.html
│
├── nemo_claw/
│   └── policy.yaml              # NemoClaw guardrail policies
│
├── docker-compose.yml
└── README.md
```
