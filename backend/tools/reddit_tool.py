import feedparser
import hashlib
import httpx
from datetime import datetime
from models.schemas import TrendItem
import backend.config as config


async def fetch_reddit_trends(max_items: int = 5) -> list[TrendItem]:
    """Scrape Reddit RSS feeds for trending content."""
    items = []
    async with httpx.AsyncClient(timeout=10) as client:
        for url in config.REDDIT_RSS_URLS:
            try:
                resp = await client.get(url, headers={"User-Agent": "EthosAgent/1.0"})
                feed = feedparser.parse(resp.text)
                for entry in feed.entries[:max_items]:
                    item_id = hashlib.md5(entry.link.encode()).hexdigest()[:12]
                    items.append(TrendItem(
                        id=item_id,
                        title=entry.title,
                        source="reddit",
                        url=entry.link,
                        summary=entry.get("summary", "")[:400],
                        fetched_at=datetime.utcnow(),
                    ))
            except Exception as e:
                print(f"[reddit_tool] Error fetching {url}: {e}")
    return items[:max_items]


async def fetch_news_trends(max_items: int = 5) -> list[TrendItem]:
    """Scrape news RSS feeds for trending headlines."""
    items = []
    async with httpx.AsyncClient(timeout=10) as client:
        for url in config.NEWS_RSS_URLS:
            try:
                resp = await client.get(url, headers={"User-Agent": "EthosAgent/1.0"})
                feed = feedparser.parse(resp.text)
                for entry in feed.entries[:max_items]:
                    item_id = hashlib.md5(entry.link.encode()).hexdigest()[:12]
                    items.append(TrendItem(
                        id=item_id,
                        title=entry.title,
                        source="news",
                        url=entry.link,
                        summary=entry.get("summary", "")[:400],
                        fetched_at=datetime.utcnow(),
                    ))
            except Exception as e:
                print(f"[news_tool] Error fetching {url}: {e}")
    return items[:max_items]


async def fetch_jobs_trends(max_items: int = 5) -> list[TrendItem]:
    """Scrape public job posting feeds for biased language examples."""
    items = []
    async with httpx.AsyncClient(timeout=10) as client:
        for url in config.JOBS_RSS_URLS:
            try:
                resp = await client.get(url, headers={"User-Agent": "EthosAgent/1.0"})
                feed = feedparser.parse(resp.text)
                for entry in feed.entries[:max_items]:
                    item_id = hashlib.md5(entry.link.encode()).hexdigest()[:12]
                    items.append(TrendItem(
                        id=item_id,
                        title=entry.title,
                        source="jobs",
                        url=entry.link,
                        summary=entry.get("summary", "")[:400],
                        fetched_at=datetime.utcnow(),
                    ))
            except Exception as e:
                print(f"[jobs_tool] Error fetching {url}: {e}")
    return items[:max_items]
