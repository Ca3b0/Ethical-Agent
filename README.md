# EthosAgent 🛡️⚖️
### Autonomous Ethical Content Analysis & Rewriting System
**Built with NVIDIA Nemotron · Secured by NemoClaw · NVIDIA x ASUS Hackathon 2025**

---

## What It Does

EthosAgent is a fully autonomous multi-agent AI system that:
1. **Collects** live content from Reddit, news RSS feeds, and job postings
2. **Detects** harmful bias (sexism, racism, ragebait, stereotypes, exclusionary language)
3. **Scores** each item with an ethics risk score via NVIDIA Nemotron
4. **Rewrites** flagged content with inclusive, accurate alternatives
5. **Generates** social media captions, hashtags, and script hooks
6. **Persists** all analyses to memory for historical dashboard
7. **Summarizes** findings with AI-generated executive reports
8. **Enforces** all of the above inside a **NemoClaw policy sandbox**

---

## NemoClaw Integration (Bonus Track)

All Nemotron LLM calls run inside NemoClaw with these active guardrails:
- **Content safety** — blocks hate speech, discrimination, graphic content
- **Privacy** — detects and redacts PII in prompts/outputs
- **Prompt injection defense** — blocks jailbreak attempts
- **Topic restriction** — keeps agent on-task (no scope creep)
- **Output validation** — enforces JSON schema integrity
- **Audit logging** — every call logged with hash, model, latency

See `nemo_claw/policy.yaml` for the full policy definition.

---

## Architecture

```
Live Data Sources (Reddit / News RSS / Job Posts)
        ↓
   [Trend Agent]     — collects & deduplicates content
        ↓
  [Ethics Agent]     — Nemotron: bias/ragebait/risk scoring
        ↓
[Content Agent]      — Nemotron: rewrites + captions + hashtags
   ↙         ↘
[Memory Agent]  [Report Agent]
        ↓
  FastAPI Backend
        ↓
  React Dashboard
```

All agents within NemoClaw sandbox.

---

## Quick Start

### 1. Get your NVIDIA API key
Go to https://build.nvidia.com → sign up → create API key

### 2. Backend setup
```bash
cd backend
pip install -r requirements.txt

# Create .env file
echo "NVIDIA_API_KEY=nvapi-your-key-here" > .env
echo "NEMOCLAW_ENABLED=true" >> .env

# Create db directory
mkdir -p db

# Start the server
uvicorn main:app --reload --port 8000
```

### 3. Frontend setup
```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| POST | `/api/run` | Run full pipeline |
| GET | `/api/results` | Last pipeline results |
| GET | `/api/history` | Memory history (persistent) |
| GET | `/api/report` | Aggregated report stats |
| POST | `/api/executive` | AI executive summary |

### Example pipeline run:
```bash
curl -X POST http://localhost:8000/api/run \
  -H "Content-Type: application/json" \
  -d '{"sources": ["reddit", "news"], "max_items": 8}'
```

---

## Multi-Agent Design

| Agent | Role | Model Call |
|-------|------|-----------|
| TrendAgent | RSS scraping, dedup, ranking | None (tool-based) |
| EthicsAgent | Bias/risk scoring | Nemotron (JSON output) |
| ContentAgent | Rewrite + caption + hashtags | Nemotron (JSON output) |
| MemoryAgent | SQLite read/write | None (DB) |
| ReportAgent | Stats aggregation + AI summary | Nemotron (text) |
| Orchestrator | Coordinates all agents | None |

---

## Environment Variables

```env
NVIDIA_API_KEY=nvapi-...         # Required: from build.nvidia.com
NEMOCLAW_ENABLED=true            # Enable NemoClaw guardrails
NEMOCLAW_POLICY_PATH=./nemo_claw/policy.yaml
```

---

## Hackathon Submission Checklist

- [x] Fully functional autonomous agent
- [x] Built with NVIDIA Nemotron (via build.nvidia.com)
- [x] Live tool use (RSS scraping, multi-step workflow)
- [x] NemoClaw sandbox with policy-based guardrails demonstrated
- [x] Persistent memory (SQLite)
- [x] Dashboard with live trends, scores, rewrites, history
- [x] Multi-agent architecture (5 agents)
- [x] Deployed and running (FastAPI + Vite)
