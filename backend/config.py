import os
from dotenv import load_dotenv

load_dotenv()

# NVIDIA Nemotron via build.nvidia.com — OpenAI-compatible endpoint
NVIDIA_API_KEY = os.getenv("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", "")
NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"
NEMOTRON_MODEL = "nvidia/llama-3.1-nemotron-70b-instruct"  # or nemotron-4-340b

# NemoClaw sandbox settings
NEMOCLAW_ENABLED = os.getenv("NEMOCLAW_ENABLED", "true").lower() == "true"
NEMOCLAW_POLICY_PATH = os.getenv("NEMOCLAW_POLICY_PATH", "./nemo_claw/policy.yaml")

# Data sources
REDDIT_RSS_URLS = [
    "https://www.reddit.com/r/technology/.rss",
    "https://www.reddit.com/r/news/.rss",
    "https://www.reddit.com/r/worldnews/.rss",
]
NEWS_RSS_URLS = [
    "https://feeds.bbci.co.uk/news/rss.xml",
    "https://rss.nytimes.com/services/xml/rss/nyt/Technology.xml",
]
JOBS_RSS_URLS = [
    "https://remoteok.com/remote-jobs.rss",
]

# Memory
DATABASE_URL = "sqlite+aiosqlite:///./db/memory.db"

# Pipeline settings
MAX_TRENDS_PER_RUN = 10
ETHICS_RISK_THRESHOLD = 0.6   # above this = flag for rewrite
