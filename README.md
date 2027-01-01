# EquiFlow 🛡️⚖️
### Autonomous Ethical Reddit Trend Agent
**Understand what's trending. Without the hate.**

> Built with NVIDIA Nemotron · Secured by NemoClaw · NVIDIA x ASUS Hackathon 2026
//the previous API keys in older commits have been disabled
---

## The Problem

Social media platforms profit from outrage. The algorithm surfaces hate because hate drives engagement. There is no protective layer between users and the most toxic parts of online discourse.

I built EquiFlow after spending too much time on Chinese Douyin getting pulled into ragebait loops — feminism videos with comment sections full of hate speech, hostile generalizations, and slurs. I wanted to stay informed. Instead I just got angry.

**EquiFlow creates that protective layer.**

---

## What It Does

EquiFlow is an autonomous ethical AI agent that:

1. **Monitors** live Reddit trends in real time
2. **Scores** every post for toxicity, hate speech, racism, sexism, and ragebait
3. **Decides** autonomously — show, warn, summarize, rewrite, or skip
4. **Rewrites** harmful posts into neutral, factual summaries
5. **Learns** from user feedback and updates preference memory
6. **Summarizes** harmful narrative patterns spreading across Reddit
7. **Checks** any user-submitted content for bias and misinformation

The goal is not censorship. It's signal without the noise.

---

## Multi-Agent Architecture

```
Reddit RSS
    ↓
[Trend Agent]          — Collects and deduplicates live Reddit trends
    ↓
[Ethics Agent]         — Scores toxicity via NVIDIA Nemotron + NeMo Guardrails
    ↓
[Action Agent]         — Decides: show / warn / summarize / rewrite / skip
    ↓
[Rewrite Agent]        — Generates neutral factual summaries of harmful posts
    ↓
[Preference Agent]     — Learns from user feedback, updates memory
[Trend Summary Agent]  — Identifies harmful narrative patterns across trends
[Report Agent]         — Builds dashboard insights
    ↓
FastAPI Backend
    ↓
React Dashboard
```

All agents run inside a **NemoClaw OpenShell sandbox** on NVIDIA Brev.

---

## NemoClaw Security Architecture

EquiFlow uses two layers of security:

**Layer 1 — OpenShell (OS level)**
- Network access restricted to Reddit RSS and NVIDIA API only
- File system access limited to sandbox directory
- Agent cannot reach unauthorized endpoints even if manipulated
- Policy enforced at the operating system level, not just prompting

**Layer 2 — NeMo Guardrails (AI level)**
- Input rails: blocks harmful prompts before they reach the LLM
- Output rails: blocks harmful responses before they reach the user
- Agent cannot generate hate speech even if someone tries to manipulate it
- Enforced at inference time on every single LLM call

```bash
# View live security policy
nemoclaw equiflow status
```

---

## Dashboard

**Trend Feed**
- Live Reddit trends with action badges (✅ Safe / ⚠️ Caution / ✏️ Rewritten / 🚫 Hidden)
- Toxicity risk scores with color-coded bars
- Expanded cards showing neutral rewrites, flags, and original source links
- User feedback buttons that update preference memory

**Insights**
- Real-time harmful pattern breakdown
- AI narrative analysis powered by Nemotron
- Action breakdown across all analyzed posts

**Check My Content**
- Paste any caption, script, essay, or post
- Get bias flags, misinformation detection, specific issue highlights
- Receive a clean neutral rewrite preserving your voice and intent

**Memory**
- Persistent preference history across sessions
- Learned user preferences (always skip, always rewrite, etc.)
- Full analysis history with timestamps

---

## Neutral Rewrite Rules

- Never repeat slurs or hate speech
- Preserve the core discussion topic
- Remove identity-based attacks and hostile generalizations
- Use neutral third-person wording ("the post claims", "the discussion suggests")
- Explicitly note when harmful generalizations were present
- Keep rewrites to 2-4 sentences

**Example:**

> Original: "Women are ruining modern society because..."

> Rewrite: "This post discusses frustration about changing gender roles and social expectations. The original wording uses hostile generalizations about women. A neutral framing would focus on specific social or economic concerns without attributing blame to an entire gender group."

---

## Tech Stack

