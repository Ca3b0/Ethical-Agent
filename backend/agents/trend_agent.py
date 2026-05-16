"""
Trend Agent
-----------
Collects live content from configured sources, deduplicates,
and returns a ranked list of TrendItems for downstream agents.
"""
from models.schemas import TrendItem
from tools.reddit_tool import fetch_reddit_trends, fetch_news_trends, fetch_jobs_trends
import config


class TrendAgent:
    name = "TrendAgent"

    async def run(self, sources: list[str], max_items: int = 10) -> list[TrendItem]:
        """
        Fetch and merge content from requested sources.
        sources: list of "reddit", "news", "jobs"
        """
        all_items: list[TrendItem] = []

        if "reddit" in sources:
            items = await fetch_reddit_trends(max_items=max_items)
            all_items.extend(items)
            print(f"[TrendAgent] Fetched {len(items)} Reddit items")

        if "news" in sources:
            items = await fetch_news_trends(max_items=max_items)
            all_items.extend(items)
            print(f"[TrendAgent] Fetched {len(items)} News items")

        if "jobs" in sources:
            items = await fetch_jobs_trends(max_items=max_items)
            all_items.extend(items)
            print(f"[TrendAgent] Fetched {len(items)} Job items")

        # Deduplicate by id
        seen = set()
        unique = []
        for item in all_items:
            if item.id not in seen:
                seen.add(item.id)
                unique.append(item)

        print(f"[TrendAgent] Total unique items: {len(unique)}")
        return unique[:max_items]
