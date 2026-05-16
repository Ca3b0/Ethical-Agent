"""
Report Agent
------------
Pulls stats from MemoryAgent and assembles a ReportSummary
for the dashboard. Optionally calls Nemotron to generate
a natural-language executive summary of the session.
"""
from datetime import datetime
from openai import AsyncOpenAI
from models.schemas import ReportSummary, ContentResult
from agents.memory_agent import MemoryAgent
import backend.config as config

client = AsyncOpenAI(
    api_key=config.NVIDIA_API_KEY,
    base_url=config.NVIDIA_BASE_URL,
)

class ReportAgent:
    name = "ReportAgent"

    def __init__(self, memory_agent: MemoryAgent):
        self.memory = memory_agent

    async def build_report(self, recent_content: list[ContentResult]) -> ReportSummary:
        """Build a report summary from memory stats + recent run."""
        stats = await self.memory.get_stats()

        return ReportSummary(
            total_analyzed=stats["total"],
            high_risk_count=stats["high_risk"],
            top_flags=stats["top_flags"],
            avg_risk_score=stats["avg_score"],
            recent_rewrites=recent_content[:5],
            generated_at=datetime.utcnow(),
        )

    async def generate_executive_summary(self, report: ReportSummary) -> str:
        """
        Call Nemotron to write a natural language executive summary.
        Used for the dashboard 'Insights' panel.
        """
        prompt = (
            f"You analyzed {report.total_analyzed} content items.\n"
            f"High-risk items: {report.high_risk_count}\n"
            f"Average risk score: {report.avg_risk_score:.2f}\n"
            f"Most common issues: {', '.join(report.top_flags)}\n\n"
            "Write a 3-4 sentence executive summary of these content ethics findings "
            "for a media team. Be direct and constructive."
        )
        try:
            response = await client.chat.completions.create(
                model=config.NEMOTRON_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.4,
                max_tokens=200,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            return f"Summary generation failed: {e}"