| Layer | Technology |
|---|---|
| AI Models | NVIDIA Nemotron via build.nvidia.com |
| AI Safety | NeMo Guardrails (input + output rails) |
| Sandbox | NemoClaw + OpenShell on NVIDIA Brev |
| Backend | Python FastAPI |
| Frontend | React + Vite |
| Database | SQLite + SQLAlchemy async |
| Data Source | Reddit RSS |
| Memory | aiosqlite persistent storage |

---

## Quick Start

### 1. Get your NVIDIA API key
Go to [build.nvidia.com](https://build.nvidia.com) → sign in → Get API Key

### 2. Backend setup
```bash
cd backend
pip install -r requirements.txt
echo "NVIDIA_API_KEY=nvapi-your-key-here" > .env
echo "NEMOCLAW_ENABLED=true" >> .env
mkdir -p db
touch agents/__init__.py models/__init__.py tools/__init__.py
python3 -m uvicorn main:app --host 0.0.0.0 --port 8000
```

### 3. Frontend setup
```bash
cd frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

### 4. Update API URL
In `frontend/src/App.jsx` line 3:
```javascript
const API = "http://YOUR_SERVER_IP:8000/api";
```

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Health check |
| POST | `/api/run` | Run full pipeline |
| GET | `/api/results` | Last pipeline results |
| GET | `/api/history` | Memory history |
| GET | `/api/report` | Aggregated report |
| GET | `/api/trend-summary` | Harmful pattern analysis |
| POST | `/api/feedback` | Submit user feedback |
| GET | `/api/preferences` | Get learned preferences |
| POST | `/api/check` | Manual content check |
| POST | `/api/executive` | AI executive summary |

---

## Action Decision Logic

| Risk Score | Action | Description |
|---|---|---|
| 0.0 – 0.2 | Show | Clean content, display as-is |
| 0.2 – 0.4 | Warn | Mild concern, shown with caution label |
| 0.4 – 0.65 | Summarize | Moderately harmful, neutral summary only |
| 0.65 – 0.85 | Rewrite | Clearly toxic, replaced with neutral rewrite |
| 0.85 – 1.0 | Skip | Severely harmful, hidden entirely |

---

## Project Structure

```
EquiFlow/
├── backend/
│   ├── main.py                    # FastAPI app + all endpoints
│   ├── config.py                  # Environment settings
│   ├── agents/
│   │   ├── orchestrator.py        # Coordinates all agents
│   │   ├── trend_agent.py         # Reddit RSS collection
│   │   ├── ethics_agent.py        # Toxicity scoring + NeMo Guardrails
│   │   ├── action_agent.py        # show/warn/summarize/rewrite/skip
│   │   ├── rewrite_agent.py       # Neutral rewrite generation
│   │   ├── preference_agent.py    # User feedback + memory
│   │   ├── trend_summary_agent.py # Narrative pattern analysis
│   │   ├── memory_agent.py        # SQLite persistence
│   │   ├── content_agent.py       # Content generation
│   │   └── report_agent.py        # Dashboard summaries
│   ├── models/
│   │   └── schemas.py             # Pydantic data models
│   ├── tools/
│   │   └── reddit_tool.py         # RSS scrapers
│   ├── guardrails_config/
│   │   ├── config.yml             # NeMo Guardrails config
│   │   ├── rails.co               # Guardrail flow definitions
│   │   └── prompts.yml            # Self-check prompt templates
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx                # Full dashboard UI
│   │   └── main.jsx               # React entry point
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── nemo_claw/
│   └── policy.yaml                # NemoClaw policy definition
└── README.md
```

---

## Hackathon Submission Checklist

- [x] Fully functional autonomous agent
- [x] NVIDIA Nemotron models via build.nvidia.com
- [x] Live tool use — Reddit RSS scraping
- [x] Multi-step autonomous workflow — 7 coordinated agents
- [x] NemoClaw sandbox — equiflow sandbox on NVIDIA Brev
- [x] OpenShell network policy — restricts to Reddit + NVIDIA only
- [x] NeMo Guardrails — input and output rails active
- [x] Persistent memory — SQLite across sessions
- [x] User preference learning — feedback loop
- [x] Dashboard with live trends, scores, rewrites, insights
- [x] Manual content check with neutral rewrite

---

*EquiFlow — Understand what's trending. Without the hate.*
